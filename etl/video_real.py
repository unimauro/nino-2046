"""Video vertical: «En temperatura real, los próximos Niños serán más calientes».

Uso: ~/.venvs/nino-2046/bin/python etl/video_real.py
Salida: site/video/temperatura-real.mp4 (+ muestra en site/video/muestras/temperatura-real.jpg)

1950-2026: pico más caliente de cada año medido en el Pacífico central (Niño 3.4), base_calor.json n34.picos.
2027-2100: pico más caliente de cada década (mediana y banda 10-90 %) en los 400 futuros de la página,
con la misma cuenta que baseEn() y realDecadas() de site/js/app.js:
  temperatura real = normal del mes (1991-2020) + base de calentamiento + anomalía simulada + ajuste (−0.30 °C).
«Si no se hace nada»: escenario tend con base «nada» (0.8 × IPCC SSP5-8.5).
«Si el mundo cambia»: k(t) de ESC.cambia.k con base «cambia» (0.8 × IPCC SSP1-2.6).
"""
import json
import math

import numpy as np
from PIL import Image, ImageDraw

import informes as I
import video as V

BASE = json.loads((V.DATOS / "base_calor.json").read_text())
mod = I.mod
T0F = I.T0F


# ---------------- copia de ESC.cambia.k (app.js) ----------------
def k_cambia(m):
    a = T0F + m / 12
    k0 = mod["escala_ruido"]["1.5"]
    return k0 + (1.27 - k0) * max(0, a - 2027) / 23 if a <= 2050 else 1.27 + (0.13 * (a - 2050)) / 50


I.ESC["cambia"] = {"nombre": "Si el mundo cambia (1.5-2 °C)", "k": k_cambia, "nota": ""}


# ---------------- copia de baseEn() y realDecadas() (app.js) ----------------
def interp(pts, x):
    if x <= pts[0][0]:
        return pts[0][1]
    for i in range(1, len(pts)):
        if x <= pts[i][0]:
            a, va = pts[i - 1]
            b, vb = pts[i]
            return va + ((vb - va) * (x - a)) / (b - a)
    return pts[-1][1]


def baseEn(a, tipo="obs", reg="n34"):
    def obsB(x):
        return (BASE[reg]["tendencia_decada"] / 10) * (x - 2005)
    if tipo == "obs" or a <= 2026:
        return obsB(min(a, a if tipo == "obs" else 2026))
    g = BASE["gsat"][tipo]
    return obsB(2026) + BASE["meta"]["ratio_mar_global"] * (interp(g, a) - interp(g, 2026))


def realDecadas(id_, tipo):
    c = I.futuros(id_)
    mes0 = mod["inicio_futuro"]["mes"]
    cl = BASE["n34"]["clim"]
    aj = BASE["meta"]["ajuste_modelo"]
    dec = []
    d0 = 2027
    while d0 + 10 <= 2101:
        dec.append({"a0": d0, "a1": min(d0 + 10, 2101), "v": []})
        d0 += 10
    nm = len(c[0]["x"])
    add = np.array([cl[(mes0 + m) % 12] + baseEn(T0F + m / 12, tipo) for m in range(nm)])
    idx = np.array([math.floor((T0F + m / 12 - 2027) / 10) for m in range(nm)])
    for f in c:
        v = add + f["x"].astype(np.float64) + aj
        for i, d in enumerate(dec):
            d["v"].append(v[idx == i].max())
    q = lambda v, p: sorted(v)[int(math.floor(len(v) * p))]
    return [{"a0": d["a0"], "a1": d["a1"], "p10": q(d["v"], .1), "p50": q(d["v"], .5), "p90": q(d["v"], .9)} for d in dec]


def dec_en(r, a):
    return next(d for d in r if d["a0"] <= a < d["a1"])



