"""Informes PDF por escenario (site/pdf/escenario-<id>.pdf) y de la situación actual (site/pdf/hoy.pdf).

Reimplementa en Python/numpy las mismas reglas que site/js/modelo.js y site/js/app.js:
- oscilador de recarga estocástico con 4 subpasos (simular), media de 3 meses (media3),
- regla de eventos: media de 3 meses >= 0.5 °C durante >= 5 meses, salvo el evento ya en curso al inicio,
- 400 futuros desde los estados iniciales de modelo.json, semilla 20261130,
- escenarios hist, tend, cambia, tend2, cat, cat2 con las mismas fórmulas de k y de la tendencia,
- temperatura real (baseEn y realDecadas de app.js) con site/data/base_calor.json.

El generador aleatorio (mulberry32 + método polar) se replica bit a bit, así que las cifras deberían coincidir
con las de la página salvo diferencias de redondeo en la última cifra de cos/log entre plataformas.

Uso: ~/.venvs/nino-2046/bin/python etl/informes.py
"""
from __future__ import annotations

import datetime as dt
import io
import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.enums import TA_CENTER  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle  # noqa: E402
from reportlab.lib.units import cm  # noqa: E402
from reportlab.pdfbase import pdfmetrics  # noqa: E402
from reportlab.pdfbase.ttfonts import TTFont  # noqa: E402
from reportlab.platypus import (  # noqa: E402
    Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "site" / "data"
SALIDA = RAIZ / "site" / "pdf"
obs = json.loads((DATOS / "observado.json").read_text())
mod = json.loads((DATOS / "modelo.json").read_text())
BASE = json.loads((DATOS / "base_calor.json").read_text())
VERANO = json.loads((DATOS / "verano.json").read_text())
RIESGO = json.loads((DATOS / "riesgo_regiones.json").read_text())
RDIST = json.loads((DATOS / "riesgo_distritos_min.json").read_text())

P = mod["parametros"]
T0F = mod["inicio_futuro"]["anio"] + mod["inicio_futuro"]["mes"] / 12
FIN, N = 2101, 400
MESES = int(math.floor((FIN - T0F) * 12 + 0.5))
ANIOS_F = FIN - 2027
SEMILLA = 20261130
PIE = "Elaborado por Unimauro · unimauro.github.io · Creemos en el Amor de los Seres Humanos"

# ---------------------------------------------------------------- generador (copia de crearRng)
M32 = 0xFFFFFFFF


def _imul(a: int, b: int) -> int:
    return (a * b) & M32


def normales(semilla: int, n: int) -> np.ndarray:
    """Sucesión de normales idéntica a crearRng(semilla).normal() llamada n veces."""
    a = semilla & M32
    out = np.empty(n)
    i = 0
    log, sqrt = math.log, math.sqrt
    while i < n:
        while True:
            a = (a + 0x6D2B79F5) & M32
            t = _imul(a ^ (a >> 15), 1 | a)
            t = ((t + _imul(t ^ (t >> 7), 61 | t)) & M32) ^ t
            u1 = (t ^ (t >> 14)) / 4294967296
            a = (a + 0x6D2B79F5) & M32
            t = _imul(a ^ (a >> 15), 1 | a)
            t = ((t + _imul(t ^ (t >> 7), 61 | t)) & M32) ^ t
            u2 = (t ^ (t >> 14)) / 4294967296
            x, y = 2 * u1 - 1, 2 * u2 - 1
            r2 = x * x + y * y
            if 0 < r2 < 1:
                break
        f = sqrt((-2 * log(r2)) / r2)
        out[i] = x * f
        if i + 1 < n:
            out[i + 1] = y * f
        i += 2
    return out


SUB = 4
RUIDO = normales(SEMILLA, N * MESES * SUB).reshape(N, MESES, SUB)  # mismo orden: corrida, mes, subpaso
INI = np.array([mod["estados_iniciales"][i % len(mod["estados_iniciales"])] for i in range(N)])


# ---------------------------------------------------------------- escenarios (copia de ESC y tendencia())
def tendencia(factor: float):
    pts = [p for p in obs["sd30"] if p[0] >= 1945]
    n = len(pts)
    mx = sum(p[0] for p in pts) / n
    my = sum(p[1] for p in pts) / n
    pend = sum((p[0] - mx) * (p[1] - my) for p in pts) / sum((p[0] - mx) ** 2 for p in pts)
    sd0 = mod["modelo_100k_anios"]["sd"]

    def rEn(a):
        return 1.09 + (factor * pend * max(0, a - 2027)) / sd0

    def kEn(a):
        return max(0.5, 1 + (rEn(a) - 1) / 0.65)

    return (lambda m: kEn(T0F + m / 12)), rEn, pend


R15, R20 = mod["escala_ruido"]["1.5"], mod["escala_ruido"]["2.0"]
k_tend, rEn_tend, PEND = tendencia(1)
k_tend2, rEn_tend2, _ = tendencia(2)


def k_cat2(m):
    a = T0F + m / 12
    return 2.5 if a <= 2060 else 2.5 + (R15 - 2.5) * min(1, (a - 2060) / 40)


def k_cambia(m):
    a = T0F + m / 12
    k0 = R15
    return k0 + (1.27 - k0) * max(0, a - 2027) / 23 if a <= 2050 else 1.27 + (0.13 * (a - 2050)) / 50


def r0(v):  # Math.round
    return int(math.floor(v + 0.5))


ESC = {
    "hist": {"nombre": "Promedio 1950-2025", "k": lambda m: 1.0,
             "nota": "El Pacífico se comporta como el promedio de 1950 a 2025. Es la calibración del modelo, pero queda por debajo de lo observado en las últimas décadas."},
    "tend": {"nombre": "Si no se hace nada: la tendencia sigue", "k": k_tend,
             "nota": f"Supuesto, no proyección: parte de la variabilidad actual (+9 % sobre el promedio 1950-2025) y sigue creciendo al ritmo observado desde 1945 (+{PEND * 1000:.1f} milésimas de °C por año): +{r0((rEn_tend(2060) - 1) * 100)} % en 2060 y +{r0((rEn_tend(2100) - 1) * 100)} % en 2100. Esa pendiente todavía no se distingue del azar con 156 años de datos y ninguna proyección publicada respalda prolongarla: es lo que pasaría si nada la frena."},
    "cambia": {"nombre": "Si el mundo cambia (1.5-2 °C)", "k": k_cambia,
               "nota": "Supuesto calibrado con la literatura, no pronóstico: el mundo baja sus emisiones y el calentamiento se estabiliza entre 1.5 y 2 °C. Aun así, según Wang et al. (2017, <i>Nature Climate Change</i> 7:568), los Niños extremos se duplican hacia 2050 porque el océano sigue ajustándose, y después suben despacio. Cambiar el consumo no evita lo que ya viene hasta 2050: evita que siga escalando después."},
    "tend2": {"nombre": "Tendencia acelerada (×2)", "k": k_tend2,
              "nota": f"Supuesto más alarmista, no proyección: la variabilidad crece al doble del ritmo observado desde 1945: +{r0((rEn_tend2(2060) - 1) * 100)} % en 2060 y +{r0((rEn_tend2(2100) - 1) * 100)} % en 2100. Sirve para ver qué pasaría si el calentamiento acelera el cambio; ningún estudio publicado lo proyecta."},
    "cat": {"nombre": "Catastrófico: un Niño fuerte cada 3-4 años", "k": lambda m: 2.5,
            "nota": "Escenario de crisis, no proyección: la energía del Pacífico sube 2.5 veces sobre la calibración y se mantiene hasta 2100. En los 400 futuros de la página da un Niño fuerte cada 3.8 años y uno muy fuerte cada 4.8. Ningún estudio publicado lo proyecta; sirve para medir qué pasaría si El Niño fuerte se volviera casi permanente."},
    "cat2": {"nombre": "Catastrófico hasta 2060, luego baja", "k": k_cat2,
             "nota": "Escenario de crisis, no proyección: un Niño fuerte cada 3-4 años hasta 2060 y después la energía del Pacífico baja poco a poco hasta la variabilidad actual en 2100, como si el calentamiento se frenara."},
}
IDS = ["hist", "tend", "cambia", "tend2", "cat", "cat2"]


# ---------------------------------------------------------------- modelo (copia de simular, media3, eventos)
def simular(kf) -> np.ndarray:
    """Las 400 corridas a la vez. Misma aritmética y mismo orden de operaciones que modelo.js."""
    a, c, w, r, d, s, b = (P[x] for x in "acwrdsb")
    dt_ = 1 / SUB
    raiz = math.sqrt(dt_)
    T = INI[:, 0].astype(float).copy()
    h = INI[:, 1].astype(float).copy()
    out = np.empty((N, MESES), dtype=np.float32)
    mes0 = mod["inicio_futuro"]["mes"]
    for m in range(MESES):
        sm = s * kf(m)
        mes = (mes0 + m) % 12
        g = a + c * math.cos((2 * math.pi * (mes - 11)) / 12)
        for i in range(SUB):
            dT = (g * T + w * h - d * T * T * T) * dt_ + sm * (1 + b * np.maximum(T, 0)) * RUIDO[:, m, i] * raiz
            dh = (-w * T - r * h) * dt_
            T = T + dT
            h = h + dh
        out[:, m] = T
    return out


def media3(x: np.ndarray) -> np.ndarray:
    y = x.copy()
    x64 = x.astype(np.float64)
    y[:, 1:-1] = ((x64[:, :-2] + x64[:, 1:-1] + x64[:, 2:]) / 3).astype(np.float32)
    return y


def categoria(p):
    return "muy_fuerte" if p >= 2 else "fuerte" if p >= 1.5 else "moderado" if p >= 1 else "debil"


def eventos(x: np.ndarray, t0: float, min_meses: int = 5):
    ev, i, n = [], 0, len(x)
    while i < n:
        if x[i] >= 0.5:
            j = k = i
            while j + 1 < n and x[j + 1] >= 0.5:
                j += 1
                if x[j] > x[k]:
                    k = j
            if j - i + 1 >= min_meses or i == 0:
                ev.append({"inicio": t0 + i / 12, "fin": t0 + (j + 1) / 12, "pico_t": t0 + k / 12,
                           "pico": float(x[k]), "cat": categoria(float(x[k])), "abierto": i == 0})
            i = j + 1
        else:
            i += 1
    return ev


_cache: dict = {}


def futuros(id_):
    if id_ not in _cache:
        x = media3(simular(ESC[id_]["k"]))
        _cache[id_] = [{"x": x[i], "ev": eventos(x[i], T0F)} for i in range(N)]
    return _cache[id_]


# ---------------------------------------------------------------- estadísticas (copia de app.js)
REC = next((e["pico"] for e in obs["eventos34"] if e["en_curso"]), max(e["pico"] for e in obs["eventos34"]))


def resumen(id_):
    nF = nMF = conMF46 = 0
    hasta46 = []
    for f in futuros(id_):
        nuevos = [e for e in f["ev"] if not e["abierto"]]
        nF += sum(e["pico"] >= 1.5 for e in nuevos)
        nMF += sum(e["pico"] >= 2 for e in nuevos)
        hasta46.append(sum(e["pico"] >= 1.5 and e["pico_t"] < 2047 for e in nuevos))
        conMF46 += any(e["pico"] >= 2 and e["pico_t"] < 2047 for e in nuevos)
    hasta46.sort()
    return {"cadaF": N * ANIOS_F / nF, "cadaMF": N * ANIOS_F / nMF, "pMF46": conMF46 / N,
            "med46": hasta46[N >> 1], "p10": hasta46[int(N * 0.1)], "p90": hasta46[int(N * 0.9)]}


def recuperacion(id_, R=5):
    g50 = g100 = 0
    en_rec = 0.0
    for f in futuros(id_):
        t = [e["pico_t"] for e in f["ev"] if e["pico"] >= 1.5]
        a50 = a100 = False
        cubierto, fin_prev = 0.0, 2027
        for i in range(len(t)):
            if i > 0 and t[i] - t[i - 1] < R:
                a100 = True
                if t[i] < 2051:
                    a50 = True
            ini, fin = max(t[i], fin_prev), min(t[i] + R, FIN)
            if fin > ini:
                cubierto += fin - ini
                fin_prev = fin
        g50 += a50
        g100 += a100
        en_rec += cubierto / ANIOS_F
    return {"p50": g50 / N, "p100": g100 / N, "enRec": en_rec / N}


def banda_anual(id_):
    nuevos = [[e for e in f["ev"] if not e["abierto"]] for f in futuros(id_)]
    filas = []
    for a in range(2031, 2097):
        mx = sorted(max([0.0] + [e["pico"] for e in ev if a - 5 <= e["pico_t"] < a + 5]) for ev in nuevos)
        filas.append((a, mx[int(N * 0.1)], mx[N >> 1], mx[int(N * 0.9)]))

    def prob(a, b):
        return sum(any(a <= e["pico_t"] < b and e["pico"] > REC for e in ev) for ev in nuevos) / N

    return {"filas": filas, "p1": prob(2027, 2051), "p2": prob(2051, 2101)}


def picos_periodo(id_):
    c = futuros(id_)
    out = []
    for a, b in [(2027, 2050), (2051, 2075), (2076, 2101)]:
        mx = sorted(max([0.0] + [e["pico"] for e in f["ev"] if not e["abierto"] and a <= e["pico_t"] < b]) for f in c)
        out.append((f"{a}-{min(b, 2100)}", mx[N >> 1], sum(v > REC for v in mx) / N))
    return out


IMP = {"pAlto": 2 / 3, "peruPib": (4.5, 7), "peruUsd": (3283, 3500), "peruDamn": 531104, "ecuUsd": 2882}


def impacto(id_):
    dec = [0.0] * 8
    mf, fu = [], []
    for f in futuros(id_):
        nuevos = [e for e in f["ev"] if not e["abierto"]]
        mf.append(sum(e["pico"] >= 2 for e in nuevos))
        fu.append(sum(e["pico"] >= 1.5 for e in nuevos))
        for e in nuevos:
            if e["pico"] >= 2:
                d = math.floor((e["pico_t"] - 2020) / 10)
                if 0 <= d < 8:
                    dec[d] += 1 / N

    def q(v, p):
        return sorted(v)[int(len(v) * p)]

    r = {"mf": sum(mf) / N, "mf10": q(mf, 0.1), "mf90": q(mf, 0.9), "fu": sum(fu) / N,
         "fu10": q(fu, 0.1), "fu90": q(fu, 0.9), "dec": dec, "rec": recuperacion(id_, 5)}
    r["alto"] = r["mf"] * IMP["pAlto"]
    return r


def en_curso(id_):
    o = next((e for e in obs["eventos34"] if e["en_curso"]), None)
    c = [next((e for e in f["ev"] if e["abierto"]), None) for f in futuros(id_)]
    c = [e for e in c if e]
    pico = sorted(max(e["pico"], o["pico"] if o else 0) for e in c)
    fin = sorted(e["fin"] for e in c)

    def q(v, p):
        return v[int(len(v) * p)]

    return {"o": o, "n": len(c), "pico": [q(pico, p) for p in (0.1, 0.5, 0.9)], "fin": [q(fin, p) for p in (0.1, 0.5, 0.9)]}


# ---------------------------------------------------------------- temperatura real (copia de baseEn y realDecadas)
ESC_BASE = {"tend": "nada", "tend2": "nada", "cat": "nada", "cat2": "nada", "cambia": "cambia"}


def tipo_base(id_):
    return ESC_BASE.get(id_, "obs")


def interp(pts, x):
    if x <= pts[0][0]:
        return pts[0][1]
    for i in range(1, len(pts)):
        if x <= pts[i][0]:
            a, va = pts[i - 1]
            b, vb = pts[i]
            return va + ((vb - va) * (x - a)) / (b - a)
    return pts[-1][1]


def base_en(a, tipo="obs", reg="n34"):
    def obsB(x):
        return (BASE[reg]["tendencia_decada"] / 10) * (x - 2005)

    if tipo == "obs" or a <= 2026:
        return obsB(min(a, a if tipo == "obs" else 2026))
    return obsB(2026) + BASE["meta"]["ratio_mar_global"] * (interp(BASE["gsat"][tipo], a) - interp(BASE["gsat"][tipo], 2026))


REC_REAL = next(p[1] for p in BASE["n34"]["picos"] if p[0] == 2026)
_cache_real: dict = {}


def real_decadas(id_, tipo):
    clave = id_ + tipo
    if clave in _cache_real:
        return _cache_real[clave]
    c, mes0, cl, aj = futuros(id_), mod["inicio_futuro"]["mes"], BASE["n34"]["clim"], BASE["meta"]["ajuste_modelo"]
    dec = []
    d0 = 2027
    while d0 + 10 <= 2101:
        dec.append({"a0": d0, "a1": min(d0 + 10, 2101), "v": []})
        d0 += 10
    # base y normal por mes: dependen solo de m, se calculan una vez (misma aritmética que app.js)
    am = [T0F + m / 12 for m in range(MESES)]
    fondo = np.array([cl[(mes0 + m) % 12] + base_en(am[m], tipo) for m in range(MESES)])
    idx = np.array([math.floor((a - 2027) / 10) for a in am])
    sup = {2050: 0, 2070: 0, 2100: 0}
    for f in c:
        v = (fondo + f["x"].astype(np.float64)) + aj
        for i, d in enumerate(dec):
            d["v"].append(float(v[idx == i].max()))
        sobre = np.nonzero(v > REC_REAL)[0]
        primero = am[sobre[0]] if len(sobre) else None
        for y in sup:
            if primero is not None and primero < y:
                sup[y] += 1

    def q(v, p):
        return sorted(v)[int(math.floor(len(v) * p))]

    r = {"dec": [{"a0": d["a0"], "a1": d["a1"], "p10": q(d["v"], 0.1), "p50": q(d["v"], 0.5), "p90": q(d["v"], 0.9)} for d in dec],
         "sup": {y: n / N for y, n in sup.items()}}
    _cache_real[clave] = r
    return r


def dec_de(r, a):
    return next(d for d in r["dec"] if d["a0"] <= a < d["a1"])


# ---------------------------------------------------------------- formato
MESL = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "setiembre", "octubre", "noviembre", "diciembre"]


