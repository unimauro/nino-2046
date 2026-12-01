"""Videos descargables de la temperatura del mar (anomalía) para el sitio.

Genera en site/video/:
  pacifico-1970-2026.mp4   16:9, 1280x720, Pacífico tropical mes a mes 1970-2026
  nino-2026-vertical.mp4   9:16, 1080x1920, enero-octubre 2026 (WhatsApp / Reels)
  comparacion-1997-2026.mp4 16:9, 1997-98 arriba y 2026 abajo, mismo mes del año
  planeta-1970-2026.mp4    16:9, rejilla global de 4°
  muestras/*.jpg           un fotograma de cada video para revisión

Datos: site/data/sst_serie.{json,bin} (2°), sst_global.{json,bin} (4°), mundo.json, observado.json.
Mismo criterio que el mapa del sitio (site/js/calor.js): paleta PAL_ANOM, interpolación lineal entre
meses, lectura "Pacífico central" = promedio de la caja Niño 3.4 (5S-5N, 170W-120W) y "costa" =
caja Niño 1+2 (10S-0, 90W-80W) sobre la misma rejilla; categoría del evento desde observado.json.

Render: numpy + Pillow (rápido, cuadro a cuadro) y ffmpeg (H.264, yuv420p) por tubería.
Uso: ~/.venvs/nino-2046/bin/python etl/video.py [pacifico|vertical|comparacion|planeta ...]
"""
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "site" / "data"
SALIDA = RAIZ / "site" / "video"
MUESTRAS = SALIDA / "muestras"
FFMPEG = "/opt/homebrew/bin/ffmpeg"
FFPROBE = "/opt/homebrew/bin/ffprobe"
FPS = 30

FUENTE_TXT = "Datos: NOAA ERSST v5 · unimauro.github.io/nino-2046"
MESL = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "set", "oct", "nov", "dic"]
MESN = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "setiembre", "octubre", "noviembre", "diciembre"]
COL_CAT = {"debil": "#fde68a", "moderado": "#fb923c", "fuerte": "#ef4444", "muy_fuerte": "#a855f7"}
NOM_CAT = {"debil": "débil", "moderado": "moderado", "fuerte": "fuerte", "muy_fuerte": "muy fuerte"}
PAL_ANOM = [(-3, (16, 36, 96)), (-1.5, (34, 86, 160)), (-0.5, (110, 172, 214)), (0, (176, 222, 238)), (0.5, (240, 232, 176)),
            (1, (250, 200, 100)), (2, (242, 135, 40)), (3, (222, 52, 40)), (4, (165, 40, 200)), (6.5, (88, 18, 140))]
FONDO = (12, 30, 46)        # --lienzo
REJA = (28, 53, 73)         # --lienzo-borde
TENUE = (147, 167, 184)
CLARO = (226, 232, 240)
BLANCO = (248, 250, 252)
SOMBRA = (6, 18, 29)
MAR_VACIO = (156, 207, 226)
TIERRA = (43, 63, 80)
COSTA = (127, 151, 171)
C34, C12, CGLOB = (251, 146, 60), (244, 114, 182), (226, 232, 240)


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ---------------- tipografía ----------------
_FT = {}
RUTAS = {
    "serif": ("/System/Library/Fonts/Supplemental/Iowan Old Style.ttc", 0),
    "serif_b": ("/System/Library/Fonts/Supplemental/Iowan Old Style.ttc", 1),
    "sans": ("/System/Library/Fonts/HelveticaNeue.ttc", 0),
    "sans_m": ("/System/Library/Fonts/HelveticaNeue.ttc", 10),
    "sans_b": ("/System/Library/Fonts/HelveticaNeue.ttc", 1),
}


def F(tipo, tam):
    k = (tipo, int(tam))
    if k not in _FT:
        ruta, idx = RUTAS[tipo]
        try:
            _FT[k] = ImageFont.truetype(ruta, int(tam), index=idx)
        except OSError:
            _FT[k] = ImageFont.load_default(int(tam))
    return _FT[k]


def texto(d, xy, s, fuente, color=BLANCO, anc="ls", borde=0):
    if borde:
        d.text(xy, s, font=fuente, fill=color, anchor=anc, stroke_width=borde, stroke_fill=SOMBRA)
    else:
        d.text(xy, s, font=fuente, fill=color, anchor=anc)


def sg(v, dec=1):
    return f"{'+' if v >= 0 else '−'}{abs(v):.{dec}f} °C"


# ---------------- paleta ----------------
def lut_anom():
    vs = np.round(np.arange(-3.0, 7.0001, 0.01), 2)
    out = np.zeros((len(vs), 3))
    for n, v in enumerate(vs):
        if v <= PAL_ANOM[0][0]:
            out[n] = PAL_ANOM[0][1]
            continue
        for i in range(1, len(PAL_ANOM)):
            if v <= PAL_ANOM[i][0]:
                k = (v - PAL_ANOM[i - 1][0]) / (PAL_ANOM[i][0] - PAL_ANOM[i - 1][0])
                a, b = np.array(PAL_ANOM[i - 1][1]), np.array(PAL_ANOM[i][1])
                out[n] = a + (b - a) * k
                break
        else:
            out[n] = PAL_ANOM[-1][1]
    return np.round(out).astype(np.uint8)


LUT = lut_anom()


def colorear(v):
    idx = np.clip(np.rint((v + 3.0) * 100), 0, len(LUT) - 1).astype(np.int32)
    return LUT[idx]


def color_de(v):
    return tuple(int(x) for x in colorear(np.array([v]))[0])