# ---------------- dibujo ----------------
W, H = 1080, 1920
ROJO, CELESTE, ROSA, AMAR = (239, 68, 68), (56, 189, 248), (240, 171, 252), (251, 191, 36)
GRIS = (147, 167, 184)
A0, A1, Y0, Y1 = 1950, 2101, 26.0, 33.5
CX, CY, CW, CH = 0, 640, W, 940          # caja del gráfico en el cuadro
ML, MR, MT, MB = 100, 40, 20, 60
S = 3                                     # sobremuestreo
DEST = (1982, 1997, 2015, 2026)


def X(a):
    return ML + (a - A0) / (A1 - A0) * (CW - ML - MR)


def Y(v):
    return MT + (Y1 - v) / (Y1 - Y0) * (CH - MT - MB)


def capa():
    im = Image.new("RGBA", (CW * S, CH * S), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def bajar(im):
    return im.resize((CW, CH), Image.LANCZOS)


def discontinua(d, pts, col, ancho, on=10, off=7):
    """Línea discontinua sobre una polilínea (en coordenadas ya escaladas)."""
    resto, pinta = on, True
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        p = 0.0
        while p < L:
            q = min(L, p + resto)
            if pinta:
                d.line([(x0 + (x1 - x0) * p / L, y0 + (y1 - y0) * p / L), (x0 + (x1 - x0) * q / L, y0 + (y1 - y0) * q / L)], fill=col, width=ancho)
            resto -= q - p
            p = q
            if resto <= 0:
                pinta = not pinta
                resto = on if pinta else off


def escalon(r, campo):
    pts = []
    for d in r:
        pts += [(X(d["a0"]) * S, Y(d[campo]) * S), (X(d["a1"]) * S, Y(d[campo]) * S)]
    return pts


def main():
    picos = [(p[0], p[1]) for p in BASE["n34"]["picos"]]
    rec = next(v for a, v in picos if a == 2026)
    nada, cambia = realDecadas("tend", "nada"), realDecadas("cambia", "cambia")
    n70, c70 = dec_en(nada, 2070), dec_en(cambia, 2070)
    n50, c50 = dec_en(nada, 2050), dec_en(cambia, 2050)
    print("2047-56 nada %.3f cambia %.3f · 2067-76 nada %.3f cambia %.3f" % (n50["p50"], c50["p50"], n70["p50"], c70["p50"]))
    f1 = lambda v: f"{v:.1f}"

    # --- fondo del gráfico: rejilla, ejes, zona simulada
    fondo, d = capa()
    d.rectangle([X(2026.9) * S, MT * S, (CW - MR) * S, (CH - MB) * S], fill=(255, 255, 255, 12))
    for v in range(27, 34):
        y = Y(v) * S
        d.line([(ML * S, y), ((CW - MR) * S, y)], fill=V.REJA + (255,), width=S)
        V.texto(d, ((ML - 14) * S, y + 10 * S), f"{v}°", V.F("sans", 30 * S), V.TENUE, "rs")
    for a in range(1960, 2101, 20):
        V.texto(d, (X(a) * S, (CH - 14) * S), str(a), V.F("sans", 30 * S), V.TENUE, "ms")
    fondo = bajar(fondo)

    # --- medido: línea del pico de cada año + puntos destacados
    med, d = capa()
    pts = [(X(a + 0.5) * S, Y(v) * S) for a, v in picos]
    d.line(pts, fill=(200, 214, 226, 255), width=3 * S, joint="curve")
    for a, v in picos:
        if a in DEST:
            r = (13 if a == 2026 else 10) * S
            col = ROSA if a == 2026 else ROJO
            x, y = X(a + 0.5) * S, Y(v) * S
            d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=V.SOMBRA, width=2 * S)
    med = bajar(med)

    # --- récord 2026 (punteada)
    recl, d = capa()
    discontinua(d, [(ML * S, Y(rec) * S), ((CW - MR) * S, Y(rec) * S)], ROSA + (255,), 3 * S, 16 * S, 10 * S)
    recl = bajar(recl)

    # --- futuro: banda 10-90 % y mediana por década
    fut, d = capa()
    for r, col, banda in ((nada, ROJO, True), (cambia, CELESTE, True)):
        if banda:
            arr, aba = escalon(r, "p90"), escalon(r, "p10")
            d.polygon(arr + aba[::-1], fill=col + (60 if col == ROJO else 45,))
    for r, col, cont in ((nada, ROJO, True), (cambia, CELESTE, False)):
        pts = escalon(r, "p50")
        if cont:
            d.line(pts, fill=col + (255,), width=6 * S, joint="curve")
        else:
            discontinua(d, pts, col + (255,), 6 * S, 18 * S, 11 * S)
    fut = bajar(fut)

    # --- cuadro base
    bi = Image.new("RGB", (W, H), V.FONDO)
    d = ImageDraw.Draw(bi)
    V.texto(d, (60, 150), "En temperatura real,", V.F("serif_b", 82), V.BLANCO)
    V.texto(d, (60, 240), "los próximos Niños", V.F("serif_b", 82), V.BLANCO)
    V.texto(d, (60, 330), "serán más calientes", V.F("serif_b", 82), (248, 113, 113))
    V.texto(d, (62, 392), "Pico más caliente del Pacífico central (Niño 3.4), en °C", V.F("sans", 32), V.TENUE)
    bi.paste(fondo, (CX, CY), fondo)
    V.texto(d, (W / 2, 1880), "Datos: NOAA ERSST/OISST · IPCC AR6 · simulación propia", V.F("sans", 28), V.TENUE, "ms")
    base = bi

    def leyenda(d, y0, hasta):
        V.texto(d, (60, y0), "— Medido: pico de cada año", V.F("sans_b", 32), (200, 214, 226))
        if hasta > 2027:
            V.texto(d, (60, y0 + 50), "— Si no se hace nada", V.F("sans_b", 32), ROJO)
            V.texto(d, (60 + d.textlength("— Si no se hace nada", font=V.F("sans_b", 32)) + 30, y0 + 50),
                    "- - Si el mundo cambia", V.F("sans_b", 32), CELESTE)
            V.texto(d, (60, y0 + 94), "pico de cada década: mediana de 400 futuros; banda: 8 de cada 10",
                    V.F("sans", 28), V.TENUE)

    # --- guion: (año, fase)
    FPS = V.FPS
    cuadros = [(1950.0, None)] * int(1.2 * FPS)
    n1 = int(13.5 * FPS)
    for k in range(n1):
        f = k / n1
        cuadros.append((1950 + (2027 - 1950) * f, None))
    cuadros += [(2027.0, "pausa")] * int(1.6 * FPS)
    n2 = int(13.0 * FPS)
    for k in range(n2 + 1):
        f = k / n2
        cuadros.append((2027 + (2097 - 2027) * (3 * f * f - 2 * f ** 3), None))
    cuadros += [(2097.0, None)] * int(0.6 * FPS)
    cuadros += [(2097.0, "fin")] * int(5.0 * FPS)

    enc = V.Codificador(V.SALIDA / "temperatura-real.mp4", W, H, crf=24)
    for i, (t, fase) in enumerate(cuadros):
        im = base.copy()
        xt = X(min(t, 2027) if t <= 2027 else t)
        if fase == "fin":  # resalta la década de 2070
            ImageDraw.Draw(im).rectangle([CX + X(2067), CY + MT, CX + X(2077), CY + CH - MB], outline=(248, 250, 252), width=2)
        # medido, recortado hasta el año en curso
        xm = int(round(min(X(min(t, 2027)), CW)))
        if xm > 0:
            im.paste(med.crop((0, 0, xm, CH)), (CX, CY), med.crop((0, 0, xm, CH)))
        if t >= 2027:
            im.paste(recl, (CX, CY), recl)
            xf = int(round(X(t)))
            if t > 2027:
                c = fut.crop((0, 0, xf, CH))
                im.paste(c, (CX, CY), c)
        d = ImageDraw.Draw(im)
        # etiquetas de los Niños destacados
        for a, v in picos:
            if a in DEST and t >= a + 0.5:
                if a == 2026:
                    V.texto(d, (CX + X(a + 0.5) - 8, CY + Y(v) - 22), "2026", V.F("sans_b", 34), ROSA, "rs", borde=4)
                else:
                    V.texto(d, (CX + X(a + 0.5), CY + Y(v) - 24), f"{a}", V.F("sans_b", 30), V.BLANCO, "ms", borde=4)
        if t >= 2027:
            V.texto(d, (CX + ML + 8, CY + Y(rec) + 40), f"récord 2026: {f1(rec)} °C", V.F("sans_b", 28), ROSA, "ls", borde=4)
        # cursor
        if fase != "fin":
            x = CX + X(t if t > 2027 else min(t + 0.5, 2026.9))
            d.line([(x, CY + MT), (x, CY + CH - MB)], fill=V.BLANCO, width=2)
        if t > 2027 and fase != "fin":
            for r, col in ((nada, ROJO), (cambia, CELESTE)):
                dd = next((q for q in r if q["a0"] <= t < q["a1"]), r[-1])
                y = CY + Y(dd["p50"])
                rr = 9
                d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=col, outline=V.SOMBRA, width=2)
            yn, yc = CY + Y(next((q for q in nada if q["a0"] <= t < q["a1"]), nada[-1])["p50"]), CY + Y(next((q for q in cambia if q["a0"] <= t < q["a1"]), cambia[-1])["p50"])
        # año y frase
        if fase == "fin":
            d.rectangle([0, 0, W, 610], fill=V.FONDO)
            V.texto(d, (60, 120), "Hacia 2070, el pico más caliente:", V.F("sans_b", 46), V.BLANCO)
            V.texto(d, (62, 168), "década 2067-76 · mediana de 400 futuros simulados", V.F("sans", 30), V.TENUE)
            for cx_, val, col, l1 in ((60, n70["p50"], ROJO, "Si no se hace nada"), (580, c70["p50"], CELESTE, "Si el mundo cambia")):
                num = f1(val)
                V.texto(d, (cx_ - 4, 360), num, V.F("serif_b", 170), col)
                V.texto(d, (cx_ + d.textlength(num, font=V.F("serif_b", 170)) + 8, 360), "°C", V.F("sans_b", 56), col)
                V.texto(d, (cx_, 425), l1, V.F("sans_b", 38), col)
            V.texto(d, (62, 490), f"Récord medido (2026): {f1(rec)} °C", V.F("sans_b", 32), ROSA)
            V.texto(d, (62, 560), "SIMULADO · no es pronóstico", V.F("sans_b", 34), AMAR)
            # frase final en la zona de la leyenda
            d.rectangle([0, CY + CH, W, 1840], fill=V.FONDO)
            V.texto(d, (60, CY + CH + 70), "Bajar emisiones no evita lo que ya viene,", V.F("serif_b", 48), V.BLANCO)
            V.texto(d, (60, CY + CH + 135), "pero frena que siga subiendo.", V.F("serif_b", 48), AMAR)
        else:
            ano = min(int(t), 2026) if t <= 2027 else int(t)
            V.texto(d, (60, 560), str(ano), V.F("serif_b", 124), V.BLANCO)
            xa = 60 + d.textlength("2099", font=V.F("serif_b", 124)) + 30
            if t <= 2027:
                V.texto(d, (xa, 560), "Medido", V.F("sans_b", 48), (200, 214, 226))
                if fase == "pausa":
                    V.texto(d, (xa, 500), f"récord: {f1(rec)} °C", V.F("sans_b", 40), ROSA)
            else:
                V.texto(d, (xa, 500), "SIMULADO", V.F("sans_b", 48), AMAR)
                V.texto(d, (xa, 556), "no es pronóstico", V.F("sans_b", 40), AMAR)
            leyenda(d, CY + CH + 60, t)
        fr = np.asarray(im)
        enc.poner(fr)
        if fase == "fin":
            enc.muestra = fr.copy()
    enc.cerrar()
    V.revisar(enc, "temperatura-real")


if __name__ == "__main__":
    main()