def fecha_l(t):
    return f"{MESL[r0((t % 1) * 12) % 12]} de {math.floor(t + 1e-6)}"


def f1(v):
    return f"{v:,.1f}"


def pct(v):
    return f"{r0(v * 100)} %"


def fmt(v):
    return f"{r0(v):,}"


def anio_ev(e):
    mi = r0(e["pico_t"] * 12)
    y = mi // 12 - (0 if mi % 12 >= 6 else 1)
    return f"{y}-{str(y + 1)[2:]}" + (" (con pocas mediciones)" if y < 1950 else "")


# ---------------------------------------------------------------- tipografía y estilos
FUENTES = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
pdfmetrics.registerFont(TTFont("DV", str(FUENTES / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DVB", str(FUENTES / "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFont(TTFont("DVI", str(FUENTES / "DejaVuSans-Oblique.ttf")))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB", italic="DVI", boldItalic="DVB")
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": "#888", "axes.labelcolor": "#333",
                     "xtick.color": "#444", "ytick.color": "#444"})

TINTA, TENUE, ROJO, AZUL, AMBAR, LILA = "#1b2733", "#5a6b7a", "#c0392b", "#2d7fb8", "#d99a00", "#a3489e"
ST = {
    "titulo": ParagraphStyle("titulo", fontName="DVB", fontSize=24, leading=29, textColor=TINTA, spaceAfter=8),
    "subt": ParagraphStyle("subt", fontName="DV", fontSize=13, leading=17, textColor=TENUE, spaceAfter=14),
    "h1": ParagraphStyle("h1", fontName="DVB", fontSize=14.5, leading=18, textColor=TINTA, spaceBefore=6, spaceAfter=6),
    "h2": ParagraphStyle("h2", fontName="DVB", fontSize=11, leading=14, textColor=TINTA, spaceBefore=8, spaceAfter=4),
    "p": ParagraphStyle("p", fontName="DV", fontSize=9.6, leading=13.6, textColor=TINTA, spaceAfter=5),
    "nota": ParagraphStyle("nota", fontName="DV", fontSize=8.3, leading=11.3, textColor=TENUE, spaceAfter=4),
    "aviso": ParagraphStyle("aviso", fontName="DV", fontSize=10, leading=14.2, textColor=TINTA),
    "celda": ParagraphStyle("celda", fontName="DV", fontSize=8.8, leading=11.4, textColor=TINTA),
    "celdab": ParagraphStyle("celdab", fontName="DVB", fontSize=8.8, leading=11.4, textColor=TINTA),
    "kpi_v": ParagraphStyle("kpi_v", fontName="DVB", fontSize=17, leading=20, textColor=TINTA, alignment=TA_CENTER),
    "kpi_k": ParagraphStyle("kpi_k", fontName="DV", fontSize=8.2, leading=10.5, textColor=TENUE, alignment=TA_CENTER),
}
ANCHO = A4[0] - 3.6 * cm


def P_(t, s="p"):
    return Paragraph(t, ST[s])


def figura(fig, ancho_cm):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    buf.seek(0)
    img = Image(buf)
    ratio = img.imageHeight / img.imageWidth
    img.drawWidth = ancho_cm * cm
    img.drawHeight = ancho_cm * cm * ratio
    return img


def tabla(filas, anchos, cabecera=True, zebra=True):
    datos = [[P_(str(c), "celdab" if (cabecera and i == 0) else "celda") for c in fila] for i, fila in enumerate(filas)]
    t = Table(datos, colWidths=[a * cm for a in anchos], hAlign="LEFT")
    estilo = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LINEBELOW", (0, 0), (-1, 0), 0.8, colors.HexColor("#8a99a8")),
              ("LINEBELOW", (0, -1), (-1, -1), 0.5, colors.HexColor("#c5cfd8")),
              ("TOPPADDING", (0, 0), (-1, -1), 3.2), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.2)]
    if zebra:
        for i in range(1, len(filas), 2):
            estilo.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#f2f5f8")))
    t.setStyle(TableStyle(estilo))
    return t