# ---------------- datos ----------------
def cargar_rejilla(nombre):
    meta = json.loads((DATOS / f"{nombre}.json").read_text())
    r = meta["rejilla"]
    crudo = np.fromfile(DATOS / f"{nombre}.bin", dtype=np.int8).reshape(meta["n_meses"], r["nlat"], r["nlon"])
    tierra = crudo == -128
    vals = crudo.astype(np.float32) / meta["escala"]
    vals[tierra] = np.nan
    a0, m0 = map(int, meta["meses"][0].split("-"))
    meses = [(a0 + (m0 - 1 + i) // 12, (m0 - 1 + i) % 12 + 1) for i in range(meta["n_meses"])]
    return {"meta": meta, "r": r, "v": vals, "tierra": tierra, "meses": meses, "relleno": {}}


def relleno(G, i):
    """Mes i con la tierra rellenada por el océano más cercano (para interpolar sin manchas en la costa)."""
    if i not in G["relleno"]:
        q = G["v"][i]
        m = np.isnan(q)
        if m.any():
            _, (fi, ci) = distance_transform_edt(m, return_indices=True)
            q = q[fi, ci]
        G["relleno"][i] = q.astype(np.float32)
    return G["relleno"][i]


def caja(G, l0, l1, b0, b1):
    r = G["r"]
    lat = r["lat0"] + np.arange(r["nlat"]) * r["dlat"]
    lon = r["lon0"] + np.arange(r["nlon"]) * r["dlon"]
    sub = G["v"][:, (lat >= b0) & (lat <= b1)][:, :, (lon >= l0) & (lon <= l1)]
    return np.nanmean(sub, axis=(1, 2))


def media_oceano(G):
    r = G["r"]
    lat = r["lat0"] + np.arange(r["nlat"]) * r["dlat"]
    w = np.cos(np.radians(lat))[None, :, None] * np.ones((1, 1, r["nlon"]))
    v = G["v"]
    ok = ~np.isnan(v)
    return np.nansum(v * w, axis=(1, 2)) / np.sum(w * ok, axis=(1, 2))


def interp(serie, t):
    i = min(int(math.floor(t)), len(serie) - 1)
    j = min(i + 1, len(serie) - 1)
    f = t - i
    return float(serie[i] + (serie[j] - serie[i]) * f)


def evento_en(eventos, ano_frac):
    for e in eventos:
        if e["inicio"] - 1 / 24 <= ano_frac < e["fin"] + 1 / 24:
            return e
    return None


def nombre_evento(e):
    a0 = int(math.floor(e["inicio"] + 1e-6))
    a1 = int(math.floor(e["fin"] + 1e-6))
    if e.get("en_curso"):
        span = f"{a0}-{(a0 + 1) % 100:02d}"
    elif a1 > a0:
        span = f"{a0}-{a1 % 100:02d}"
    else:
        span = str(a0)
    return span


# ---------------- mapa ----------------
class Mapa:
    """Rejilla → imagen suavizada (bilineal) con la paleta del sitio, continentes y cajas encima."""

    def __init__(self, G, mundo, L0, L1, B0, B1, w, h, envolver=False, cajas=True, grosor=1.0):
        self.G, self.L0, self.L1, self.B0, self.B1, self.w, self.h = G, L0, L1, B0, B1, w, h
        r = G["r"]
        self.Ay = self._pesos(B1 - (np.arange(h) + 0.5) / h * (B1 - B0), r["lat0"], r["dlat"], r["nlat"], False)
        self.Ax = self._pesos(L0 + (np.arange(w) + 0.5) / w * (L1 - L0), r["lon0"], r["dlon"], r["nlon"], envolver)
        self._capa(mundo, cajas, grosor)

    @staticmethod
    def _pesos(coord, c0, dc, n, envolver):
        A = np.zeros((len(coord), n), dtype=np.float32)
        c = (coord - c0) / dc
        for p, x in enumerate(c):
            if envolver:
                i0 = int(math.floor(x))
                f = x - i0
                A[p, i0 % n] += 1 - f
                A[p, (i0 + 1) % n] += f
            else:
                x = min(max(x, 0), n - 1)
                i0 = min(int(math.floor(x)), n - 2)
                f = x - i0
                A[p, i0] += 1 - f
                A[p, i0 + 1] += f
        return A

    def X(self, lon):
        return (lon - self.L0) / (self.L1 - self.L0) * self.w

    def Y(self, lat):
        return (self.B1 - lat) / (self.B1 - self.B0) * self.h

    def _capa(self, mundo, cajas, grosor):
        S = 3
        im = Image.new("RGBA", (self.w * S, self.h * S), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        lw = max(1, round(0.8 * S * grosor))
        for pais in mundo["paises"]:
            for anillo in pais["poligonos"]:
                for pts in self._anillos(anillo):
                    xy = [(self.X(l) * S, self.Y(b) * S) for l, b in pts]
                    if len(xy) >= 3:
                        d.polygon(xy, fill=TIERRA + (255,), outline=COSTA + (255,), width=lw)
        # ecuador punteado
        y = self.Y(0) * S
        paso = 8 * S * grosor
        x = 0.0
        while x < self.w * S:
            d.line([(x, y), (x + paso * 0.4, y)], fill=SOMBRA + (110,), width=max(1, round(S * grosor)))
            x += paso
        if cajas:
            for l0, l1, b0, b1 in ((190, 240, -5, 5), (270, 280, -10, 0)):
                if l1 < self.L0 or l0 > self.L1:
                    continue
                d.rectangle([self.X(l0) * S, self.Y(b1) * S, self.X(l1) * S, self.Y(b0) * S],
                            outline=SOMBRA + (215,), width=max(2, round(1.5 * S * grosor)))
        im = im.convert("RGBa").resize((self.w, self.h), Image.LANCZOS).convert("RGBA")
        a = np.asarray(im).astype(np.float32)
        self.alfa = a[:, :, 3:4] / 255.0
        self.capa_rgb = a[:, :, :3]

    def _anillos(self, anillo):
        L, prev = [], None
        for lo, la in anillo:
            l = lo + 360 if lo < self.L0 - 180 else lo
            if prev is not None:
                while l - prev > 180:
                    l -= 360
                while prev - l > 180:
                    l += 360
            L.append((l, la))
            prev = l
        mn, mx = min(p[0] for p in L), max(p[0] for p in L)
        for dd in (-360, 0, 360, 720):
            if mx + dd < self.L0 or mn + dd > self.L1:
                continue
            yield [(l + dd, b) for l, b in L]

    def campo(self, t):
        n = self.G["v"].shape[0]
        i = min(int(math.floor(t)), n - 1)
        j = min(i + 1, n - 1)
        f = t - i
        q = relleno(self.G, i)
        if f > 1e-4 and j != i:
            q = q + (relleno(self.G, j) - q) * f
        return q

    def imagen(self, t):
        px = self.Ay @ self.campo(t) @ self.Ax.T  # Ay: fila de píxel (norte→sur) → fila de rejilla (sur→norte)
        rgb = colorear(px).astype(np.float32)
        out = rgb * (1 - self.alfa) + self.capa_rgb * self.alfa
        return out.astype(np.uint8)


# ---------------- gráficos ----------------
class Grafico:
    def __init__(self, w, h, n, ymin, ymax, margen=(40, 12, 22, 24), escala=1.0):
        self.w, self.h, self.n, self.ymin, self.ymax = w, h, n, ymin, ymax
        self.ml, self.mr, self.mt, self.mb = margen
        self.k = escala

    def X(self, i):
        return self.ml + (i / max(1, self.n - 1)) * (self.w - self.ml - self.mr)

    def Y(self, v):
        v = min(max(v, self.ymin), self.ymax)
        return self.mt + (self.ymax - v) / (self.ymax - self.ymin) * (self.h - self.mt - self.mb)

    def base(self, series, yticks, xticks, sombras=(), leyenda=(), titulo=None):
        S = 3
        k = self.k
        im = Image.new("RGB", (self.w * S, self.h * S), FONDO)
        d = ImageDraw.Draw(im)
        for (i0, i1, col, eti) in sombras:
            x0, x1 = self.X(i0) * S, self.X(i1) * S
            c = hexrgb(col)
            mezcla = tuple(int(FONDO[j] + (c[j] - FONDO[j]) * 0.24) for j in range(3))
            d.rectangle([x0, self.mt * S, max(x1, x0 + 2 * S), (self.h - self.mb) * S], fill=mezcla)
            if eti:
                fe = F("sans_b", 10.5 * k * S)
                xm = min((x0 + x1) / 2, (self.w - self.mr) * S - d.textlength(eti, font=fe) / 2)
                texto(d, (xm, (self.mt + 15 * k) * S), eti, fe, c, "ms")
        for v in yticks:
            y = self.Y(v) * S
            d.line([(self.ml * S, y), ((self.w - self.mr) * S, y)], fill=(70, 92, 110) if v == 0 else REJA, width=S)
            texto(d, ((self.ml - 6 * k) * S, y + 4 * k * S), f"{'+' if v > 0 else ''}{v:g}", F("sans", 11 * k * S), TENUE, "rs")
        for i, eti in xticks:
            texto(d, (self.X(i) * S, (self.h - 6 * k) * S), eti, F("sans", 11 * k * S), TENUE, "ms")
        for vals, col, ancho in series:
            pts = [(self.X(i) * S, self.Y(v) * S) for i, v in enumerate(vals) if v is not None and not np.isnan(v)]
            if len(pts) > 1:
                d.line(pts, fill=col, width=max(1, round(ancho * S)), joint="curve")
        x = self.ml + 4 * k
        for col, eti in leyenda:
            texto(d, (x * S, (self.mt - 6 * k) * S), eti, F("sans_b", 11.5 * k * S), col, "ls")
            x += d.textlength(eti, font=F("sans_b", 11.5 * k * S)) / S + 18 * k
        if titulo:
            texto(d, ((self.w - self.mr) * S, (self.mt - 6 * k) * S), titulo, F("sans", 11 * k * S), TENUE, "rs")
        return np.asarray(im.resize((self.w, self.h), Image.LANCZOS))

    def cursor(self, d, ox, oy, t, puntos, alto=None, ancho=1.5):
        x = ox + self.X(t)
        d.line([(x, oy + self.mt), (x, oy + self.h - self.mb)], fill=BLANCO, width=max(1, round(ancho)))
        r = 4 * self.k
        for v, col in puntos:
            if v is None:
                continue
            y = oy + self.Y(v)
            d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=SOMBRA, width=max(1, round(self.k)))


def barra_color(w, h, marcas=(-3, 0, 2, 4, 6), k=1.0):
    """Leyenda de color: devuelve (imagen RGB, posiciones)."""
    vs = np.linspace(-3, 6.5, w)
    fila = colorear(vs)
    img = np.repeat(fila[None, :, :], h, axis=0)
    return img, [((v + 3) / 9.5 * w, f"{'+' if v > 0 else ''}{v}") for v in marcas]


def pegar(fr, arr, x, y):
    h, w = arr.shape[:2]
    fr[y:y + h, x:x + w] = arr[:, :, :3]


# ---------------- codificación ----------------
class Codificador:
    def __init__(self, ruta, w, h, crf=23, fps=FPS):
        self.ruta = ruta
        self.p = subprocess.Popen(
            [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
             "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-pix_fmt", "yuv420p", "-profile:v", "high",
             "-movflags", "+faststart", "-metadata", "title=Temperatura del mar · El Niño", "-metadata", f"comment={FUENTE_TXT}", str(ruta)],
            stdin=subprocess.PIPE)
        self.n = 0
        self.muestra = None

    def poner(self, fr):
        self.p.stdin.write(np.ascontiguousarray(fr, dtype=np.uint8).tobytes())
        self.n += 1

    def cerrar(self):
        self.p.stdin.close()
        if self.p.wait() != 0:
            raise SystemExit(f"ffmpeg falló: {self.ruta}")


def guion(n, fpm, pausas, intro_s=1.0, final_s=3.0, pausa_s=1.5):
    """Lista de (t, etiqueta_pausa | None) por cuadro. pausas = {mes: texto}."""
    out = [(0.0, None)] * int(intro_s * FPS)
    for i in range(n - 1):
        if i in pausas and i != 0:
            out += [(float(i), pausas[i])] * int(pausa_s * FPS)
        for k in range(fpm):
            out.append((i + k / fpm, None))
    out += [(float(n - 1), pausas.get(n - 1))] * int(final_s * FPS)
    return out


def pastilla(d, x, y, s, fuente, color, fondo=(6, 18, 29), pad=(10, 6), anc="l", alfa=1.0):
    w = d.textlength(s, font=fuente)
    a, b = fuente.getmetrics()
    if anc == "r":
        x -= w + 2 * pad[0]
    elif anc == "m":
        x -= (w + 2 * pad[0]) / 2
    d.rounded_rectangle([x, y, x + w + 2 * pad[0], y + a + b * 0.3 + 2 * pad[1]], radius=6, fill=fondo)
    d.text((x + pad[0], y + pad[1]), s, font=fuente, fill=color, anchor="la")


# ---------------- 1. Pacífico 1970-2026 ----------------
def pie(d, W, H, tam=15, x=None, y=None):
    texto(d, (x if x is not None else 40, y if y is not None else H - 18), FUENTE_TXT, F("sans", tam), TENUE, "ls")


def etiquetas_pacifico(d, M, ox, oy, k=1.0, asia=True):
    def eti(s, lon, lat, tam=11, anc="ls", peso="sans_b", color=BLANCO):
        if M.L0 <= lon <= M.L1:
            texto(d, (ox + M.X(lon), oy + M.Y(lat)), s, F(peso, tam * k), color, anc, borde=max(2, round(2.5 * k)))
    if asia:
        eti("Indonesia", 122, -6)
        eti("Australia", 135, -21)
    eti("Perú", 286, -11, anc="rs")
    eti("Piura ●", 279.3, -6.3, tam=10, anc="rs", peso="sans")
    eti("Niño 3.4", 190.5, 5.8, tam=10, peso="sans_m")
    eti("1+2", 270.3, 0.8, tam=10, peso="sans_m")
    eti("ecuador", M.L0 + 3 if M.L0 > 150 else 160, 0.7, tam=9, peso="sans", color=(200, 216, 228))


def video_pacifico(P, mundo, obs, n34, n12):
    W, H = 1280, 720
    n = len(P["meses"])
    M = Mapa(P, mundo, 119, 291, -25, 25, 1200, 349)
    MX, MY = 40, 108
    G = Grafico(1200, 142, n, -3, 7, margen=(34, 6, 22, 22))
    a0 = P["meses"][0][0]
    som = []
    for e in obs["eventos34"]:
        if e["fin"] < a0 or e["cat"] == "debil":
            continue
        eti = str(int(math.floor(round(e["pico_t"] * 12) / 12))) if e["cat"] == "muy_fuerte" else ""
        som.append(((e["inicio"] - a0) * 12, (e["fin"] - a0) * 12, COL_CAT[e["cat"]], eti))
    gb = G.base([(n34, C34, 1.4), (n12, C12, 1.4)], [-2, 0, 2, 4, 6],
                [((a - a0) * 12, str(a)) for a in range(1970, 2027, 5)], som,
                [(C34, "Pacífico central (Niño 3.4)"), (C12, "Costa del Perú (Niño 1+2)")], titulo="°C sobre lo normal · franjas: Niños moderados o más")
    GX, GY = 40, 524

    base = np.zeros((H, W, 3), np.uint8)
    base[:] = FONDO
    pegar(base, gb, GX, GY)
    bi = Image.fromarray(base)
    d = ImageDraw.Draw(bi)
    texto(d, (40, 50), "El mar del Pacífico, mes a mes · 1970-2026", F("serif_b", 31))
    texto(d, (40, 80), "Anomalía de la temperatura del mar respecto del promedio 1991-2020", F("sans", 17), TENUE)
    pie(d, W, H, 15, y=H - 14)
    img, marcas = barra_color(300, 10)
    base = np.asarray(bi).copy()
    pegar(base, img, 940, 482)
    bi = Image.fromarray(base)
    d = ImageDraw.Draw(bi)
    for px, eti in marcas:
        texto(d, (940 + px, 507), eti, F("sans", 11), TENUE, "ms")
    texto(d, (932, 492), "°C", F("sans", 12), TENUE, "rs")
    base = np.asarray(bi).copy()

    picos = {}
    for (a, b), nom in (((1982, 1983), "1982-83"), ((1997, 1998), "1997-98"), ((2015, 2016), "2015-16")):
        i0 = (a - 1970) * 12
        i = i0 + int(np.nanargmax(n34[i0:i0 + 24]))
        picos[i] = f"Pico de {nom} en el Pacífico central"
    ultimo = n - 1
    picos[ultimo] = f"{MESN[P['meses'][-1][1] - 1].capitalize()} {P['meses'][-1][0]} · datos preliminares"
    cuadros = guion(n, 3, picos, intro_s=1.2, final_s=3.5, pausa_s=1.5)

    enc = Codificador(SALIDA / "pacifico-1970-2026.mp4", W, H, crf=20)
    muestra_t = (2026 - 1970) * 12 + 9
    for c, (t, rot) in enumerate(cuadros):
        fr = base.copy()
        fr[MY:MY + M.h, MX:MX + M.w] = M.imagen(t)
        im = Image.fromarray(fr)
        d = ImageDraw.Draw(im)
        etiquetas_pacifico(d, M, MX, MY)
        im_ = min(int(round(t)), n - 1)
        a, m = P["meses"][im_]
        texto(d, (W - 40, 82), f"{MESL[m - 1]} {a}", F("serif_b", 58), BLANCO, "rs")
        v34, v12 = interp(n34, t), interp(n12, t)
        texto(d, (40, 500), f"Pacífico central {sg(v34)}", F("sans_b", 22), color_txt(v34), "ls")
        texto(d, (40 + d.textlength(f"Pacífico central {sg(v34)}", font=F("sans_b", 22)) + 14, 500), "·", F("sans_b", 22), TENUE, "ls")
        texto(d, (40 + d.textlength(f"Pacífico central {sg(v34)} · ", font=F("sans_b", 22)) + 10, 500), f"costa {sg(v12)}", F("sans_b", 22), color_txt(v12), "ls")
        e = evento_en(obs["eventos34"], a + (m - 1) / 12)
        if e:
            s = f"El Niño {nombre_evento(e)} · {NOM_CAT[e['cat']]}{' · en curso' if e.get('en_curso') else ''}"
            pastilla(d, MX + 10, MY + 10, s, F("sans_b", 18), hexrgb(COL_CAT[e["cat"]]))
        if rot:
            pastilla(d, MX + M.w - 10, MY + M.h - 44, rot, F("sans_b", 17), BLANCO, fondo=(124, 45, 18), anc="r")
        G.cursor(d, GX, GY, t, [(v34, C34), (v12, C12)])
        fr = np.asarray(im)
        enc.poner(fr)
        if enc.muestra is None and abs(t - muestra_t) < 1e-6:
            enc.muestra = fr.copy()
    enc.cerrar()
    return enc


def color_txt(v):
    """Color de texto legible para una anomalía (más claro que la paleta en lo frío)."""
    if v < 0.5:
        return (186, 230, 253) if v > -0.5 else (125, 180, 230)
    if v < 1:
        return (253, 230, 138)
    if v < 2:
        return (251, 191, 36)
    if v < 3:
        return (251, 146, 60)
    if v < 4:
        return (248, 113, 113)
    return (216, 160, 255)


# ---------------- 2. vertical 2026 ----------------
def video_vertical(P, mundo, obs, n34, n12):
    W, H = 1080, 1920
    i0 = next(i for i, (a, m) in enumerate(P["meses"]) if a == 2026 and m == 1)
    sub = {"meta": P["meta"], "r": P["r"], "v": P["v"][i0:], "meses": P["meses"][i0:], "relleno": {}}
    n = len(sub["meses"])
    s34, s12 = n34[i0:], n12[i0:]
    M = Mapa(sub, mundo, 178, 291, -25, 25, 1040, 460, grosor=1.6)
    MX, MY = 20, 560
    G = Grafico(960, 300, n, -1, 6, margen=(62, 20, 50, 46), escala=2.0)
    gb = G.base([(s34, C34, 4), (s12, C12, 4)], [0, 2, 4, 6], [(i, MESL[m - 1]) for i, (a, m) in enumerate(sub["meses"])],
                leyenda=[(C34, "Pacífico central"), (C12, "Costa del Perú")])
    GX, GY = 60, 1380

    bi = Image.new("RGB", (W, H), FONDO)
    d = ImageDraw.Draw(bi)
    texto(d, (60, 230), "El Niño 2026-27", F("serif_b", 104), BLANCO)
    texto(d, (62, 292), "La temperatura del mar en el Pacífico, mes a mes", F("sans", 36), TENUE)
    base = np.asarray(bi).copy()
    pegar(base, gb, GX, GY)
    img, marcas = barra_color(900, 22)
    pegar(base, img, 90, 1730)
    bi = Image.fromarray(base)
    d = ImageDraw.Draw(bi)
    for px, eti in marcas:
        texto(d, (90 + px, 1786), eti, F("sans", 26), TENUE, "ms")
    texto(d, (90, 1718), "°C sobre lo normal (promedio 1991-2020)", F("sans", 26), TENUE)
    texto(d, (W / 2, 1850), FUENTE_TXT, F("sans", 28), TENUE, "ms")
    base = np.asarray(bi).copy()

    cuadros = [(0.0, None)] * int(1.4 * FPS)
    paso = int(1.55 * FPS)
    for i in range(n - 1):
        for k in range(paso):
            # aceleración suave dentro de cada mes
            f = k / paso
            cuadros.append((i + (3 * f * f - 2 * f * f * f), None))
    cuadros += [(float(n - 1), "fin")] * int(4.5 * FPS)

    enc = Codificador(SALIDA / "nino-2026-vertical.mp4", W, H, crf=21)
    for t, rot in cuadros:
        fr = base.copy()
        fr[MY:MY + M.h, MX:MX + M.w] = M.imagen(t)
        im = Image.fromarray(fr)
        d = ImageDraw.Draw(im)
        def eti(s, lon, lat, tam, anc="ls", peso="sans_b"):
            texto(d, (MX + M.X(lon), MY + M.Y(lat)), s, F(peso, tam), BLANCO, anc, borde=4)
        eti("Perú", 286, -11, 34, "rs")
        eti("Piura ●", 279.3, -6.3, 26, "rs", "sans")
        eti("Niño 3.4", 190.6, 6.2, 26, "ls", "sans_m")
        eti("1+2", 270.3, 1.0, 26, "ls", "sans_m")
        eti("Océano Pacífico", 214, -18, 34, "ms", "sans_b")
        ix = min(int(round(t)), n - 1)
        a, m = sub["meses"][ix]
        texto(d, (60, 440), f"{MESN[m - 1]} {a}", F("serif_b", 118), BLANCO)
        e = evento_en(obs["eventos34"], a + (m - 1) / 12)
        if e:
            texto(d, (62, 515), f"Niño {NOM_CAT[e['cat']]}{' · en curso' if e.get('en_curso') else ''}", F("sans_b", 40), hexrgb(COL_CAT[e["cat"]]))
        else:
            texto(d, (62, 515), "todavía sin Niño", F("sans_b", 40), TENUE)
        v34, v12 = interp(s34, t), interp(s12, t)
        for col_x, nom, v, c in ((60, "Pacífico central", v34, C34), (560, "Costa del Perú", v12, C12)):
            texto(d, (col_x, 1090), nom, F("sans_b", 36), c)
            texto(d, (col_x - 4, 1225), sg(v).replace(" °C", ""), F("serif_b", 140), color_txt(v))
            texto(d, (col_x + d.textlength(sg(v).replace(" °C", ""), font=F("serif_b", 140)) + 8, 1225), "°C", F("sans_b", 48), color_txt(v))
        texto(d, (60, 1290), "sobre lo normal para el mes", F("sans", 30), TENUE)
        if rot == "fin":
            texto(d, (1020, 1290), "octubre: datos preliminares", F("sans", 30), (251, 191, 36), "rs")
        G.cursor(d, GX, GY, t, [(v34, C34), (v12, C12)], ancho=3)
        fr = np.asarray(im)
        enc.poner(fr)
        if rot == "fin" and enc.muestra is None:
            enc.muestra = fr.copy()
    enc.cerrar()
    return enc


# ---------------- 3. comparación 1997-98 vs 2026 ----------------
def video_comparacion(P, mundo, obs, n34, n12):
    W, H = 1280, 720
    idx = {am: i for i, am in enumerate(P["meses"])}
    iA, iB = idx[(1997, 1)], idx[(2026, 1)]
    nA = 18  # ene 1997 → jun 1998
    nB = len(P["meses"]) - iB  # ene 2026 → último mes
    subA = {"meta": P["meta"], "r": P["r"], "v": P["v"][iA:iA + nA], "meses": P["meses"][iA:iA + nA], "relleno": {}}
    subB = {"meta": P["meta"], "r": P["r"], "v": P["v"][iB:], "meses": P["meses"][iB:], "relleno": {}}
    MA = Mapa(subA, mundo, 140, 291, -25, 25, 810, 268)
    MB = Mapa(subB, mundo, 140, 291, -25, 25, 810, 268)
    MX, MYA, MYB = 30, 96, 412
    a34, a12 = n34[iA:iA + nA], n12[iA:iA + nA]
    b34, b12 = n34[iB:], n12[iB:]
    xt = [(i, f"{MESL[(i) % 12]}" + ("" if i % 12 else "")) for i in range(0, nA, 3)]
    GW = 390
    G1 = Grafico(GW, 200, nA, -1, 6, margen=(34, 8, 30, 22))
    G2 = Grafico(GW, 200, nA, -1, 6, margen=(34, 8, 30, 22))
    gris = (148, 163, 184)
    g1 = G1.base([(a34, gris, 1.6), (list(b34) + [None] * (nA - nB), C34, 2.6)], [0, 2, 4, 6], xt,
                 leyenda=[(C34, "Pacífico central"), (gris, "1997-98"), (C34, "2026")])
    g2 = G2.base([(a12, gris, 1.6), (list(b12) + [None] * (nA - nB), C12, 2.6)], [0, 2, 4, 6], xt,
                 leyenda=[(C12, "Costa del Perú"), (gris, "1997-98"), (C12, "2026")])
    GX, G1Y, G2Y = 866, 96, 330

    bi = Image.new("RGB", (W, H), FONDO)
    d = ImageDraw.Draw(bi)
    texto(d, (30, 46), "1997-98 y 2026: el mismo mes, lado a lado", F("serif_b", 30))
    texto(d, (W - 30, 46), "anomalía vs. 1991-2020", F("sans", 15), TENUE, "rs")
    base = np.asarray(bi).copy()
    pegar(base, g1, GX, G1Y)
    pegar(base, g2, GX, G2Y)
    img, marcas = barra_color(360, 10)
    pegar(base, img, GX + 20, 572)
    bi = Image.fromarray(base)
    d = ImageDraw.Draw(bi)
    for px, eti in marcas:
        texto(d, (GX + 20 + px, 597), eti, F("sans", 11), TENUE, "ms")
    texto(d, (GX + 20, 566), "°C sobre lo normal", F("sans", 12), TENUE)
    for i, l in enumerate(["Cada mapa muestra el mismo mes del año.", "Gris: 1997-98. Color: 2026.",
                           "2026 solo tiene datos hasta octubre."]):
        texto(d, (GX + 20, 630 + i * 19), l, F("sans", 14), CLARO if i == 0 else TENUE)
    pie(d, W, H, 14, x=30, y=H - 12)
    base = np.asarray(bi).copy()

    cuadros = [(0.0, None)] * int(1.2 * FPS)
    paso = int(1.15 * FPS)
    for i in range(nA - 1):
        if i == nB - 1:
            cuadros += [(float(i), "pausa")] * int(2.0 * FPS)
        for k in range(paso):
            f = k / paso
            cuadros.append((i + (3 * f * f - 2 * f * f * f), None))
    cuadros += [(float(nA - 1), None)] * int(3.0 * FPS)

    enc = Codificador(SALIDA / "comparacion-1997-2026.mp4", W, H, crf=20)
    for t, rot in cuadros:
        fr = base.copy()
        tB = min(t, nB - 1)
        fr[MYA:MYA + MA.h, MX:MX + MA.w] = MA.imagen(t)
        fr[MYB:MYB + MB.h, MX:MX + MB.w] = MB.imagen(tB)
        im = Image.fromarray(fr)
        d = ImageDraw.Draw(im)
        for (S, tt, my, s34, s12, nom) in ((subA, t, MYA, a34, a12, "1997-98"), (subB, tB, MYB, b34, b12, "2026")):
            ix = min(int(round(tt)), len(S["meses"]) - 1)
            a, m = S["meses"][ix]
            v34, v12 = interp(s34, tt), interp(s12, tt)
            texto(d, (MX, my - 9), f"{MESL[m - 1]} {a}", F("serif_b", 26))
            x = MX + 150
            s1 = f"Pacífico central {sg(v34)}"
            texto(d, (x, my - 10), s1, F("sans_b", 17), color_txt(v34))
            x += d.textlength(s1, font=F("sans_b", 17)) + 18
            texto(d, (x, my - 10), f"costa {sg(v12)}", F("sans_b", 17), color_txt(v12))
            e = evento_en(obs["eventos34"], a + (m - 1) / 12)
            if e:
                texto(d, (MX + MA.w, my - 10), f"Niño {NOM_CAT[e['cat']]}", F("sans_b", 16), hexrgb(COL_CAT[e["cat"]]), "rs")
            M = MA if nom == "1997-98" else MB
            etiquetas_pacifico(d, M, MX, my, asia=False)
        if t > nB - 1 + 1e-6 or rot == "pausa":
            pastilla(d, MX + MB.w / 2 - 60, MYB + MB.h - 58, "2026: aquí terminan los datos (octubre)", F("sans_b", 18), BLANCO,
                     fondo=(124, 45, 18), anc="m")
        tb_ = min(t, nB - 1)
        pts1 = [(interp(a34, t), gris)] + ([(interp(b34, t), C34)] if t <= nB - 1 + 1e-6 else [])
        pts2 = [(interp(a12, t), gris)] + ([(interp(b12, t), C12)] if t <= nB - 1 + 1e-6 else [])
        G1.cursor(d, GX, G1Y, t, pts1)
        G2.cursor(d, GX, G2Y, t, pts2)
        fr = np.asarray(im)
        enc.poner(fr)
        if rot == "pausa" and enc.muestra is None:
            enc.muestra = fr.copy()
    enc.cerrar()
    return enc


# ---------------- 4. planeta ----------------
def video_planeta(Gl, P, mundo, obs, n34):
    W, H = 1280, 720
    n = len(Gl["meses"])
    M = Mapa(Gl, mundo, 19, 379, -59, 59, 1200, 393, envolver=True)
    MX, MY = 40, 104
    glob = media_oceano(Gl)
    G = Grafico(1200, 128, n, -2, 4, margen=(34, 6, 22, 22))
    a0 = Gl["meses"][0][0]
    som = []
    for e in obs["eventos34"]:
        if e["fin"] < a0 or e["cat"] == "debil":
            continue
        eti = str(int(math.floor(round(e["pico_t"] * 12) / 12))) if e["cat"] == "muy_fuerte" else ""
        som.append(((e["inicio"] - a0) * 12, (e["fin"] - a0) * 12, COL_CAT[e["cat"]], eti))
    gb = G.base([(n34, C34, 1.3), (glob, CGLOB, 1.8)], [-2, 0, 2, 4],
                [((a - a0) * 12, str(a)) for a in range(1970, 2027, 5)], som,
                [(C34, "Pacífico central (Niño 3.4)"), (CGLOB, "Promedio de los océanos (57°S-55°N)")], titulo="°C sobre lo normal")
    GX, GY = 40, 545

    bi = Image.new("RGB", (W, H), FONDO)
    d = ImageDraw.Draw(bi)
    texto(d, (40, 48), "Los océanos del planeta, mes a mes · 1970-2026", F("serif_b", 31))
    texto(d, (40, 78), "Anomalía de la temperatura del mar respecto del promedio 1991-2020", F("sans", 17), TENUE)
    base = np.asarray(bi).copy()
    pegar(base, gb, GX, GY)
    img, marcas = barra_color(300, 10)
    pegar(base, img, 940, 505)
    bi = Image.fromarray(base)
    d = ImageDraw.Draw(bi)
    for px, eti in marcas:
        texto(d, (940 + px, 530), eti, F("sans", 11), TENUE, "ms")
    texto(d, (932, 515), "°C", F("sans", 12), TENUE, "rs")
    pie(d, W, H, 15, y=H - 12)
    base = np.asarray(bi).copy()

    picos = {}
    for (a, b), nom in (((1982, 1983), "1982-83"), ((1997, 1998), "1997-98"), ((2015, 2016), "2015-16")):
        i0 = (a - 1970) * 12
        i = i0 + int(np.nanargmax(n34[i0:i0 + 24]))
        picos[i] = f"Pico de El Niño {nom}"
    picos[n - 1] = f"{MESN[Gl['meses'][-1][1] - 1].capitalize()} {Gl['meses'][-1][0]} · datos preliminares"
    cuadros = guion(n, 3, picos, intro_s=1.2, final_s=3.5, pausa_s=1.5)

    enc = Codificador(SALIDA / "planeta-1970-2026.mp4", W, H, crf=22)
    muestra_t = float(n - 1)
    for t, rot in cuadros:
        fr = base.copy()
        fr[MY:MY + M.h, MX:MX + M.w] = M.imagen(t)
        im = Image.fromarray(fr)
        d = ImageDraw.Draw(im)
        def eti(s, lon, lat, tam=13, anc="ms", peso="sans_b"):
            texto(d, (MX + M.X(lon), MY + M.Y(lat)), s, F(peso, tam), (232, 238, 244), anc, borde=3)
        eti("Océano Pacífico", 205, 24)
        eti("Atlántico", 325, 22)
        eti("Índico", 78, -24)
        eti("Perú", 286, -11, 11, "rs")
        ix = min(int(round(t)), n - 1)
        a, m = Gl["meses"][ix]
        texto(d, (W - 40, 80), f"{MESL[m - 1]} {a}", F("serif_b", 58), BLANCO, "rs")
        vg, v34 = interp(glob, t), interp(n34, t)
        s1 = f"Promedio de los océanos {sg(vg)}"
        texto(d, (40, 523), s1, F("sans_b", 22), color_txt(vg))
        x = 40 + d.textlength(s1, font=F("sans_b", 22))
        texto(d, (x + 12, 523), "·", F("sans_b", 22), TENUE)
        texto(d, (x + 34, 523), f"Pacífico central {sg(v34)}", F("sans_b", 22), color_txt(v34))
        e = evento_en(obs["eventos34"], a + (m - 1) / 12)
        if e:
            s = f"El Niño {nombre_evento(e)} · {NOM_CAT[e['cat']]}{' · en curso' if e.get('en_curso') else ''}"
            pastilla(d, MX + 10, MY + 10, s, F("sans_b", 18), hexrgb(COL_CAT[e["cat"]]))
        if rot:
            pastilla(d, MX + M.w - 10, MY + M.h - 44, rot, F("sans_b", 17), BLANCO, fondo=(124, 45, 18), anc="r")
        G.cursor(d, GX, GY, t, [(v34, C34), (vg, CGLOB)])
        fr = np.asarray(im)
        enc.poner(fr)
        if enc.muestra is None and rot and t == muestra_t:
            enc.muestra = fr.copy()
    enc.cerrar()
    return enc


# ---------------- verificación ----------------
def revisar(enc, nombre):
    r = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration,size:stream=codec_name,pix_fmt,width,height,r_frame_rate",
                        "-of", "json", str(enc.ruta)], capture_output=True, text=True, check=True)
    info = json.loads(r.stdout)
    st, fm = info["streams"][0], info["format"]
    mb = int(fm["size"]) / 1e6
    MUESTRAS.mkdir(parents=True, exist_ok=True)
    if enc.muestra is not None:
        Image.fromarray(enc.muestra).save(MUESTRAS / f"{nombre}.jpg", quality=88)
    estado = "OK" if mb < 15 else "EXCEDE 15 MB"
    print(f"{enc.ruta.name}: {st['width']}x{st['height']} {st['codec_name']} {st['pix_fmt']} {st['r_frame_rate']} fps · "
          f"{float(fm['duration']):.1f} s · {mb:.2f} MB · {enc.n} cuadros · {estado}")
    return mb


def main():
    pedidos = sys.argv[1:] or ["pacifico", "vertical", "comparacion", "planeta"]
    SALIDA.mkdir(parents=True, exist_ok=True)
    P = cargar_rejilla("sst_serie")
    mundo = json.loads((DATOS / "mundo.json").read_text())
    obs = json.loads((DATOS / "observado.json").read_text())
    n34 = caja(P, 190, 240, -5, 5)
    n12 = caja(P, 270, 280, -10, 0)
    if "pacifico" in pedidos:
        revisar(video_pacifico(P, mundo, obs, n34, n12), "pacifico-1970-2026")
    if "vertical" in pedidos:
        revisar(video_vertical(P, mundo, obs, n34, n12), "nino-2026-vertical")
    if "comparacion" in pedidos:
        revisar(video_comparacion(P, mundo, obs, n34, n12), "comparacion-1997-2026")
    if "planeta" in pedidos:
        Gl = cargar_rejilla("sst_global")
        revisar(video_planeta(Gl, P, mundo, obs, n34), "planeta-1970-2026")


if __name__ == "__main__":
    main()
