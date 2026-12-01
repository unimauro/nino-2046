"""Narración con voz (ElevenLabs, voz «Emilia») para las páginas y los videos, con firma de cierre y marca.

Uso: ~/.venvs/nino-2046/bin/python etl/narrar.py [--solo-mezclar]
Requiere ELEVENLABS_API_KEY en el entorno (nunca en el repo). Los guiones están en etl/narracion.json.

- Cada guion se convierte en audio una sola vez y queda en data/audio_crudo/ (no se vuelve a pagar).
- Páginas: site/audio/<pagina>.mp3 = guion + pausa + firma.
- Videos: el video sin sonido se guarda en data/video_master/ la primera vez; luego se le agrega
  la narración (con firma) y una franja inferior con la marca. Si la voz dura más que el video,
  se congela el último cuadro.
"""
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
import video as V  # noqa: E402  (fuentes tipográficas del sitio)

RAIZ = Path(__file__).resolve().parent.parent
CRUDO = RAIZ / "data" / "audio_crudo"
MASTER = RAIZ / "data" / "video_master"
AUDIO = RAIZ / "site" / "audio"
VIDEO = RAIZ / "site" / "video"
TMP = RAIZ / "data" / "tmp_narrar"
FF, FP = V.FFMPEG, V.FFPROBE
VOZ = "WrKMouCyVAmTemNLZkOw"  # Emilia – Calm, Gentle and Peaceful
MARCA = "unimauro.github.io  ·  Creemos en el Amor de los Seres Humanos"


def tts(nombre, texto):
    destino = CRUDO / f"{nombre}.mp3"
    if destino.exists():
        return destino
    clave = os.environ["ELEVENLABS_API_KEY"]
    cuerpo = json.dumps({"text": texto, "model_id": "eleven_multilingual_v2",
                         "voice_settings": {"stability": 0.55, "similarity_boost": 0.8, "style": 0.25, "use_speaker_boost": True, "speed": 0.95}}).encode()
    req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{VOZ}?output_format=mp3_44100_128", data=cuerpo,
                                 headers={"xi-api-key": clave, "Content-Type": "application/json", "Accept": "audio/mpeg"})
    with urllib.request.urlopen(req, timeout=180) as r:
        datos = r.read()
    CRUDO.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(datos)
    print(f"  voz generada: {nombre} ({len(texto)} caracteres)")
    return destino


def dur(p):
    return float(subprocess.run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)], capture_output=True, text=True, check=True).stdout)


def con_firma(cuerpo, firma, salida, titulo):
    """guion + 0.9 s de silencio + firma, normalizado a -16 LUFS."""
    subprocess.run([FF, "-y", "-loglevel", "error", "-i", str(cuerpo), "-f", "lavfi", "-t", "0.9", "-i", "anullsrc=r=44100:cl=mono", "-i", str(firma),
                    "-filter_complex", "[0:a]aresample=44100,aformat=channel_layouts=mono[a];[2:a]aresample=44100,aformat=channel_layouts=mono[c];[a][1:a][c]concat=n=3:v=0:a=1,loudnorm=I=-16:TP=-1.5[o]",
                    "-map", "[o]", "-ar", "44100", "-b:a", "128k", "-metadata", f"title={titulo}", "-metadata", "artist=Unimauro",
                    "-metadata", "comment=Creemos en el Amor de los Seres Humanos · unimauro.github.io", str(salida)], check=True)


def franja(w, h):
    alto = max(40, round(h * 0.05) // 2 * 2)
    im = Image.new("RGB", (w, alto), (6, 18, 29))
    d = ImageDraw.Draw(im)
    tam = alto * 0.42
    while d.textlength(MARCA, font=V.F("sans_b", tam)) > w * 0.92:
        tam *= 0.92
    d.text((w / 2, alto / 2), MARCA, font=V.F("sans_b", tam), fill=(251, 191, 36), anchor="mm")
    ruta = TMP / f"franja_{w}x{alto}.png"
    im.save(ruta)
    return ruta, alto


def mezclar_video(nombre, voz):
    MASTER.mkdir(parents=True, exist_ok=True)
    master, final = MASTER / f"{nombre}.mp4", VIDEO / f"{nombre}.mp4"
    tiene_audio = subprocess.run([FP, "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", str(final)], capture_output=True, text=True).stdout.strip()
    if not master.exists() or (not tiene_audio and final.stat().st_mtime > master.stat().st_mtime):
        if tiene_audio:
            raise SystemExit(f"{final.name} ya tiene audio y no hay master: regenera el video con etl/video.py")
        master.write_bytes(final.read_bytes())  # video recién generado → nuevo master
    info = json.loads(subprocess.run([FP, "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "json", str(master)], capture_output=True, text=True, check=True).stdout)["streams"][0]
    w, h = info["width"], info["height"]
    png, alto = franja(w, h)
    dv, da = dur(master), dur(voz)
    inicio = 0.8
    extra = max(0.0, inicio + da + 0.6 - dv)
    salida = TMP / f"{nombre}.mp4"
    subprocess.run([FF, "-y", "-loglevel", "error", "-i", str(master), "-i", str(voz), "-i", str(png),
                    "-filter_complex", f"[0:v]tpad=stop_mode=clone:stop_duration={extra:.2f},pad=iw:ih+{alto}:0:0:color=0x06121d[v0];[v0][2:v]overlay=0:{h}[v];"
                                       f"[1:a]adelay={int(inicio * 1000)}:all=1,apad[a]",
                    "-map", "[v]", "-map", "[a]", "-t", f"{dv + extra:.2f}", "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", "-metadata", "artist=Unimauro",
                    "-metadata", "comment=Creemos en el Amor de los Seres Humanos · unimauro.github.io", str(salida)], check=True)
    final.write_bytes(salida.read_bytes())
    print(f"  {final.name}: {w}x{h + alto}, {dv + extra:.1f} s (voz {da:.1f} s), {final.stat().st_size / 1e6:.1f} MB")


def main():
    g = json.loads((RAIZ / "etl" / "narracion.json").read_text())
    TMP.mkdir(parents=True, exist_ok=True)
    AUDIO.mkdir(parents=True, exist_ok=True)
    firma = tts("firma", g["firma"])
    for p, txt in g["paginas"].items():
        con_firma(tts(f"pagina-{p}", txt), firma, AUDIO / f"{p}.mp3", f"Perú 2046 · {p}")
        print(f"  audio/{p}.mp3: {dur(AUDIO / f'{p}.mp3'):.0f} s")
    for v, txt in g["videos"].items():
        voz = TMP / f"voz-{v}.mp3"
        con_firma(tts(f"video-{v}", txt), firma, voz, v)
        mezclar_video(v, voz)
    duraciones = {p: round(dur(AUDIO / f"{p}.mp3")) for p in g["paginas"]}
    (AUDIO / "audios.json").write_text(json.dumps(duraciones))
    print(duraciones)


if __name__ == "__main__":
    main()