def caja(contenido, fondo="#fff6df", borde="#e0b84a"):
    t = Table([[contenido]], colWidths=[ANCHO])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(fondo)),
                           ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor(borde)),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                           ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    return t


def kpis(items):
    celdas = [[P_(v, "kpi_v"), Spacer(1, 2), P_(k, "kpi_k")] for v, k in items]
    w = ANCHO / len(items)
    t = Table([celdas], colWidths=[w] * len(items))
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#c5cfd8")),
                           ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#c5cfd8")),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 7),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 7), ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f7f9fb"))]))
    return t


def pie(canvas, doc):
    canvas.saveState()
    canvas.setFont("DV", 7.6)
    canvas.setFillColor(colors.HexColor(TENUE))
    canvas.drawString(1.8 * cm, 1.1 * cm, PIE)
    canvas.drawRightString(A4[0] - 1.8 * cm, 1.1 * cm, f"pág. {doc.page}")
    canvas.setStrokeColor(colors.HexColor("#c5cfd8"))
    canvas.line(1.8 * cm, 1.45 * cm, A4[0] - 1.8 * cm, 1.45 * cm)
    canvas.restoreState()


def documento(ruta, titulo, historia):
    doc = SimpleDocTemplate(str(ruta), pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm, topMargin=1.6 * cm,
                            bottomMargin=2.0 * cm, title=titulo, author="Unimauro",
                            subject="El Niño 1870-2100: escenarios, no pronósticos", creator="etl/informes.py")
    doc.build(historia, onFirstPage=pie, onLaterPages=pie)


# ---------------------------------------------------------------- gráficos
T_OBS = obs["inicio"] + np.arange(len(obs["n34"])) / 12
N34 = np.array([np.nan if v is None else v for v in obs["n34"]])
EV34 = obs["eventos34"]


def grafico_serie(id_, desde=1870):
    B = banda_anual(id_)
    f = np.array(B["filas"])
    fig, ax = plt.subplots(figsize=(10, 3.9))
    m = T_OBS >= desde
    t, v = T_OBS[m], np.nan_to_num(N34[m])
    ax.fill_between(t, 0, v, where=v >= 0, color=ROJO, alpha=0.75, lw=0, interpolate=True)
    ax.fill_between(t, 0, v, where=v < 0, color=AZUL, alpha=0.6, lw=0, interpolate=True)
    x0 = futuros(id_)[0]["x"]
    tf = T0F + np.arange(MESES) / 12
    ax.fill_between(tf, 0, x0, where=x0 >= 0, color=ROJO, alpha=0.16, lw=0, interpolate=True)
    ax.fill_between(tf, 0, x0, where=x0 < 0, color=AZUL, alpha=0.14, lw=0, interpolate=True)
    ax.fill_between(f[:, 0], f[:, 1], f[:, 3], color=AMBAR, alpha=0.28, lw=0, label="Niño más fuerte de cada década: 8 de cada 10 futuros (p10-p90)")
    ax.plot(f[:, 0], f[:, 2], color=AMBAR, lw=2.2, label="ídem, futuro típico (mediana)")
    ax.hlines(REC, 2026.5, FIN, colors=LILA, linestyles="--", lw=1.3)
    ax.text(FIN - 1, REC + 0.12, f"2026: +{REC:.1f} °C", color=LILA, ha="right", fontsize=8.5, weight="bold")
    ax.axhline(1.5, color=ROJO, ls=":", lw=0.9, alpha=0.7)
    ax.text(desde + 1, 1.58, "fuerte: +1.5 °C", color=ROJO, fontsize=7.5, alpha=0.9)
    ax.axhline(0, color="#999", lw=0.6)
    ax.axvline(T0F, color=TINTA, lw=1.1)
    ax.text(T0F - 1.5, 3.75, "hoy", ha="right", fontsize=8.5, weight="bold")
    ax.text(T0F + 1.5, 3.75, "simulación, no pronóstico →", ha="left", fontsize=8, color=TENUE)
    for e in EV34:
        if e["pico"] >= 1.5 and e["pico_t"] >= desde:
            ax.plot(e["pico_t"], e["pico"] + 0.12, "v", ms=4.5, color="#7a1f16" if e["pico"] >= 2 else ROJO)
    ax.set_xlim(desde, FIN)
    ax.set_ylim(-2.7, 4.0)
    ax.set_ylabel("Niño 3.4 (°C, media de 3 meses)")
    ax.grid(axis="x", color="#e3e8ed", lw=0.6)
    ax.legend(loc="lower left", fontsize=7.5, frameon=False, ncol=2)
    return fig


def grafico_k(id_):
    kf = ESC[id_]["k"]
    t = T0F + np.arange(MESES) / 12
    k = np.array([kf(m) for m in range(MESES)])
    fig, ax = plt.subplots(figsize=(7.5, 1.9))
    ax.plot(t, k, color=ROJO, lw=2)
    ax.axhline(1, color="#999", lw=0.8, ls="--")
    ax.text(2028, 1.03, "calibración 1950-2025 (k = 1)", fontsize=7.2, color=TENUE, va="bottom")
    ax.set_ylim(0.6, max(2.7, k.max() + 0.2))
    ax.set_xlim(2026.5, FIN)
    ax.set_ylabel("multiplicador k")
    ax.set_title("Energía del ruido que mueve al Pacífico en este escenario", fontsize=8.5, loc="left", color=TINTA)
    ax.grid(color="#e3e8ed", lw=0.6)
    return fig


def grafico_decadas(id_):
    r, b = impacto(id_), impacto("hist")
    x = np.arange(8)
    fig, ax = plt.subplots(figsize=(8, 2.35))
    ax.bar(x - 0.2, b["dec"], 0.38, color="#9aa9b7", label="Promedio 1950-2025")
    if id_ != "hist":
        ax.bar(x + 0.2, r["dec"], 0.38, color=ROJO, label=ESC[id_]["nombre"].split(":")[0])
    ax.set_xticks(x, [f"{2020 + 10 * d}s" for d in range(8)])
    ax.set_ylabel("Niños muy fuertes")
    ax.set_title("Niños muy fuertes por década (promedio de 400 futuros; la década 2020 solo cuenta 2027-2029)", fontsize=8.5, loc="left")
    ax.legend(fontsize=7.5, frameon=False)
    ax.grid(axis="y", color="#e3e8ed", lw=0.6)
    return fig


def grafico_reciente():
    fig, ax = plt.subplots(figsize=(10, 3.2))
    m = T_OBS >= 1979
    t, v = T_OBS[m], np.nan_to_num(N34[m])
    ax.fill_between(t, 0, v, where=v >= 0, color=ROJO, alpha=0.75, lw=0, interpolate=True)
    ax.fill_between(t, 0, v, where=v < 0, color=AZUL, alpha=0.6, lw=0, interpolate=True)
    n12 = np.array([np.nan if x is None else x for x in obs["n12"]])[m]
    ax.plot(t, n12, color="#333", lw=0.8, alpha=0.65, label="Costa norte del Perú (Niño 1+2)")
    for e in EV34:
        if e["pico"] >= 2 and e["pico_t"] >= 1979:
            ax.annotate(f"{anio_ev(e)}\n+{e['pico']:.1f}", (e["pico_t"], e["pico"]), xytext=(0, 6), textcoords="offset points",
                        ha="center", fontsize=7.5, weight="bold", color="#7a1f16")
    ax.axhline(0, color="#999", lw=0.6)
    ax.axhline(1.5, color=ROJO, ls=":", lw=0.9, alpha=0.7)
    ax.set_xlim(1979, 2027.2)
    ax.set_ylim(-2.5, 6)
    ax.set_ylabel("°C (media de 3 meses)")
    ax.legend(loc="upper left", fontsize=7.5, frameon=False)
    ax.set_title("Pacífico central (Niño 3.4, relleno) y costa norte del Perú (Niño 1+2, línea), 1979-2026", fontsize=8.5, loc="left")
    ax.grid(axis="x", color="#e3e8ed", lw=0.6)
    return fig


def _escalon(ax, r, clave, **kw):
    xs, ys = [], []
    for d in r["dec"]:
        xs += [d["a0"], d["a1"]]
        ys += [d[clave], d[clave]]
    ax.plot(xs, ys, **kw)


def grafico_real(id_):
    t = tipo_base(id_)
    r = real_decadas(id_, t)
    fig, ax = plt.subplots(figsize=(10, 3.9))
    pk = BASE["n34"]["picos"]
    ax.plot([a + 0.5 for a, v, *_ in pk], [v for a, v, *_ in pk], color="#8a99a8", lw=0.9, label="medido: pico de cada año")
    alt = 0
    for a, v, *_ in pk:
        if v >= 28.6:
            ax.plot(a + 0.5, v, "o", ms=5 if v >= 29.4 else 4, color=LILA if v >= 29.4 else ROJO)
            if v >= 28.8 and v >= max(w for y, w, *_ in pk if abs(y - a) <= 2):
                ax.annotate(str(a), (a + 0.5, v), xytext=(0, 5 + 9 * (alt % 2)), textcoords="offset points", ha="center", fontsize=7)
                alt += 1
    xs, lo, hi = [], [], []
    for d in r["dec"]:
        xs += [d["a0"], d["a1"]]
        lo += [d["p10"]] * 2
        hi += [d["p90"]] * 2
    ax.fill_between(xs, lo, hi, color=ROJO, alpha=0.18, lw=0, label="pico más caliente de cada década: 8 de cada 10 futuros")
    _escalon(ax, r, "p50", color=ROJO, lw=2.4, label="ídem, mediana de los 400 futuros")
    if id_ != "cambia":
        _escalon(ax, real_decadas("cambia", "cambia"), "p50", color=AZUL, lw=1.8, ls="--", label="mediana si el mundo cambia")
    if t != "obs":
        _escalon(ax, real_decadas(id_, "obs"), "p50", color="#555", lw=1.2, ls=":", label="mediana con la tendencia medida de fondo")
    ax.axhline(REC_REAL, color=LILA, ls="--", lw=1.1)
    ax.text(1951, REC_REAL + 0.08, f"récord 2026: {REC_REAL:.2f} °C", color=LILA, fontsize=8, weight="bold")
    ax.axvline(2026.9, color=TINTA, lw=1)
    ax.set_xlim(1950, 2101)
    ax.set_ylim(26.5, max(33.2, max(d["p90"] for d in r["dec"]) + 0.5))
    ax.set_ylabel("Niño 3.4, temperatura real (°C)")
    ax.grid(color="#e3e8ed", lw=0.6)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.09), fontsize=7.3, frameon=False, ncol=3)
    return fig


def bloque_real(id_):
    t = tipo_base(id_)
    r, rObs = real_decadas(id_, t), real_decadas(id_, "obs")
    d50, d70 = dec_de(r, 2050), dec_de(r, 2070)
    b50, b70, bHoy = base_en(2050, t), base_en(2070, t), base_en(2026, t)
    td = BASE["n34"]["tendencia_decada"]
    base_txt = {"nada": "emisiones altas: 0.8 × el calentamiento global del IPCC en SSP5-8.5",
                "cambia": "el mundo baja sus emisiones: 0.8 × el calentamiento global del IPCC en SSP1-2.6",
                "obs": f"la tendencia medida en esta zona, +{td:.3f} °C por década desde 2005"}[t]
    otra = t != "obs"
    filas = [["Década", "Mediana", "8 de cada 10 futuros (p10-p90)"] + (["Mediana con la tendencia medida de fondo"] if otra else [])]
    for d, do in zip(r["dec"], rObs["dec"]):
        filas.append([f"{d['a0']}-{d['a1'] - 1}", f"{d['p50']:.1f} °C", f"{d['p10']:.1f} a {d['p90']:.1f} °C"] + ([f"{do['p50']:.1f} °C"] if otra else []))
    return [
        P_("En temperatura real", "h1"),
        P_("La anomalía mide cuánto se aparta el mar de lo normal, pero lo normal se recalcula cada 30 años y absorbe el calentamiento de "
           "fondo. Aquí se lo devuelve: <b>temperatura real = normal del mes (1991-2020) + base de calentamiento + anomalía simulada</b>, con "
           f"un ajuste de {BASE['meta']['ajuste_modelo']:.2f} °C para que, con el clima de siempre, el modelo reproduzca los picos medidos "
           f"(mediana de 28.88 °C por década). Base de este escenario: {base_txt}."),
        kpis([(f"{d50['p50']:.1f} °C", f"pico más caliente hacia 2050<br/>mediana {d50['a0']}-{d50['a1'] - 1} · récord 2026: {REC_REAL:.2f}"),
              (f"{d70['p50']:.1f} °C", f"pico más caliente hacia 2070<br/>{d70['a0']}-{d70['a1'] - 1}" + (f" · con tendencia medida: {dec_de(rObs, 2070)['p50']:.1f}" if otra else "")),
              (pct(r["sup"][2050]), f"de los futuros supera el récord de 2026<br/>antes de 2050 · {pct(r['sup'][2070])} antes de 2070"),
              (f"+{b70 - bHoy:.1f} °C", f"mar de fondo en 2070 respecto de hoy<br/>(+{b50 - bHoy:.1f} en 2050)")]),
        Spacer(1, 6), figura(grafico_real(id_), ANCHO / cm),
        tabla(filas, [3.2, 2.8, 5.2, 6.2] if otra else [4.4, 4.4, 8.6]),
        Spacer(1, 4),
        caja([P_(f"<b>Advertencia.</b> La tendencia medida de fondo en el Pacífico central (Niño 3.4) es de solo <b>+{td:.2f} °C por década</b> "
                 "(1950-2025): desde 1980 esta zona casi no se calentó, a diferencia de lo que proyectan los modelos climáticos (una discrepancia "
                 "conocida). Las bases del IPCC suponen que el mar se calienta 0.8 veces lo que el planeta; ese 0.8 es un supuesto propio. "
                 + ("Si el Pacífico central sigue calentándose al ritmo medido, los picos se parecerían más a la columna «con la tendencia medida de fondo»." if otra
                    else "Este escenario usa esa tendencia medida; con las bases del IPCC los picos serían más altos (ver los otros informes)."), "nota")],
             fondo="#eef4f9", borde="#9ab8d0"),
    ]


# ---------------------------------------------------------------- bloques de texto
HOY = dt.date.today()
FECHA = f"{HOY.day} de {MESL[HOY.month - 1]} de {HOY.year}"
EXT = obs["extension"]
CLIMA = obs["clima"]
O34 = next(e for e in EV34 if e["en_curso"])
O12 = next((e for e in obs["eventos12"] if e["en_curso"]), None)
PREVIOS = sorted([e for e in EV34 if not e["en_curso"]], key=lambda e: -e["pico"])
COSTA_PREV = sorted([e for e in obs["eventos12"] if not e["en_curso"]], key=lambda e: -e["pico"])[0]


def pico_de(anio):
    return next(e for e in EV34 if math.floor(e["pico_t"]) == anio)["pico"]


def parecidos():
    ev = [e for e in EV34 if not e["en_curso"] and e["pico"] >= 2 and e["pico_t"] > 1980]

    def mi(t):
        return r0((t % 1) * 12) % 12

    meses = sorted(mi(e["fin"]) for e in ev)
    return f"{MESL[meses[0]]}–{MESL[meses[-1]]}", " · ".join(f"{anio_ev(e)}: {MESL[mi(e['fin'])]}" for e in ev)


def bloque_hoy(id_ref="tend", completo=False):
    r = en_curso(id_ref)
    rango, detalle = parecidos()
    meses = "; ".join(f"{m['mes']}: {m['tipo']}" for m in EXT["meses"])
    h = [P_("Situación hoy (2026-27)", "h1"),
         P_(f"El Pacífico central (región Niño 3.4) está <b>+{O34['pico']:.1f} °C</b> sobre lo normal, en el índice de esta página "
            f"(promedio de los dos últimos meses, octubre y noviembre de 2026). Es el valor más alto de 156 años <b>en este índice</b>, sobre "
            f"{anio_ev(PREVIOS[0])} (+{PREVIOS[0]['pico']:.1f}) y {anio_ev(PREVIOS[1])} (+{PREVIOS[1]['pico']:.1f}). En los datos mensuales de la NOAA, "
            f"octubre de 2026 (+{CLIMA['n34']['record_anom'][0]:.2f} °C) es el mes más caliente medido en el Pacífico central desde 1982. "
            f"<b>El índice trimestral oficial (ONI) todavía no supera a 2015-16</b>: va en +2.46 °C (ago-oct) frente a +2.6."),
         ]
    if O12:
        h.append(P_(f"Frente a Piura y Tumbes (región Niño 1+2) el mar está <b>+{O12['pico']:.1f} °C</b> sobre lo normal; en {anio_ev(COSTA_PREV)} "
                    f"llegó a +{COSTA_PREV['pico']:.1f}. En octubre de 2026 la anomalía mensual llegó a +{CLIMA['n12']['record_anom'][0]:.1f} °C."))
    h.append(Spacer(1, 4))
    h.append(kpis([(f"+{O34['pico']:.1f} °C", f"Pacífico central hoy<br/>2015-16: +{pico_de(2015):.1f} · 1997-98: +{pico_de(1997):.1f}"),
                   (f"+{O12['pico']:.1f} °C" if O12 else "—", f"Costa norte del Perú hoy<br/>{anio_ev(COSTA_PREV)}: +{COSTA_PREV['pico']:.1f}"),
                   (rango, f"Niños parecidos terminaron<br/>{detalle}"),
                   (fecha_l(r["fin"][1]).replace(" de ", " "), f"Terminaría hacia (modelo)<br/>entre {fecha_l(r['fin'][0])} y {fecha_l(r['fin'][2])}")]))
    h.append(Spacer(1, 5))
    h.append(P_(f"Datos: HadISST hasta {EXT['hadisst_hasta']}, completados con NOAA CPC ({meses}). El último mes es provisional y el índice "
                f"oficial de la NOAA puede diferir en décimas; el empalme de productos agrega una incertidumbre de ±0.2 °C en el valor de hoy. "
                f"La fecha de término sale del modelo estadístico (escenario «{ESC[id_ref]['nombre'].lower()}»), que rara vez produce un mar tan caliente "
                f"en esta época del año ({mod['condicion_inicial']['frac_modelo_sobre_T'] * 100:.0f} % de sus Niños fuertes): es una extrapolación, "
                "no un pronóstico oficial. Los Niños reales terminan en un rango más estrecho que el del modelo. El ENFEN prevé condiciones "
                "extraordinarias en la costa hasta febrero de 2027 (comunicado 21-2026, 30 de noviembre).", "nota"))
    return h


def bloque_limites():
    return [
        P_("Límites y fuentes", "h1"),
        P_("<b>Es un modelo estadístico, no un modelo climático.</b> Un oscilador de recarga con ruido (Jin 1997), calibrado a 1950-2025, "
           "reproduce el ritmo y la intensidad observados de El Niño; no simula la atmósfera ni el océano. Los escenarios son supuestos "
           "sobre la energía del ruido, no proyecciones: el IPCC (AR6) concluye que no hay consenso sobre cómo cambiará la amplitud de "
           "El Niño, la mayoría de modelos climáticos proyecta un Pacífico 10-15 % más variable este siglo y algunos estudios proyectan menos."),
        P_("<b>Incertidumbre de las cifras observadas.</b> Con solo 76 años de datos, «un Niño fuerte cada 9.6 años» tiene un intervalo de "
           "95 % de 5 a 22 años, y «uno muy fuerte cada 19», de 8 a 70 años. Un error de ±0.1 °C en el índice mueve esas tasas un 15-25 %."),
        P_("<b>Incertidumbre de las simulaciones.</b> Con 400 futuros por escenario, las probabilidades tienen un error de muestreo de "
           "unos ±2 a ±5 puntos y «muy fuerte cada N años», de ±1 año. Las cifras de este informe se recalcularon en Python con el "
           "mismo generador aleatorio y la misma semilla que la página, y coinciden con las del navegador; ese acuerdo no reduce "
           "el error de muestreo: con otra semilla cambiarían dentro de esos márgenes."),
        P_("<b>Convención del índice.</b> El índice se recalculó aquí con HadISST (completado con NOAA CPC) y una climatología móvil de "
           "31 años, con umbrales de pico trimestral de 0.5 / 1.0 / 1.5 / 2.0 °C. Con el ONI oficial de la NOAA (redondeado a 0.1 °C) "
           "1950-2026 tiene 11 Niños fuertes y 5 muy fuertes; con el índice de esta página, 8 y 4. El «récord» de 2026 depende del producto: "
           "+3.14 °C en este índice (oct-nov), +2.46 en el ONI (ago-oct). Desde febrero de 2026 la NOAA monitorea con un índice relativo "
           "(RONI), que da valores menores. 2015, 2023 y 2026 pueden reclasificarse cuando se cierre la climatología."),
        P_("<b>El modelo tiene un ciclo estacional débil.</b> Solo 31 % de sus picos caen entre noviembre y enero, frente a 82 % en lo "
           "observado. Por eso sus fechas de término del Niño en curso salen más dispersas que las reales y su cola de noviembre es "
           "delgada: probablemente <b>subestima</b> la frecuencia de extremos como el de 2026."),
        P_("<b>El cambio se aplica desde 2027.</b> En los escenarios constantes, el cambio de variabilidad se aplica de golpe; en los "
           "modelos climáticos llega de a pocos. «Si no se hace nada» prolonga una pendiente que no se distingue del azar y que "
           "cambia de 0.7 a 4.0 milésimas de °C por año según el año de arranque."),
        P_("<b>La costa peruana no se simula aparte.</b> Los Niños costeros como 1925 o 2017 pueden ocurrir sin un Niño en el Pacífico "
           "central, así que el riesgo para Piura es algo mayor que el que aquí se cuenta. <b>Intensidad no es daño:</b> 2017 fue débil "
           "en el índice y devastador en tierra."),
        Spacer(1, 4),
        P_("Fuentes: Rayner et al. (2003), HadISST, vía NOAA Physical Sciences Laboratory · NOAA CPC (OISST, ONI) · Jin (1997), "
           "<i>J. Atmos. Sci.</i> 54 · Cai et al. (2014), <i>Nature Climate Change</i> 4 · Cai et al. (2021), <i>Nat. Rev. Earth Environ.</i> 2 · "
           "Cai et al. (2022), <i>Nature Climate Change</i> 12 · Wengel et al. (2021) y Callahan et al. (2021), <i>Nature Climate Change</i> 11 · "
           "Peng et al. (2019), <i>Nature Communications</i> 10 · IPCC AR6 WG1 (2021) · CAF (2000) · INDECI · ENFEN (comunicado 21-2026). "
           "Detalle de pruebas: docs/validacion.md y docs/ciencia.md en github.com/unimauro/nino-2046.", "nota"),
    ]


MES3 = {"01": "ene", "02": "feb", "03": "mar", "04": "abr", "05": "may", "06": "jun", "07": "jul", "08": "ago", "09": "set", "10": "oct", "11": "nov", "12": "dic"}


def bloque_verano():
    M, F = VERANO["meta"], VERANO["futuro"]
    U = M["umbral"]
    u0, u1 = M["meses_sobre_umbral_jun_jun"]["2026-27"]
    inv, nov, rec = M["invierno_2026"], M["noviembre_2026"], M["record"]
    filas = [["Mes", "Normal", "Si se apaga rápido (como 2016 y 2024)", "Si sigue como 1983 y 1998"]]
    for f in F:
        filas.append([f["nombre"], f"{f['normal']:.1f} °C", f"{f['rapido']:.1f} °C", f"{f['extra']:.1f} °C"])
    return [
        P_("Verano 2027 en la costa", "h1"),
        P_(f"Temperatura <b>real</b> del mar frente a la costa norte (región Niño 1+2). En {inv['mes']}, el mes más frío de 2026, el mar estuvo a "
           f"{inv['n12']:.1f} °C (lo normal es {inv['normal_mes']:.1f}): casi no hubo invierno, fue más caliente que un enero normal "
           f"({inv['normal_enero']:.1f} °C). En noviembre de 2026 va en <b>{nov['n12']:.1f} °C</b>, +{nov['anom']:.1f} °C sobre lo normal "
           f"(promedio de {nov['semanas']} semanas, provisional)."),
        kpis([(f"{nov['n12']:.1f} °C", f"noviembre 2026<br/>+{nov['anom']:.1f} °C sobre lo normal"),
              (f"{F[3]['rapido']:.1f}–{F[3]['extra']:.1f} °C", f"marzo 2027<br/>récord medido: {rec['n12']:.2f} °C (mar-{rec['mes'][0]})"),
              (f"{u0}–{u1}", f"meses con el mar a {U:.0f} °C o más (jun-jun)<br/>2017: {M['meses_sobre_umbral_jun_jun']['2016-17']} · 1997-98: {M['meses_sobre_umbral_jun_jun']['1997-98']}")]),
        Spacer(1, 6),
        tabla(filas, [3.6, 2.6, 5.6, 5.6]),
        P_(f"Estimación propia por análogos, no pronóstico oficial (el oficial es el del ENFEN). La anomalía de la costa sigue, en proporción a "
           f"la de noviembre, lo que pasó en otros Niños: «se apaga rápido» como 2015-16 y 2023-24; «sigue como los extraordinarios» como "
           f"1982-83 y 1997-98. Temperatura real = normal del mes (1991-2020) + anomalía. El umbral de {U:.0f} °C es referencial: con el mar "
           f"a esa temperatura frente a la costa suelen llegar las lluvias fuertes. Fuente: NOAA CPC (OISST v2.1).", "nota"),
    ]


def _rangos(idx):
    """[0,1,2,4] -> 'dic–feb, abr' con los meses de la temporada."""
    ms = [MES3[m[5:]] for m in RIESGO["meta"]["meses"]]
    out, i = [], 0
    while i < len(idx):
        j = i
        while j + 1 < len(idx) and idx[j + 1] == idx[j] + 1:
            j += 1
        out.append(ms[idx[i]] if i == j else f"{ms[idx[i]]}–{ms[idx[j]]}")
        i = j + 1
    return ", ".join(out)


def bloque_riesgo():
    M = RIESGO["meta"]
    niv, PEL = M["niveles"], M["peligros"]
    filas = [["Región", "Peligros y meses (dic 2026 – nov 2027)"]]
    deps = sorted([d for d in RIESGO["departamentos"] if max(d["maximo"]) > 0], key=lambda d: (-max(d["maximo"]), d["nombre"]))
    for d in deps:
        partes = []
        for pid, p in PEL.items():
            v = d["niveles"][pid]
            if max(v) == 0:
                continue
            tramos = [f"{niv[n]} {_rangos([i for i, x in enumerate(v) if x == n])}" for n in (3, 2, 1) if n in v]
            partes.append(f"<b>{p['nombre']}</b>: " + "; ".join(tramos))
        filas.append([f"<b>{d['nombre']}</b>", "<br/>".join(partes)])
    cols = RDIST["meta"]["columnas"]
    ix = {c: i for i, c in enumerate(cols)}
    muy = sorted([f for f in RDIST["d"] if f[ix["lluvias_fen"]] == 3], key=lambda f: -(f[ix["poblacion_2020"]] or 0))
    total = sum(f[ix["poblacion_2020"]] or 0 for f in muy)
    fd = [["Distrito", "Provincia", "Región", "Población 2020", "Pobreza"]]
    for f in muy[:15]:
        pob = f[ix["pobreza_pct"]]
        fd.append([f[ix["distrito"]], f[ix["provincia"]], f[ix["departamento"]].title(), fmt(f[ix["poblacion_2020"]] or 0),
                   f"{pob:.1f} %" if pob is not None else "s/d"])
    fuente = next(x for x in RDIST["meta"]["fuentes"] if x["id"] == "cenepred_fen_lluvias_2026")
    return [
        P_("Mapa de riesgo 2026-27", "h1"),
        P_(f"Por región: qué peligros asociados a El Niño se esperan y en qué meses. Niveles: {', '.join(niv)}. Es una "
           f"{M['estado']}. Solo se listan las {len(deps)} regiones con alguna señal; en las demás no hay una señal clara, lo que no "
           "significa que no haya riesgo."),
        tabla(filas, [3.2, 14.2]),
        P_("Reglas: lluvias e inundaciones (proyección propia): muy alto si el mar frente a ese tramo de costa pasa los 27 °C aun si El Niño "
           "se apaga rápido; alto si los pasa solo en el caso 1983/1998; vigilar si pasa los 26 °C. Sequía, ríos bajos y dengue son "
           "referenciales (SENAMHI, analogía con 2023-24).", "nota"),
        Spacer(1, 6),
        KeepTogether([
            P_("Los 15 distritos más poblados con riesgo muy alto de lluvias", "h2"),
            P_(f"<b>{len(muy)}</b> distritos tienen riesgo <b>muy alto</b> en el escenario de lluvias de El Niño de CENEPRED; ahí viven "
               f"<b>{fmt(total)}</b> personas (proyección INEI 2020). Los de más población:"),
            tabla(fd, [4.4, 3.4, 3.4, 3.2, 3.0]),
        ]),
        Spacer(1, 4),
        caja([P_("<b>Un escenario de riesgo de CENEPRED no es un pronóstico de daño.</b> Combina la probabilidad del peligro con la "
                 "vulnerabilidad de la población; no dice que vaya a ocurrir un desastre en ese distrito. Fuente: " + fuente["nombre"] +
                 f" ({fuente['fecha']}). Pobreza: punto medio del intervalo del Mapa de pobreza 2018 (amplio en distritos pequeños).", "nota")]),
    ]


def portada(titulo, subtitulo, nota, extra=None):
    h = [Spacer(1, 1.2 * cm), P_("EL NIÑO 1870-2100 · INFORME", "nota"), P_(titulo, "titulo"), P_(subtitulo, "subt"),
         P_(f"Generado el {FECHA} · datos observados hasta {EXT['meses'][-1]['mes']} (último mes provisional)", "nota"), Spacer(1, 10),
         caja([P_("<b>Escenario, no pronóstico.</b> " + nota, "aviso")]), Spacer(1, 12)]
    if extra:
        h += extra
    return h


# ---------------------------------------------------------------- informes
def informe_escenario(id_):
    e = ESC[id_]
    s, b = resumen(id_), resumen("hist")
    B, Bh = banda_anual(id_), banda_anual("hist")
    imp, imph = impacto(id_), impacto("hist")
    rec, rech = imp["rec"], imph["rec"]
    dif = id_ != "hist"

    h = portada(e["nombre"], "Qué pasaría con El Niño de aquí a 2100 si el Pacífico se comportara así", e["nota"], [
        figura(grafico_k(id_), 14.5), Spacer(1, 8),
        P_("Cifras clave del escenario (400 futuros, 2027-2100)", "h2"),
        kpis([(f"{f1(s['cadaF'])} años", "un Niño fuerte (pico ≥ 1.5 °C) cada"),
              (f"{f1(s['cadaMF'])} años", "uno muy fuerte (≥ 2.0 °C) cada"),
              (pct(B["p1"]), f"otro supera a 2026 (+{REC:.1f} °C) antes de 2051"),
              (pct(rec["enRec"]), "del tiempo 2027-2100 en reconstrucción (5 años por Niño fuerte)")]),
        Spacer(1, 8),
        P_("Cómo se calculó: 400 futuros del oscilador de recarga calibrado a 1950-2025, que parten del estado de noviembre de 2026; "
           "un Niño es una media de 3 meses ≥ 0.5 °C durante 5 meses o más, y su categoría depende del pico. El Niño ya en curso no se "
           "cuenta como nuevo. Las cifras salen del mismo modelo y la misma semilla que la página y coinciden con ella; con otra "
           "semilla las probabilidades cambiarían en ±2 a ±5 puntos.", "nota"),
        Spacer(1, 6), figura(grafico_decadas(id_), 14.5),
        PageBreak(),
    ])
    h += bloque_hoy("tend")
    h += [Spacer(1, 6), P_("El Niño de 1870 a 2100", "h2"), figura(grafico_serie(id_), ANCHO / cm),
          P_(f"Rojo/azul intenso: índice observado (HadISST + NOAA CPC); triángulos: Niños fuertes (rojo) y muy fuertes (granate) observados. "
             f"A la derecha de «hoy», en este escenario: la banda es el Niño más fuerte de cada década en 8 de cada 10 futuros "
             f"(+{B['filas'][0][2]:.1f} °C de mediana hacia 2031, +{B['filas'][-1][2]:.1f} °C hacia 2096), sin contar el Niño en curso; "
             f"la sombra tenue es uno de los 400 futuros, elegido al azar.", "nota"), PageBreak()]

    filas = [["", "Este escenario", "Promedio 1950-2025"] if dif else ["", "Este escenario", ""],
             ["Niños fuertes o mayores 2027-2100 (media; 8 de cada 10 futuros)", f"{f1(imp['fu'])} ({imp['fu10']} a {imp['fu90']})", f"{f1(imph['fu'])}"],
             ["Niños muy fuertes 2027-2100 (media; 8 de cada 10 futuros)", f"{f1(imp['mf'])} ({imp['mf10']} a {imp['mf90']})", f"{f1(imph['mf'])}"],
             ["Un Niño fuerte o mayor cada", f"{f1(s['cadaF'])} años", f"{f1(b['cadaF'])} años"],
             ["Uno muy fuerte cada", f"{f1(s['cadaMF'])} años", f"{f1(b['cadaMF'])} años"],
             ["Niños fuertes de aquí a 2046 (mediana; 8 de cada 10)", f"{s['med46']} ({s['p10']} a {s['p90']})", f"{b['med46']} ({b['p10']} a {b['p90']})"],
             ["Otro muy fuerte antes de 2047", pct(s["pMF46"]), pct(b["pMF46"])],
             [f"Otro supera a 2026 (+{REC:.1f} °C) hasta 2050", pct(B["p1"]), pct(Bh["p1"])],
             [f"Otro supera a 2026 (+{REC:.1f} °C) entre 2051 y 2100", pct(B["p2"]), pct(Bh["p2"])],
             ["Golpe sobre golpe (fuerte a < 5 años del anterior) antes de 2050", pct(rec["p50"]), pct(rech["p50"])],
             ["Golpe sobre golpe antes de 2100", pct(rec["p100"]), pct(rech["p100"])],
             ["Tiempo en reconstrucción 2027-2100 (5 años por Niño fuerte)", pct(rec["enRec"]), pct(rech["enRec"])]]
    if not dif:
        filas = [f[:2] for f in filas]
    h += [P_("Cifras del escenario, 2027-2100", "h1"),
          tabla(filas, [9.4, 4.0, 4.0] if dif else [11.4, 6.0]),
          P_("«Golpe sobre golpe» cuenta también el Niño de 2026 como primer golpe cuando el modelo lo prolonga. «Tiempo en reconstrucción» "
             "suma los años cubiertos por ventanas de 5 años después de cada Niño fuerte, sin contar dos veces los solapes.", "nota"),
          Spacer(1, 4)]
    pp = picos_periodo(id_)
    h += [KeepTogether([P_("El Niño más fuerte de cada periodo", "h2"),
                        tabla([["Periodo", "Pico más alto (mediana de 400 futuros)", f"Supera a 2026 (+{REC:.1f} °C)"]] +
                              [[a, f"+{v:.1f} °C", pct(p)] for a, v, p in pp], [4.0, 7.4, 6.0])])]

    alto = imp["alto"]
    h += [Spacer(1, 6), P_("Impacto en el Perú y Ecuador", "h1"),
          P_(f"Si 2 de cada 3 Niños muy fuertes golpean la costa con impacto alto, como 1982-83 y 1997-98 (2015-16 no), este escenario "
             f"da <b>{f1(alto)}</b> Niños de impacto alto en el Perú entre 2027 y 2100 (con el promedio 1950-2025: {f1(imph['alto'])}). "
             f"La pérdida acumulada sería de <b>{fmt(alto * IMP['peruPib'][0])} a {fmt(alto * IMP['peruPib'][1])} % de un PBI anual</b>, "
             f"sumando golpes de {IMP['peruPib'][0]}-{IMP['peruPib'][1]} % del PBI de su año, repartidos en 74 años "
             f"(con el promedio: {fmt(imph['alto'] * IMP['peruPib'][0])}-{fmt(imph['alto'] * IMP['peruPib'][1])} %)."),
          tabla([["", "Por golpe", "Total 2027-2100"],
                 ["Perú: daños (US$ millones)", f"{fmt(IMP['peruUsd'][0])}–{fmt(IMP['peruUsd'][1])}", f"{fmt(alto * IMP['peruUsd'][0])}–{fmt(alto * IMP['peruUsd'][1])}"],
                 ["Perú: damnificados", fmt(IMP["peruDamn"]), fmt(alto * IMP["peruDamn"])],
                 ["Ecuador: daños (US$ millones)", fmt(IMP["ecuUsd"]), fmt(alto * IMP["ecuUsd"])]], [7.4, 4.6, 5.4]),
          P_("Dólares de 1998, sin ajustar por crecimiento de la población ni de la infraestructura. <b>Advertencia:</b> la cuenta suma "
             "golpes como si cada uno fuera independiente; con golpes cada 3-4 años la reconstrucción no termina antes del siguiente y el "
             "daño real sería mayor (casas y puentes reconstruidos a medias vuelven a caer). Damnificados de 1997-98: INDECI; daños: CAF "
             "(2000); Perú 1982-83: US$ 3,283 millones y ~7 % del PBI; 1997-98: US$ 3,500 millones y más de 4.5 %.", "nota"),
          PageBreak()]
    h += bloque_real(id_) + [PageBreak()]
    h += bloque_limites()
    documento(SALIDA / f"escenario-{id_}.pdf", f"El Niño 1870-2100 · {e['nombre']}", h)


CORTO = {"hist": "Promedio 1950-2025", "tend": "Si no se hace nada", "cambia": "Si el mundo cambia", "tend2": "Tendencia ×2",
         "cat": "Catastrófico", "cat2": "Catastrófico hasta 2060"}


def informe_hoy():
    filas = [["Escenario", "Fuerte cada", "Muy fuerte cada", "Muy fuertes 2027-2100", "Supera a 2026 antes de 2051", "Tiempo en reconstrucción", "Pico real hacia 2050"]]
    for id_ in IDS:
        s, B, imp = resumen(id_), banda_anual(id_), impacto(id_)
        filas.append([CORTO[id_], f"{f1(s['cadaF'])} años", f"{f1(s['cadaMF'])} años", f"{f1(imp['mf'])} ({imp['mf10']}-{imp['mf90']})",
                      pct(B["p1"]), pct(imp["rec"]["enRec"]), f"{dec_de(real_decadas(id_, tipo_base(id_)), 2050)['p50']:.1f} °C"])
    r = en_curso("tend")
    h = portada("El Niño de 2026-27", "Qué está pasando hoy en el Pacífico y en la costa norte del Perú",
                "Las cifras de hoy son mediciones (provisionales en el último mes). Lo que viene después de «hoy» sale de un modelo "
                "estadístico: describe qué pasaría bajo supuestos sobre el clima, no qué va a pasar.",
                [figura(grafico_reciente(), ANCHO / cm),
                 P_("Fuente: HadISST + NOAA CPC, recalculado con climatología móvil de 31 años. Etiquetas: Niños muy fuertes del Pacífico central.", "nota"),
                 Spacer(1, 6), figura(grafico_serie("tend", desde=1950), ANCHO / cm),
                 P_("1950-2100 con el escenario «si no se hace nada: la tendencia sigue»: observado (relleno intenso), Niño más fuerte de cada década en 8 de cada 10 "
                    "futuros (banda) y un futuro al azar (sombra tenue).", "nota"),
                 PageBreak()])
    h += bloque_hoy("tend", completo=True)
    h += [Spacer(1, 4), P_("¿Cuándo terminaría?", "h2"),
          P_(f"En los {r['n']} futuros del escenario por defecto («si no se hace nada») que prolongan el Niño en curso, "
             f"la mediana lo da por terminado hacia <b>{fecha_l(r['fin'][1])}</b> (8 de cada 10 futuros: entre {fecha_l(r['fin'][0])} y "
             f"{fecha_l(r['fin'][2])}). Como el modelo tiene un ciclo estacional débil, ese rango es más amplio que el real: los tres Niños "
             f"muy fuertes desde 1980 terminaron entre {parecidos()[0]}."),
          ]
    h += [PageBreak()] + bloque_verano()
    h += [Spacer(1, 4), KeepTogether([P_("¿Y después? Los escenarios", "h1"),
          tabla(filas, [3.9, 2.0, 2.0, 2.5, 1.8, 3.2, 2.0]),
          P_("Fuerte: pico trimestral ≥ 1.5 °C en el Pacífico central; muy fuerte: ≥ 2.0 °C. Muy fuertes 2027-2100: media y rango de 8 de "
             f"cada 10 futuros. «Supera a 2026» no cuenta el Niño en curso. «Tiempo en reconstrucción»: 5 años por Niño fuerte. «Pico real hacia 2050»: "
             f"temperatura real del Pacífico central, mediana del mes más caliente de 2047-2056 (récord 2026: {REC_REAL:.2f} °C). Hay un "
             "informe por escenario con el detalle y el impacto económico en unimauro.github.io/nino-2046/pdf/.", "nota")]),
          PageBreak()]
    h += bloque_riesgo() + [PageBreak()]
    h += bloque_limites()
    documento(SALIDA / "hoy.pdf", "El Niño 2026-27 · situación hoy", h)


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    for id_ in IDS:
        informe_escenario(id_)
    informe_hoy()
    print(f"MESES={MESES} T0F={T0F:.4f} pendiente={PEND * 1000:.2f} m°C/año")
    print(f"{'esc':6} {'cadaF':>6} {'cadaMF':>6} {'fu':>5} {'mf':>5} {'med46':>9} {'pMF46':>6} {'p1':>5} {'p2':>5} {'g50':>5} {'g100':>5} {'enRec':>6} {'alto':>5}")
    for id_ in IDS:
        s, B, imp = resumen(id_), banda_anual(id_), impacto(id_)
        rc = imp["rec"]
        print(f"{id_:6} {s['cadaF']:6.1f} {s['cadaMF']:6.1f} {imp['fu']:5.1f} {imp['mf']:5.1f} {s['med46']:>3}({s['p10']}-{s['p90']}) "
              f"{s['pMF46']:6.2f} {B['p1']:5.2f} {B['p2']:5.2f} {rc['p50']:5.2f} {rc['p100']:5.2f} {rc['enRec']:6.2f} {imp['alto']:5.2f}")
    r = en_curso("tend")
    print("en curso (tend): n=", r["n"], "fin", [fecha_l(t) for t in r["fin"]])
    for p in sorted(SALIDA.glob("*.pdf")):
        print(p.name, f"{p.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
