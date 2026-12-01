"""Validación adversarial del simulador (oscilador de recarga estocástico).

Intenta romper el modelo calibrado en etl/calibrar.py y medir con números qué tan
confiables son las cifras de la página. No modifica ningún dato del sitio.

Uso:
    ~/.venvs/nino-2046/bin/python etl/validacion.py                 # todo (~10 min, 8 núcleos)
    ~/.venvs/nino-2046/bin/python etl/validacion.py --pruebas 1,2,6 # solo algunas
    ~/.venvs/nino-2046/bin/python etl/validacion.py --json salida.json

Pruebas: 1 incertidumbre muestral · 2 fuera de muestra · 3 sensibilidad e
identificabilidad · 4 mecanismo del escenario · 5 condición inicial · 6 código y ONI.
Los resultados comentados están en docs/validacion.md.
"""
import argparse
import json
import subprocess
import sys
import tempfile
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy import signal, stats
from scipy.optimize import minimize

sys.path.insert(0, str(Path(__file__).resolve().parent))
import observado as O  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
DATOS = RAIZ / "site" / "data"
NOM = "acwrdsb"
UMB = np.array([0.5, 1.0, 1.5, 2.0])
P0_CAL = np.array([-0.03, 0.06, 0.13, 0.03, 0.02, 0.18, 0.5])  # arranque de calibrar.py
RES = {}  # todo lo que se imprime también queda aquí (--json)


# ------------------------------------------------------------------ utilidades
def sim(p, meses, n, seed, sub=4, mes0=0, T0=0.0, h0=0.0, quemar=0, estado=False, fase=11, kmes=None):
    """Mismo esquema que calibrar.simular (Euler-Maruyama, `sub` subpasos por mes).

    Con quemar=0, T0=h0=0 y la misma semilla reproduce calibrar.simular bit a bit.
    kmes: multiplicador del ruido por mes simulado (escenario "si la tendencia sigue" de app.js).
    """
    a, c, w, r, d, s, b = p
    g = np.random.default_rng(seed)
    dt = 1.0 / sub
    rdt = np.sqrt(dt)
    T = np.zeros(n) + T0
    h = np.zeros(n) + h0
    out = np.empty((n, meses))
    for m in range(-quemar, meses):
        gr = a + c * np.cos(2 * np.pi * ((mes0 + m) % 12 - fase) / 12)
        sm = s * kmes[m] if (kmes is not None and m >= 0) else s
        for _ in range(sub):
            z = g.standard_normal(n) * rdt
            dT = (gr * T + w * h - d * T ** 3) * dt + sm * (1 + b * np.maximum(T, 0)) * z
            dh = (-w * T - r * h) * dt
            T, h = T + dT, h + dh
        if m >= 0:
            out[:, m] = T
    return (out, T, h) if estado else out


def media3(x):
    """Media trimestral como en calibrar.py / modelo.js (los extremos quedan crudos)."""
    y = x.copy()
    y[..., 1:-1] = (x[..., :-2] + x[..., 1:-1] + x[..., 2:]) / 3
    return y


def eventos2d(x, umbral=0.5, min_meses=5, signo=1):
    """Catálogo vectorizado: rachas con signo·x >= umbral durante >= min_meses.

    x: (n, M); los NaN cortan la racha. Devuelve dict de arrays ordenados por fila y tiempo:
    fila, ini, meses, pico (con signo), k (índice del pico).
    """
    y = np.where(np.isnan(x), -np.inf, x * signo)
    n, M = y.shape
    s = np.zeros((n, M + 2), dtype=np.int8)
    s[:, 1:-1] = y >= umbral
    d = np.diff(s, axis=1)
    fi, ci = np.nonzero(d == 1)
    _, cj = np.nonzero(d == -1)
    L = cj - ci
    ok = L >= min_meses
    fi, ci, cj, L = fi[ok], ci[ok], cj[ok], L[ok]
    if len(fi) == 0:
        v = np.array([], dtype=int)
        return {"fila": v, "ini": v, "meses": v, "pico": np.array([]), "k": v}
    flat = np.append(y.ravel(), -np.inf)
    a = fi * M + ci
    idx = np.empty(2 * len(a), dtype=np.int64)
    idx[0::2], idx[1::2] = a, fi * M + cj
    pico = np.maximum.reduceat(flat, idx)[0::2]
    rep = np.repeat(np.arange(len(a)), L)
    pos = np.repeat(a, L) + np.arange(L.sum()) - np.repeat(np.cumsum(L) - L, L)
    es = flat[pos] == pico[rep]
    k = pos[es][np.unique(rep[es], return_index=True)[1]] - fi * M
    return {"fila": fi, "ini": ci, "meses": L, "pico": signo * pico, "k": k}


def cuentas(ev, n, umbrales=UMB, signo=1):
    """Número de eventos por fila con pico >= cada umbral -> (n, len(umbrales))."""
    return np.stack([np.bincount(ev["fila"][signo * ev["pico"] >= u], minlength=n) for u in umbrales], axis=1)


def est_filas(x):
    """sd, asimetría y autocorrelación a 12 meses por fila (misma definición que calibrar)."""
    z = x - x.mean(axis=1, keepdims=True)
    sd = z.std(axis=1)
    sk = (z ** 3).mean(axis=1) / sd ** 3
    ac = (z[:, 12:] * z[:, :-12]).mean(axis=1) / sd ** 2
    return sd, sk, ac


def est_conjunto(x):
    z = x - x.mean(axis=1, keepdims=True)
    sd = z.std()
    return sd, (z ** 3).mean() / sd ** 3, (z[:, 12:] * z[:, :-12]).mean() / sd ** 2


def rango(obs, muestras):
    """Posición de lo observado dentro de la distribución del modelo (0-1, rango medio)."""
    m = np.asarray(muestras)
    return float(((m < obs).sum() + 0.5 * (m == obs).sum()) / len(m))


def pct(x, q=(2.5, 50, 97.5)):
    return [float(v) for v in np.percentile(x, q)]


def garwood(k, nivel=0.95):
    """IC exacto de Poisson para una cuenta k."""
    al = 1 - nivel
    lo = stats.chi2.ppf(al / 2, 2 * k) / 2 if k > 0 else 0.0
    return lo, stats.chi2.ppf(1 - al / 2, 2 * k + 2) / 2


def titulo(t):
    print("\n" + "=" * 100 + "\n" + t + "\n" + "=" * 100)


def tabla(cab, filas, fmt=None):
    filas = [[(f"{v:.3g}" if isinstance(v, float) else str(v)) for v in f] for f in filas]
    anchos = [max(len(str(c)), *(len(f[i]) for f in filas)) for i, c in enumerate(cab)]
    print("  " + " | ".join(str(c).ljust(a) for c, a in zip(cab, anchos)))
    print("  " + "-|-".join("-" * a for a in anchos))
    for f in filas:
        print("  " + " | ".join(v.ljust(a) for v, a in zip(f, anchos)))


# ------------------------------------------------------------------ datos
def cargar():
    mod = json.loads((DATOS / "modelo.json").read_text())
    p = np.array([mod["parametros"][k] for k in NOM])
    a0, n34 = O.leer_psl("nino34.long.anom.data")
    _, n12 = O.leer_psl("nino12.long.anom.data")
    n34, _, ext = O.extender(a0, n34, n12)  # igual que observado.py: HadISST + NOAA CPC hasta el último mes
    print(f"serie Niño 3.4: HadISST hasta {ext['hadisst_hasta']} + {[m['mes'] for m in ext['meses']]} de NOAA CPC")
    if "estados_iniciales" not in mod:  # el JSON puede estar a medio regenerar: se usa un banco equivalente
        print("AVISO: modelo.json no trae estados_iniciales; se generan 300 con la misma regla (octubre, T 2.0-2.8).")
        T, h = banco_estados(p, banda=(2.0, 2.8), n=400000)
        mod["estados_iniciales"] = np.stack([T[:300], h[:300]], 1).round(3).tolist()
    return mod, p, a0, n34


def indice(n34, ventana=31):
    """Índice trimestral; ventana=None deja la anomalía original (base fija 1981-2010)."""
    return O.media3(n34.copy() if ventana is None else O.anomalia_movil(n34, ventana))


def ev_obs(idx, a0, y0, y1, signo=1, umbral=0.5, min_meses=5):
    """Eventos cerrados observados con pico en [y0, y1) (se descarta el que sigue abierto al final de la serie)."""
    e = eventos2d(idx[None, :], umbral, min_meses, signo)
    t = a0 + e["k"] / 12
    ok = (t >= y0) & (t < y1) & (e["ini"] + e["meses"] < idx.size)
    return {"t": t[ok], "pico": e["pico"][ok], "meses": e["meses"][ok], "mes": e["k"][ok] % 12}


def tramo(idx, a0, y0, y1):
    x = idx[(y0 - a0) * 12: (y1 - a0) * 12]
    return x[~np.isnan(x)][None, :]


def objetivos(idx, a0, y0, y1):
    """Los 7 blancos de calibrar.py calculados para otro periodo o índice."""
    sd, sk, ac = est_conjunto(tramo(idx, a0, y0, y1))
    e = ev_obs(idx, a0, y0, y1)
    t = np.array([(e["pico"] >= u).sum() for u in UMB]) / (y1 - y0) * 100
    return np.array([sd, sk, ac, *t])


def objetivos_calibrar():
    """Exactamente como calibrar.py: serie redondeada del JSON y picos redondeados a 2 decimales."""
    obs = json.loads((DATOS / "observado.json").read_text())
    a0 = obs["inicio"]
    x = np.array([np.nan if v is None else v for v in obs["n34"]])
    sd, sk, ac = est_conjunto(tramo(x, a0, 1950, 2026))
    t = np.array([sum(1 for e in obs["eventos34"] if 1950 <= e["pico_t"] < 2026 and e["pico"] >= u)
                  for u in UMB]) / 76 * 100
    return np.array([sd, sk, ac, *t])


_REF = {}


def ref(p, clave="corto"):
    """Conjuntos de referencia: 'corto' = 4000 x 200 años; 'largo' = 500 x 2000 años."""
    if clave not in _REF:
        n, anios, seed = (4000, 200, 101) if clave == "corto" else (500, 2000, 202)
        _REF[clave] = media3(sim(p, anios * 12, n, seed, quemar=240))
    return _REF[clave]


def esperas(ev, umbral=1.5):
    """Esperas (años) entre picos consecutivos >= umbral dentro de la misma fila."""
    ok = ev["pico"] >= umbral
    f, t = ev["fila"][ok], ev["k"][ok] / 12
    d = np.diff(t)
    return d[np.diff(f) == 0]


def p_doble(ev, n, anios, ventana=20, umbral=1.5, R=5):
    """P(al menos dos picos >= umbral separados < R años dentro de una ventana de `ventana` años)."""
    ok = ev["pico"] >= umbral
    f, t = ev["fila"][ok], ev["k"][ok] / 12
    v = np.floor(t / ventana).astype(int)
    par = (np.diff(f) == 0) & (np.diff(v) == 0) & (np.diff(t) < R)
    nv = anios // ventana
    return len(np.unique(f[1:][par] * nv + v[1:][par])) / (n * nv)


def metricas(p, seed=303, n=2000, anios=200):
    """Resumen estacionario de un conjunto de parámetros."""
    x = media3(sim(p, anios * 12, n, seed, quemar=240))
    if not np.isfinite(x).all():
        return None
    ev = eventos2d(x)
    evn = eventos2d(x, signo=-1)
    tot = n * anios
    c = cuentas(ev, n).sum(0)
    cn = cuentas(evn, n, signo=-1).sum(0)
    sd, sk, ac = est_conjunto(x)
    w = esperas(ev)
    return {"sd": sd, "asim": sk, "ac12": ac, "por_siglo": (c / tot * 100).tolist(),
            "nina_por_siglo": (cn / tot * 100).tolist(),
            "cada_F": tot / c[2], "cada_MF": tot / c[3], "espera_mediana": float(np.median(w)),
            "frac_esperas_lt5": float((w < 5).mean()), "p_doble_20a": p_doble(ev, n, anios)}


# ------------------------------------------------------------------ PRUEBA 1
def prueba1(mod, p, a0, n34):
    titulo("PRUEBA 1 · Incertidumbre muestral de las tasas observadas (1950-2025, 76 años)")
    idx = indice(n34)
    e = ev_obs(idx, a0, 1950, 2026)
    r = {}
    filas = []
    for nombre, u in (("fuerte+ (>=1.5)", 1.5), ("muy fuerte (>=2.0)", 2.0)):
        k = int((e["pico"] >= u).sum())
        T_pag = a0 + len(n34) / 12 - 1950  # mismo denominador que tarjetasObservadas() de app.js
        for etiqueta, kk, T in (("cerrados 1950-2025", k, 76.0), ("con 2026 en curso (página)", k + 1, T_pag)):
            lo95, hi95 = garwood(kk)
            lo90, hi90 = garwood(kk, 0.90)
            filas.append([nombre, etiqueta, kk, T / kk, f"{T / hi90:.1f} – {T / lo90:.1f}", f"{T / hi95:.1f} – {T / lo95:.1f}"])
            r[f"{u}|{etiqueta}"] = {"n": kk, "cada": T / kk, "ic90": [T / hi90, T / lo90], "ic95": [T / hi95, T / lo95]}
    print("Poisson exacto (Garwood) sobre la cuenta observada:")
    tabla(["categoría", "cuenta", "n", "cada (años)", "IC 90 %", "IC 95 %"], filas)

    x = ref(p)[:, :912]  # 4000 ventanas independientes de 76 años
    c = cuentas(eventos2d(x), x.shape[0])
    print("\nDispersión entre 4000 ventanas de 76 años del propio modelo (verdad del modelo conocida):")
    filas = []
    for j, nombre in ((2, "fuerte+"), (3, "muy fuerte")):
        k = c[:, j]
        lo, med, hi = pct(k)
        lo5, hi5 = pct(k, (5, 95))
        fano = k.var() / k.mean()
        filas.append([nombre, 76 / k.mean(), k.mean(), fano, f"{lo:.0f}–{hi:.0f}",
                      f"{76 / max(hi, 0.5):.1f} – {76 / max(lo, 0.5):.1f}", f"{76 / max(hi5, .5):.1f} – {76 / max(lo5, .5):.1f}",
                      float((k == 0).mean())])
        r[f"modelo|{nombre}"] = {"cada_verdadero": 76 / k.mean(), "media": k.mean(), "fano": fano, "cuenta95": [lo, hi],
                                 "cada95": [76 / max(hi, .5), 76 / max(lo, .5)], "cada90": [76 / max(hi5, .5), 76 / max(lo5, .5)],
                                 "p_cero": float((k == 0).mean())}
    tabla(["categoría", "cada (verdad modelo)", "media/76a", "Fano var/media", "cuenta 95 %", "'cada N' 95 %", "'cada N' 90 %", "P(0 eventos)"], filas)
    print("  Fano < 1: el oscilador espacia los eventos más regularmente que un Poisson; el IC de Poisson es algo conservador.")

    # IC para la tasa verdadera usando la dispersión del modelo (Poisson con varianza reescalada por Fano)
    print("\nIC para la tasa verdadera = Garwood reescalado por el Fano del modelo (aprox. cuasi-Poisson):")
    filas = []
    for j, nombre, u in ((2, "fuerte+", 1.5), (3, "muy fuerte", 2.0)):
        fano = r[f"modelo|{nombre}"]["fano"]
        for etiqueta, extra, T in (("cerrados", 0, 76.0), ("con 2026", 1, a0 + len(n34) / 12 - 1950)):
            k = int((e["pico"] >= u).sum()) + extra
            lo, hi = garwood(k / fano)
            lo, hi = lo * fano, hi * fano
            filas.append([nombre, etiqueta, k, T / k, f"{T / hi:.1f} – {T / lo:.1f}"])
            r[f"cuasi|{nombre}|{etiqueta}"] = [T / hi, T / lo]
    tabla(["categoría", "cuenta", "n", "cada", "IC 95 % cuasi-Poisson"], filas)

    # bootstrap de las esperas observadas 1870-2025
    eL = ev_obs(idx, a0, 1870, 2026)
    tF = eL["t"][eL["pico"] >= 1.5]
    w = np.diff(tF)
    g = np.random.default_rng(5)
    bm = g.choice(w, (20000, len(w))).mean(1)
    print(f"\nEsperas observadas entre fuertes+ 1870-2025 (n={len(w)}): media {w.mean():.1f}, mediana {np.median(w):.1f}, "
          f"mín {w.min():.1f}, máx {w.max():.1f}; bootstrap IC95 de la media: {pct(bm)[0]:.1f} – {pct(bm)[2]:.1f} años")
    r["esperas_obs_1870"] = {"n": len(w), "media": w.mean(), "mediana": float(np.median(w)), "ic95_media": [pct(bm)[0], pct(bm)[2]],
                             "valores": np.round(w, 1).tolist()}

    # fragilidad del umbral
    print("\nFragilidad del conteo observado 1950-2025 frente al umbral (picos a < 0.1 °C de la frontera):")
    filas = []
    for u in (1.40, 1.45, 1.50, 1.55, 1.60, 1.85, 1.90, 1.95, 2.00, 2.05, 2.10):
        k = int((e["pico"] >= u).sum())
        filas.append([f"{u:.2f}", k, 76 / k if k else float("nan")])
    tabla(["umbral °C", "eventos", "cada (años)"], filas)
    cerca = [(round(float(t), 1), round(float(v), 2)) for t, v in zip(e["t"], e["pico"]) if min(abs(v - 1.5), abs(v - 2.0)) < 0.13]
    print("  picos a menos de 0.13 °C de 1.5 o 2.0:", cerca)
    r["umbral"] = {f"{u:.2f}": int((e["pico"] >= u).sum()) for u in (1.40, 1.45, 1.50, 1.55, 1.60, 1.85, 1.90, 1.95, 2.00, 2.05, 2.10)}
    r["picos_frontera"] = cerca
    RES["p1"] = r


# ------------------------------------------------------------------ PRUEBA 2
def prueba2(mod, p, a0, n34):
    titulo("PRUEBA 2 · ¿Reproduce lo que NO se usó para calibrar?")
    idx = indice(n34)
    r = {}
    X = ref(p)
    n = X.shape[0]

    # --- espectro
    xo = tramo(idx, a0, 1950, 2026)
    xm = X[:, :xo.shape[1]]

    def espectro(x):
        f, P = signal.periodogram(x, fs=12, detrend="constant", axis=1)
        tot = P[:, 1:].sum(1)
        b27 = P[:, (f >= 1 / 7) & (f <= 1 / 2)].sum(1) / tot
        blf = P[:, (f > 0) & (f < 1 / 7)].sum(1) / tot
        bhf = P[:, f > 1 / 2].sum(1) / tot
        k = np.ones(5) / 5
        Ps = np.apply_along_axis(lambda v: np.convolve(v, k, mode="same"), 1, P)
        sel = (f > 1 / 15) & (f < 1)
        pico = 1 / f[sel][np.argmax(Ps[:, sel], axis=1)]
        return f, Ps, b27, blf, bhf, pico

    f, Pso, *o = espectro(xo)
    _, Psm, *m = espectro(xm)
    print("Espectro de potencia (periodograma, ventanas de 76 años; observado 1950-2025 vs 4000 ventanas del modelo):")
    filas = []
    for nombre, vo, vm in zip(["fracción de varianza 2-7 años", "fracción > 7 años", "fracción < 2 años", "periodo del pico (años)"], o, m):
        lo, med, hi = pct(vm)
        filas.append([nombre, float(vo[0]), med, f"{lo:.2f} – {hi:.2f}", rango(vo[0], vm)])
        r[f"espectro|{nombre}"] = {"obs": float(vo[0]), "mod": [lo, med, hi], "rango": rango(vo[0], vm)}
    tabla(["estadístico", "observado", "modelo mediana", "modelo 95 %", "rango obs"], filas)
    sel = (f > 1 / 20) & (f < 2)
    lo, hi = np.percentile(np.log(Psm[:, sel]), [2.5, 97.5], axis=0)
    dentro = ((np.log(Pso[0, sel]) >= lo) & (np.log(Pso[0, sel]) <= hi)).mean()
    fuera_f = f[sel][(np.log(Pso[0, sel]) < lo) | (np.log(Pso[0, sel]) > hi)]
    print(f"  {dentro * 100:.0f} % de las frecuencias (periodos 0.5-20 años) cae dentro de la banda 95 % del modelo (esperado ~95 %).")
    print("  periodos fuera de banda (años):", np.round(1 / fuera_f, 2).tolist())
    r["espectro|dentro_banda"] = float(dentro)
    r["espectro|fuera"] = np.round(1 / fuera_f, 2).tolist()

    # --- función de autocorrelación completa
    def acf(x, lags):
        z = x - x.mean(1, keepdims=True)
        v = (z ** 2).mean(1)
        return np.stack([(z[:, L:] * z[:, :-L]).mean(1) / v for L in lags], 1)

    lags = [1, 3, 6, 9, 12, 18, 24, 30, 36, 48]
    ao, am = acf(xo, lags)[0], acf(xm, lags)
    print("\nAutocorrelación (solo el rezago 12 se calibró):")
    filas = []
    for i, L in enumerate(lags):
        lo, med, hi = pct(am[:, i])
        filas.append([L, float(ao[i]), med, f"{lo:.2f} – {hi:.2f}", rango(ao[i], am[:, i])])
        r[f"acf|{L}"] = {"obs": float(ao[i]), "mod": [lo, med, hi], "rango": rango(ao[i], am[:, i])}
    tabla(["rezago (meses)", "observado", "modelo mediana", "modelo 95 %", "rango obs"], filas)

    # --- curtosis y extremos
    def curt(x):
        z = x - x.mean(1, keepdims=True)
        return (z ** 4).mean(1) / (z ** 2).mean(1) ** 2 - 3

    filas = []
    for nombre, fo, fm in (("curtosis (exceso)", curt(xo)[0], curt(xm)), ("máximo en 76 años (°C)", xo.max(), xm.max(1)),
                           ("mínimo en 76 años (°C)", xo.min(), xm.min(1))):
        lo, med, hi = pct(fm)
        filas.append([nombre, float(fo), med, f"{lo:.2f} – {hi:.2f}", rango(fo, fm)])
        r[f"forma|{nombre}"] = {"obs": float(fo), "mod": [lo, med, hi], "rango": rango(fo, fm)}
    print("\nForma de la distribución:")
    tabla(["estadístico", "observado", "modelo mediana", "modelo 95 %", "rango obs"], filas)

    # --- esperas entre fuertes+
    XL = ref(p, "largo")
    wm = esperas(eventos2d(XL))
    evc = eventos2d(X[:, :1872])  # ventanas de 156 años
    okc = evc["pico"] >= 1.5
    fc, tc = evc["fila"][okc], evc["k"][okc] / 12
    cortes = np.searchsorted(fc, np.arange(n + 1))
    wm_s = np.sort(wm)

    def ks(w):
        w = np.sort(w)
        F = np.searchsorted(wm_s, w, side="right") / len(wm_s)
        i = np.arange(1, len(w) + 1)
        return max(np.max(i / len(w) - F), np.max(F - (i - 1) / len(w)))

    print("\nEsperas entre Niños fuertes+ (KS contra 1 000 000 de años simulados; valor p por Monte Carlo con ventanas del modelo):")
    filas = []
    for etiqueta, y0, anios in (("1870-2025", 1870, 156), ("1950-2025", 1950, 76)):
        e = ev_obs(idx, a0, y0, 2026)
        wo = np.diff(e["t"][e["pico"] >= 1.5])
        D = ks(wo)
        Ds, nws, medias, mins, cvs = [], [], [], [], []
        for i in range(n):
            t = tc[cortes[i]:cortes[i + 1]]
            t = t[t < anios]
            w = np.diff(t)
            nws.append(len(w))
            if len(w) >= 3:
                Ds.append(ks(w)); medias.append(w.mean()); mins.append(w.min()); cvs.append(w.std() / w.mean())
        pmc = float((np.array(Ds) >= D).mean())
        pasint = float(stats.kstest(wo, lambda v: np.searchsorted(wm_s, v, side="right") / len(wm_s)).pvalue)
        cvo = wo.std() / wo.mean()
        filas.append([etiqueta, len(wo), wo.mean(), float(np.median(wo)), wo.min(), cvo, D, pmc, pasint,
                      rango(wo.mean(), medias), rango(wo.min(), mins), rango(cvo, cvs)])
        r[f"esperas|{etiqueta}"] = {"n": len(wo), "media": wo.mean(), "mediana": float(np.median(wo)), "min": wo.min(), "cv": cvo, "D": D,
                                    "p_mc": pmc, "p_asint": pasint, "rango_media": rango(wo.mean(), medias),
                                    "rango_min": rango(wo.min(), mins), "rango_cv": rango(cvo, cvs), "valores": np.round(wo, 1).tolist()}
    tabla(["periodo", "n esperas", "media", "mediana", "mín", "CV", "KS D", "p (MC)", "p (asint.)", "rango media", "rango mín", "rango CV"], filas)
    med = float(np.median(wm))
    print(f"  modelo: media {wm.mean():.1f}, mediana {med:.1f}, CV {wm.std() / wm.mean():.2f}, P(espera<5) {np.mean(wm < 5):.3f}, "
          f"P(<3) {np.mean(wm < 3):.3f}, p10 {np.percentile(wm, 10):.1f}, p90 {np.percentile(wm, 90):.1f}")
    print(f"  exponencial con la misma media: P(<5) {1 - np.exp(-5 / wm.mean()):.3f}, P(<3) {1 - np.exp(-3 / wm.mean()):.3f} -> el modelo NO es sin memoria")
    r["esperas|modelo"] = {"media": wm.mean(), "mediana": med, "cv": wm.std() / wm.mean(), "p_lt5": float(np.mean(wm < 5)),
                           "p_lt3": float(np.mean(wm < 3)), "p10": float(np.percentile(wm, 10)), "p90": float(np.percentile(wm, 90)),
                           "exp_lt5": float(1 - np.exp(-5 / wm.mean())), "exp_lt3": float(1 - np.exp(-3 / wm.mean()))}

    # --- duración, bloqueo estacional, La Niña
    evm = eventos2d(xm)
    evn = eventos2d(xm, signo=-1)

    def por_fila(ev, valores, sel=None):
        sel = np.ones(len(valores), bool) if sel is None else sel
        s = np.bincount(ev["fila"][sel], weights=valores[sel], minlength=n)
        c = np.bincount(ev["fila"][sel], minlength=n)
        return (s / np.maximum(c, 1))[c > 0]

    eo = ev_obs(idx, a0, 1950, 2026)
    en = ev_obs(idx, a0, 1950, 2026, signo=-1)
    print("\nDuración de eventos (meses con media trimestral sobre/bajo el umbral), 1950-2025 vs ventanas de 76 años:")
    filas = []
    casos = [("Niño: duración media", eo["meses"].mean(), por_fila(evm, evm["meses"].astype(float))),
             ("Niño fuerte+: duración media", eo["meses"][eo["pico"] >= 1.5].mean(), por_fila(evm, evm["meses"].astype(float), evm["pico"] >= 1.5)),
             ("Niño: fracción >= 18 meses", (eo["meses"] >= 18).mean(), por_fila(evm, (evm["meses"] >= 18).astype(float))),
             ("Niña: duración media", en["meses"].mean(), por_fila(evn, evn["meses"].astype(float))),
             ("Niña: fracción >= 18 meses", (en["meses"] >= 18).mean(), por_fila(evn, (evn["meses"] >= 18).astype(float))),
             ("Niña: duración máxima", float(en["meses"].max()), np.array([evn["meses"][evn["fila"] == i].max() for i in range(0, n, 4) if (evn["fila"] == i).any()]))]
    for nombre, vo, vm in casos:
        lo, medv, hi = pct(vm)
        filas.append([nombre, float(vo), medv, f"{lo:.2f} – {hi:.2f}", rango(vo, vm)])
        r[f"duracion|{nombre}"] = {"obs": float(vo), "mod": [lo, medv, hi], "rango": rango(vo, vm)}
    tabla(["estadístico", "observado", "modelo mediana", "modelo 95 %", "rango obs"], filas)

    print("\nBloqueo estacional: mes del pico de los eventos El Niño (% de eventos):")
    meses = "ene feb mar abr may jun jul ago sep oct nov dic".split()
    eoL = ev_obs(idx, a0, 1870, 2026)
    hm = np.bincount(evm["k"] % 12, minlength=12) / len(evm["k"]) * 100
    ho = np.bincount(eo["mes"], minlength=12) / len(eo["mes"]) * 100
    hoL = np.bincount(eoL["mes"], minlength=12) / len(eoL["mes"]) * 100
    tabla(["serie"] + meses, [["obs 1950-2025"] + [f"{v:.0f}" for v in ho], ["obs 1870-2025"] + [f"{v:.0f}" for v in hoL],
                              ["modelo"] + [f"{v:.0f}" for v in hm]])
    ndj = np.isin(evm["k"] % 12, (10, 11, 0))
    pm = ndj.mean()
    ko, no = int(np.isin(eo["mes"], (10, 11, 0)).sum()), len(eo["mes"])
    koL, noL = int(np.isin(eoL["mes"], (10, 11, 0)).sum()), len(eoL["mes"])
    pb = stats.binomtest(ko, no, pm).pvalue
    pbL = stats.binomtest(koL, noL, pm).pvalue
    fuertes = evm["pico"] >= 1.5
    pmF = ndj[fuertes].mean()
    koF, noF = int(np.isin(eoL["mes"][eoL["pico"] >= 1.5], (10, 11, 0)).sum()), int((eoL["pico"] >= 1.5).sum())
    print(f"  picos en nov-ene: modelo {pm * 100:.0f} %; obs 1950-2025 {ko}/{no} ({ko / no * 100:.0f} %, binomial p={pb:.3f}); "
          f"obs 1870-2025 {koL}/{noL} ({koL / noL * 100:.0f} %, p={pbL:.4f})")
    print(f"  solo fuertes+: modelo {pmF * 100:.0f} %; obs 1870-2025 {koF}/{noF} (p={stats.binomtest(koF, noF, pmF).pvalue:.3f})")
    r["estacional|ndj"] = {"modelo": float(pm), "obs50": [ko, no, float(pb)], "obs1870": [koL, noL, float(pbL)],
                           "modelo_fuertes": float(pmF), "obs_fuertes": [koF, noF]}
    r["estacional|hist"] = {"modelo": hm.round(1).tolist(), "obs50": ho.round(1).tolist(), "obs1870": hoL.round(1).tolist()}
    sdo = xo.reshape(-1, 12).std(0)
    sdm = np.sqrt((xm.reshape(n, -1, 12) ** 2).mean((0, 1)))
    print("  desviación estándar por mes calendario (°C):")
    tabla(["serie"] + meses + ["máx/mín"], [["obs 1950-2025"] + [f"{v:.2f}" for v in sdo] + [f"{sdo.max() / sdo.min():.2f}"],
                                             ["modelo"] + [f"{v:.2f}" for v in sdm] + [f"{sdm.max() / sdm.min():.2f}"]])
    sdw = xm.reshape(n, -1, 12).std(1)
    rr = sdw.max(1) / sdw.min(1)
    print(f"  razón máx/mín en ventanas del modelo: 95 % {pct(rr)[0]:.2f} – {pct(rr)[2]:.2f}; rango obs {rango(sdo.max() / sdo.min(), rr):.3f}")
    r["estacional|sd_mes"] = {"obs": sdo.round(3).tolist(), "modelo": sdm.round(3).tolist(), "razon_obs": float(sdo.max() / sdo.min()),
                              "razon_mod95": [pct(rr)[0], pct(rr)[2]], "rango": rango(sdo.max() / sdo.min(), rr)}

    print("\nLa Niña (regla espejo: <= -0.5 °C durante >= 5 meses), eventos por siglo, 1950-2025 vs ventanas de 76 años:")
    cn = cuentas(evn, n, signo=-1) / 76 * 100
    filas = []
    for j, u in enumerate(UMB):
        vo = (en["pico"] <= -u).sum() / 76 * 100
        lo, medv, hi = pct(cn[:, j])
        filas.append([f"<= -{u}", float(vo), float(cn[:, j].mean()), f"{lo:.1f} – {hi:.1f}", rango(vo, cn[:, j])])
        r[f"nina|{u}"] = {"obs": float(vo), "mod_media": float(cn[:, j].mean()), "mod95": [lo, hi], "rango": rango(vo, cn[:, j])}
    tabla(["pico", "observado", "modelo media", "modelo 95 %", "rango obs"], filas)

    # --- 1870-1949 y 1950-2025 frente a ventanas del modelo
    print("\n¿Es cada periodo observado una ventana plausible del modelo calibrado? (rango < 0.025 o > 0.975 = incompatible al 95 %)")
    nombres = ["sd", "asimetría", "ac12", "eventos>=0.5 /siglo", ">=1.0 /siglo", ">=1.5 /siglo", ">=2.0 /siglo"]
    for etiqueta, y0, y1 in (("1950-2025 (calibración)", 1950, 2026), ("1870-1949 (fuera de muestra)", 1870, 1950),
                             ("1870-1909", 1870, 1910), ("1910-1949", 1910, 1950)):
        xo2 = tramo(idx, a0, y0, y1)
        M = xo2.shape[1]
        xm2 = X[:, :M]
        o7 = objetivos(idx, a0, y0, y1)
        sdm_, skm_, acm_ = est_filas(xm2)
        c = cuentas(eventos2d(xm2), n) / (y1 - y0) * 100
        m7 = [sdm_, skm_, acm_, c[:, 0], c[:, 1], c[:, 2], c[:, 3]]
        print(f"  {etiqueta}:")
        filas = []
        for nombre, vo, vm in zip(nombres, o7, m7):
            lo, medv, hi = pct(vm)
            rg = rango(vo, vm)
            filas.append([nombre, float(vo), medv, f"{lo:.2f} – {hi:.2f}", rg, "FUERA" if rg < 0.025 or rg > 0.975 else "ok"])
            r[f"compat|{etiqueta}|{nombre}"] = {"obs": float(vo), "mod": [lo, medv, hi], "rango": rg}
        tabla(["estadístico", "observado", "modelo mediana", "modelo 95 %", "rango obs", ""], filas)
    # --- ¿es estacionaria la variabilidad? sd en ventanas móviles de 30 años
    print("\nDesviación estándar en ventanas móviles de 30 años (¿el aumento reciente cabe en la variabilidad muestral del modelo?):")

    def sd30(x):  # x: (n, años*12) -> (n, años-29)
        y = x.reshape(x.shape[0], -1, 12)
        c1 = np.cumsum(np.pad(y.sum(2), ((0, 0), (1, 0))), 1)
        c2 = np.cumsum(np.pad((y ** 2).sum(2), ((0, 0), (1, 0))), 1)
        s1, s2 = c1[:, 30:] - c1[:, :-30], c2[:, 30:] - c2[:, :-30]
        return np.sqrt(s2 / 360 - (s1 / 360) ** 2)

    filas = []
    for etiqueta, y0 in (("1871-2025", 1871), ("1950-2025", 1950)):
        so = sd30(tramo(idx, a0, y0, 2026))[0]
        sm = sd30(X[:, :(2026 - y0) * 12])
        ro, rm = so.max() / so.min(), sm.max(1) / sm.min(1)
        filas.append([etiqueta, float(so.min()), int(y0 + so.argmin()), float(so.max()), int(y0 + so.argmax()), float(so[-1]), float(ro),
                      "{:.2f} – {:.2f}".format(*pct(rm, (2.5, 97.5))), rango(ro, rm), rango(so[-1], sm[:, -1]),
                      float(np.mean(sm[:, -1] - sm[:, 0] >= so[-1] - so[0]))])
        r[f"sd30|{etiqueta}"] = {"min": float(so.min()), "max": float(so.max()), "ultima": float(so[-1]), "razon": float(ro),
                                 "razon_mod95": pct(rm, (2.5, 97.5)), "rango_razon": rango(ro, rm), "rango_ultima": rango(so[-1], sm[:, -1])}
    tabla(["periodo", "sd mín", "ventana desde", "sd máx", "ventana desde", "sd últimos 30 a", "razón máx/mín obs", "razón máx/mín modelo 95 %",
           "rango razón", "rango sd última ventana", "P(modelo: aumento primera->última >= obs)"], filas)
    s30 = sd30(X[:, :360])[:, 0]
    print(f"  sd de una ventana cualquiera de 30 años en el modelo estacionario: mediana {np.median(s30):.2f}, 95 % {pct(s30)[0]:.2f} – {pct(s30)[2]:.2f}")
    r["sd30|modelo"] = pct(s30)

    # --- fase del ciclo estacional: ¿se arregla el bloqueo moviendo el máximo de crecimiento?
    print("\nExperimento: fase y amplitud del ciclo estacional del crecimiento (resto de parámetros fijos, 200 000 años):")
    filas = []
    for fase in (11, 10, 9, 8):
        for kc in (1, 2, 3):
            q = p.copy()
            q[1] *= kc
            x = media3(sim(q, 2400, 1000, 3, quemar=240, fase=fase))
            ev = eventos2d(x)
            sdmes = np.sqrt((x.reshape(1000, -1, 12) ** 2).mean((0, 1)))
            t = cuentas(ev, 1000).sum(0) / 2000
            filas.append([meses[fase], kc, float(np.isin(ev["k"] % 12, (10, 11, 0)).mean()), float(sdmes.max() / sdmes.min()),
                          meses[sdmes.argmax()], meses[sdmes.argmin()], float(x.std()), 100 / t[2], 100 / t[3]])
    tabla(["mes de máximo crecimiento", "c ×", "picos en nov-ene", "sd máx/mín", "mes sd máx", "mes sd mín", "sd", "fuerte+ cada", "muy fuerte cada"], filas)
    print("  observado: picos en nov-ene 82 %, sd máx/mín 2.0, máximo en dic, mínimo en may.")
    r["fase"] = filas
    RES["p2"] = r


# ------------------------------------------------------------------ PRUEBA 3
def costo_fn(q, blancos, seed, N=200, MESES=1200, sub=4):
    a, c, w, r, d, s, b = q
    if not (-0.2 < a < 0.1 and 0 <= c < 0.3 and 0.03 < w < 0.4 and 0 < r < 0.3
            and 0 <= d < 0.2 and 0.02 < s < 0.6 and 0 <= b < 2):
        return 1e6
    T = sim(q, MESES, N, seed, sub=sub)
    if not np.isfinite(T).all() or np.abs(T).max() > 20:
        return 1e6
    x = media3(T)
    sd, sk, ac = est_conjunto(x)
    t = cuentas(eventos2d(x), N).sum(0) / (N * MESES / 12) * 100
    sd_o, sk_o, ac_o = blancos[:3]
    t_o = blancos[3:]
    return float(((sd - sd_o) / 0.05) ** 2 + ((sk - sk_o) / 0.15) ** 2 + ((ac - ac_o) / 0.08) ** 2
                 + (((t - t_o) / np.maximum(t_o, 3) / 0.15) ** 2).sum())


def escala_x(p, meta, seed=11, mec="s", n=1000, anios=200, base=None):
    """Valor del mecanismo `mec` que multiplica por `meta` la tasa de eventos >= 2.0 (bisección, números aleatorios comunes)."""
    def tasa(q):
        x = media3(sim(q, anios * 12, n, seed, quemar=240))
        if not np.isfinite(x).all():
            return np.inf
        return cuentas(eventos2d(x), n)[:, 3].sum()

    base = tasa(p) if base is None else base
    lo, hi = BRACKET[mec]
    if tasa(modificar(p, mec, hi)) / base < meta:
        return None
    for _ in range(13):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if tasa(modificar(p, mec, mid)) / base < meta else (lo, mid)
    return (lo + hi) / 2


BRACKET = {"s": (1.0, 1.8), "a": (0.0, 0.06), "w": (1.0, 2.5), "b": (1.0, 4.0), "c": (1.0, 4.0), "d": (1.0, 30.0), "r": (1.0, 30.0)}
MEC_TXT = {"s": "ruido s × k", "a": "crecimiento a + Δ", "w": "acoplamiento w × k", "b": "ruido multiplicativo b × k",
           "c": "ciclo estacional c × k", "d": "saturación d ÷ k", "r": "amortiguamiento de h r ÷ k"}


def modificar(p, mec, v):
    q = np.array(p, dtype=float)
    if mec == "s":
        q[5] *= v
    elif mec == "a":
        q[0] += v
    elif mec == "w":
        q[2] *= v
    elif mec == "b":
        q[6] *= v
    elif mec == "c":
        q[1] *= v
    elif mec == "d":
        q[4] /= v
    elif mec == "r":
        q[3] /= v
    return q


def _calibrar(arg):
    """Una calibración Nelder-Mead (como calibrar.py) + evaluación independiente. Corre en un proceso aparte."""
    etiqueta, p0, blancos, seed, fijos, blancos_eval = arg
    libres = [i for i in range(7) if i not in fijos]
    base = np.array(p0, dtype=float)
    for i, v in fijos.items():
        base[i] = v

    def f(v):
        q = base.copy()
        q[libres] = v
        return costo_fn(q, blancos, seed)

    t0 = time.time()
    q = base.copy()
    if libres:
        m = minimize(f, base[libres], method="Nelder-Mead", options={"maxiter": 700, "xatol": 1e-4, "fatol": 1e-3})
        q[libres] = m.x
        out = {"etiqueta": etiqueta, "p": q.tolist(), "costo": float(m.fun), "nit": int(m.nit), "exito": bool(m.success)}
    else:  # solo evaluar un conjunto dado
        out = {"etiqueta": etiqueta, "p": q.tolist(), "costo": costo_fn(q, blancos, seed), "nit": 0, "exito": True}
    out["seg"] = time.time() - t0
    if out["costo"] < 1e5:
        out["costo_indep"] = float(np.mean([costo_fn(q, blancos_eval, s, N=1000) for s in (1001, 1002)]))
        out["met"] = metricas(q)
        # ¿cuántos de los 7 blancos observados caen dentro del 95 % de ventanas de 76 años de ESTE conjunto?
        x = media3(sim(q, 912, 3000, 404, quemar=240))
        sd, sk, ac = est_filas(x)
        c = cuentas(eventos2d(x), 3000) / 76 * 100
        rg = [rango(o, v) for o, v in zip(blancos_eval, [sd, sk, ac, c[:, 0], c[:, 1], c[:, 2], c[:, 3]])]
        out["rangos"] = rg
        out["dentro95"] = int(sum(0.025 <= v <= 0.975 for v in rg))
        k2 = escala_x(q, 2.0, n=600)
        out["k_x2"] = k2
        if k2:
            out["met_x2"] = metricas(modificar(q, "s", k2), n=1000)
    return out


def prueba3(mod, p, a0, n34, procesos=7, rapido=False):
    titulo("PRUEBA 3 · Sensibilidad e identificabilidad")
    r = {}
    idx = indice(n34)
    bl_cal = objetivos_calibrar()
    bl = objetivos(idx, a0, 1950, 2026)
    print("blancos como en calibrar.py (JSON redondeado):", np.round(bl_cal, 3).tolist())
    print("blancos con precisión completa:               ", np.round(bl, 3).tolist())

    # (a) ventana de climatología
    print("\n(a) Ventana de la climatología móvil -> estadísticos y conteos observados")
    filas = []
    for v in (21, 31, 41, 51, None):
        i2 = indice(n34, v)
        o = objetivos(i2, a0, 1950, 2026)
        e = ev_obs(i2, a0, 1950, 2026)
        eL = ev_obs(i2, a0, 1870, 2026)
        ult = np.nanmax(i2[-8:])
        fila = ["fija 1981-2010" if v is None else f"{v} años", o[0], o[1], o[2], int((e["pico"] >= 0.5).sum()), int((e["pico"] >= 1.0).sum()),
                int((e["pico"] >= 1.5).sum()), int((e["pico"] >= 2.0).sum()), int((eL["pico"] >= 1.5).sum()), int((eL["pico"] >= 2.0).sum()), float(ult)]
        filas.append(fila)
        r[f"clim|{v}"] = fila[1:]
    tabla(["climatología", "sd", "asim", "ac12", ">=0.5", ">=1.0", ">=1.5", ">=2.0", ">=1.5 (1870-)", ">=2.0 (1870-)", "último trimestre 2026"], filas)

    # (b) umbrales en el modelo
    print("\n(b) Sensibilidad del modelo al umbral de categoría (1 000 000 de años)")
    XL = ref(p, "largo")
    ev = eventos2d(XL)
    tot = XL.shape[0] * XL.shape[1] / 12
    filas = []
    for u in (1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 1.9, 2.0, 2.1, 2.2):
        k = (ev["pico"] >= u).sum()
        filas.append([u, tot / k])
        r[f"umbral_mod|{u}"] = tot / k
    tabla(["umbral °C", "modelo: cada (años)"], filas)
    for mm in (4, 5, 6):
        e2 = eventos2d(XL, min_meses=mm)
        print(f"  regla de >= {mm} meses: eventos/siglo {np.round(cuentas(e2, XL.shape[0]).sum(0) / tot * 100, 2).tolist()}")
    for u0 in (0.4, 0.5, 0.6):
        e2 = eventos2d(XL, umbral=u0)
        print(f"  umbral de evento {u0}: fuerte+ cada {tot / (e2['pico'] >= 1.5).sum():.2f} años; todos/siglo {len(e2['pico']) / tot * 100:.1f}")

    # (e) subpasos
    print("\n(e) Número de subpasos del integrador (parámetros fijos; 400 000 años por fila)")
    filas = []
    for sub in (1, 2, 4, 8, 16):
        x = media3(sim(p, 2400, 2000, 55, sub=sub, quemar=240))
        sd, sk, ac = est_conjunto(x)
        t = cuentas(eventos2d(x), 2000).sum(0) / 400000 * 100
        filas.append([sub, sd, sk, ac, *[float(v) for v in t], 100 / t[2], 100 / t[3]])
        r[f"sub|{sub}"] = [sd, sk, ac, *t.tolist()]
    tabla(["subpasos", "sd", "asim", "ac12", ">=0.5/s", ">=1.0/s", ">=1.5/s", ">=2.0/s", "fuerte+ cada", "muy fuerte cada"], filas)

    # ruido Monte Carlo de la evaluación con otras semillas (parámetros publicados)
    cs = [costo_fn(p, bl_cal, s) for s in range(1, 13)]
    c7 = costo_fn(p, bl_cal, 7)
    print(f"\nCosto de los parámetros publicados: semilla 7 (la de la calibración) = {c7:.2f}; con otras 12 semillas: "
          f"media {np.mean(cs):.2f}, rango {min(cs):.2f} – {max(cs):.2f}  -> "
          + ("la semilla 7 queda dentro del rango de otras semillas: no hay sobreajuste apreciable a la semilla"
             if min(cs) <= c7 <= max(cs) else "la semilla 7 queda fuera del rango: el optimizador sobreajusta la semilla"))
    r["costo_pub"] = {"semilla7": c7, "otras": cs}
    cs_big = costo_fn(p, bl_cal, 1001, N=1000)
    print(f"  costo con 100 000 años (semilla independiente): {cs_big:.2f}")

    # (c)(d)(f) recalibraciones
    oni = leer_oni()
    idx_oni = np.full((2027 - 1950) * 12, np.nan)
    idx_oni[:len(oni)] = oni
    trabajos = [("repro: 1950-2025, semilla 7, mismo arranque", P0_CAL, bl_cal, 7, {}, bl_cal)]
    for s in (1, 2, 3, 4, 5):
        trabajos.append((f"semilla {s}", P0_CAL, bl_cal, s, {}, bl_cal))
    for etiqueta, blancos in (("periodo 1870-2025", objetivos(idx, a0, 1870, 2026)), ("periodo 1870-1949", objetivos(idx, a0, 1870, 1950)),
                              ("periodo 1980-2025", objetivos(idx, a0, 1980, 2026)), ("blancos precisos (1977 débil)", bl),
                              ("ONI oficial 1950-2025", objetivos(idx_oni, 1950, 1950, 2026)),
                              ("sin re-anclar (base fija)", objetivos(indice(n34, None), a0, 1950, 2026)),
                              ("climatología 21 años", objetivos(indice(n34, 21), a0, 1950, 2026)),
                              ("climatología 41 años", objetivos(indice(n34, 41), a0, 1950, 2026))):
        trabajos.append((etiqueta, P0_CAL, blancos, 7, {}, blancos))
        r[f"blancos|{etiqueta}"] = blancos.tolist()
    g = np.random.default_rng(31)
    lim = np.array([[-0.10, 0.02], [0.02, 0.15], [0.06, 0.25], [0.005, 0.10], [0.002, 0.08], [0.12, 0.40], [0.1, 1.2]])
    for i in range(6 if rapido else 16):
        trabajos.append((f"arranque aleatorio {i + 1}", lim[:, 0] + g.random(7) * (lim[:, 1] - lim[:, 0]), bl_cal, 7, {}, bl_cal))
    trabajos.append(("estructura: sin término cúbico (d=0)", P0_CAL, bl_cal, 7, {4: 0.0}, bl_cal))
    trabajos.append(("estructura: sin ruido multiplicativo (b=0)", P0_CAL, bl_cal, 7, {6: 0.0}, bl_cal))
    trabajos.append(("estructura: sin ciclo estacional (c=0)", P0_CAL, bl_cal, 7, {1: 0.0}, bl_cal))
    trabajos.append(("estructura: r=0 (h sin amortiguar)", P0_CAL, bl_cal, 7, {3: 1e-6}, bl_cal))
    print(f"\n(c)(d)(f) {len(trabajos)} recalibraciones Nelder-Mead en paralelo…", flush=True)
    t0 = time.time()
    with Pool(procesos) as pool:
        sal = pool.map(_calibrar, trabajos, chunksize=1)
    print(f"  hecho en {time.time() - t0:.0f} s")

    pub = _calibrar(("publicado (modelo.json)", p, bl_cal, 7, {i: v for i, v in enumerate(p)}, bl_cal))
    sal = [pub] + sal
    filas = []
    for s in sal:
        m = s.get("met")
        if not m:
            filas.append([s["etiqueta"], *[f"{v:.4f}" for v in s["p"]], s["costo"], "—", "—", "—", "—", "—", "—", "—", "—", "—"])
            continue
        m2 = s.get("met_x2")
        filas.append([s["etiqueta"], *[f"{v:.4f}" for v in s["p"]], s["costo"], s["costo_indep"], s["dentro95"], m["cada_F"], m["cada_MF"],
                      m["frac_esperas_lt5"], m["p_doble_20a"], s["k_x2"] if s["k_x2"] else "no alcanza",
                      m2["cada_F"] if m2 else "—", m2["p_doble_20a"] if m2 else "—"])
    tabla(["calibración", *NOM, "costo (sem. propia)", "costo indep.", "blancos en 95 %", "fuerte+ cada", "muy fuerte cada",
           "frac. esperas <5a", "P(doble en 20a)", "k para ×2", "×2: fuerte+ cada", "×2: P(doble 20a)"], filas)
    r["calibraciones"] = sal
    rep = sal[1]
    print(f"\n  Reproducibilidad: max |Δparámetro| respecto a modelo.json = {np.max(np.abs(np.array(rep['p']) - p)):.2e} "
          f"({rep['nit']} iteraciones, convergió={rep['exito']})")
    buenos = [s for s in sal if s.get("met") and s["etiqueta"].startswith(("publicado", "repro", "semilla", "arranque"))
              and s["dentro95"] == 7 and s["costo_indep"] <= pub["costo_indep"] + 2]
    print(f"\n  Conjuntos 'igual de buenos' (mismos blancos 1950-2025, los 7 dentro del 95 % muestral y costo indep. <= publicado + 2): {len(buenos)}")
    if buenos:
        P = np.array([s["p"] for s in buenos])
        filas = [[k, P[:, i].min(), P[:, i].max(), (P[:, i].max() - P[:, i].min()) / abs(p[i])] for i, k in enumerate(NOM)]
        tabla(["parámetro", "mín", "máx", "amplitud / |valor publicado|"], filas)
        for clave, txt in (("cada_F", "fuerte+ cada"), ("cada_MF", "muy fuerte cada"), ("frac_esperas_lt5", "fracción de esperas < 5 años"),
                           ("p_doble_20a", "P(doble golpe en 20 años)")):
            v = [s["met"][clave] for s in buenos]
            print(f"    {txt}: {min(v):.3f} – {max(v):.3f}")
            r[f"equifinal|{clave}"] = [min(v), max(v)]
        for clave, txt in (("cada_F", "×2: fuerte+ cada"), ("p_doble_20a", "×2: P(doble golpe en 20 años)")):
            v = [s["met_x2"][clave] for s in buenos if s.get("met_x2")]
            print(f"    {txt}: {min(v):.3f} – {max(v):.3f}")
            r[f"equifinal_x2|{clave}"] = [min(v), max(v)]
        v = [s["k_x2"] for s in buenos if s["k_x2"]]
        print(f"    k de ruido para ×2: {min(v):.3f} – {max(v):.3f}")
        r["equifinal|k_x2"] = [min(v), max(v)]
        r["equifinal|n"] = len(buenos)
    RES["p3"] = r


# ------------------------------------------------------------------ futuros (réplica de app.js)
# Inicio de los futuros, leído de modelo.json a nivel de módulo (los procesos hijos de Pool lo necesitan):
# app.js usa T0F = anio + mes/12 con mes 0-based = primer mes simulado (hoy: diciembre de 2026, desde el estado de noviembre).
_INI = json.loads((DATOS / "modelo.json").read_text()).get("inicio_futuro", {"anio": 2026, "mes": 11})
MES0_F = _INI["mes"]
T0F = _INI["anio"] + MES0_F / 12
MESES_F = round((2101 - T0F) * 12)
ANIOS_F = 2101 - 2027
_EVC = [e for e in json.loads((DATOS / "observado.json").read_text())["eventos34"] if e["en_curso"]]
OBS_PICO_T = _EVC[0]["pico_t"] if _EVC else T0F
OBS_PICO = _EVC[0]["pico"] if _EVC else 0.0


def tendencia(mod, desde=1945):
    """Réplica del objeto TEND de app.js: recta de sd30 observada desde `desde`, traducida a k(t)."""
    obs = json.loads((DATOS / "observado.json").read_text())
    pts = np.array([q for q in obs["sd30"] if q[0] >= desde])
    pend, orden = np.polyfit(pts[:, 0], pts[:, 1], 1)
    sd0 = mod["modelo_100k_anios"]["sd"]
    sd_en = lambda a: orden + pend * a
    k_en = lambda a: np.maximum(0.5, 1 + (sd_en(a) / sd0 - 1) / 0.65)
    kmes = k_en(T0F + np.arange(MESES_F) / 12)
    return {"pend": float(pend), "orden": float(orden), "sd0": sd0, "sd_en": sd_en, "k_en": k_en, "kmes": kmes, "pts": pts}


def futuros(p, estados, n, seed, T0=None, h0=None, kmes=None):
    """Como futuros() de app.js: n corridas desde el primer mes de inicio_futuro hasta 2100."""
    if T0 is None:
        e = np.asarray(estados)
        i = np.arange(n) % len(e)
        T0, h0 = e[i, 0], e[i, 1]
    x = media3(sim(p, MESES_F, n, seed, mes0=MES0_F, T0=T0, h0=h0, kmes=kmes))
    ev = eventos2d(x)
    ev["t"] = T0F + ev["k"] / 12
    ev["abierto"] = ev["ini"] == 0
    return x, ev


def resumen_js(ev, n, filas_sel=None):
    """resumen() de app.js. Devuelve además el vector por corrida para estimar el error Monte Carlo."""
    nuevo = ~ev["abierto"]
    F = nuevo & (ev["pico"] >= 1.5)
    MF = nuevo & (ev["pico"] >= 2.0)
    nF = np.bincount(ev["fila"][F], minlength=n)
    nMF = np.bincount(ev["fila"][MF], minlength=n)
    h46 = np.bincount(ev["fila"][F & (ev["t"] < 2047)], minlength=n)
    mf46 = np.bincount(ev["fila"][MF & (ev["t"] < 2047)], minlength=n) > 0
    return {"nF": nF, "nMF": nMF, "h46": h46, "mf46": mf46}


def recuperacion_js(ev, n, R=5, modo="js"):
    """recuperacion() de app.js. modo: 'js' tal cual; '2026' fuerza el golpe de 2026 como primer evento;
    'nuevos' solo cuenta pares entre eventos futuros (sin el evento en curso)."""
    ok = ev["pico"] >= 1.5
    if modo != "js":
        ok &= ~ev["abierto"]
    f, t = ev["fila"][ok], ev["t"][ok]
    cortes = np.searchsorted(f, np.arange(n + 1))
    a50 = np.zeros(n, bool)
    a100 = np.zeros(n, bool)
    rec = np.zeros(n)
    for i in range(n):
        ti = t[cortes[i]:cortes[i + 1]]
        if modo == "2026":
            ti = np.concatenate([[OBS_PICO_T], ti])
        d = np.diff(ti)
        a100[i] = (d < R).any()
        a50[i] = ((d < R) & (ti[1:] < 2051)).any()
        fin_prev, cub = 2027.0, 0.0
        for v in ti:
            ini, fin = max(v, fin_prev), min(v + R, 2101)
            if fin > ini:
                cub += fin - ini
                fin_prev = fin
        rec[i] = cub / ANIOS_F
    return {"a50": a50, "a100": a100, "rec": rec}


def banco_estados(p, mes_fin=9, n=200000, anios=40, seed=2027, banda=None):
    """Estados (T, h) al final del mes `mes_fin` tras `anios` de simulación; opcionalmente con T en `banda`."""
    meses = anios * 12 + mes_fin + 1
    _, T, h = sim(p, 1, n, seed, mes0=(mes_fin) % 12, quemar=meses - 1, estado=True)
    if banda:
        ok = (T >= banda[0]) & (T <= banda[1])
        T, h = T[ok], h[ok]
    return T, h


def stats_futuro(ev, n, R=5):
    s = resumen_js(ev, n)
    rc = recuperacion_js(ev, n, R)
    rc26 = recuperacion_js(ev, n, R, "2026")
    rcn = recuperacion_js(ev, n, R, "nuevos")
    F = (~ev["abierto"]) & (ev["pico"] >= 1.5)
    anio = np.floor(ev["t"][F]).astype(int)
    riesgo = [len(np.unique(ev["fila"][F][anio == y])) / n for y in range(2027, 2047)]
    ab = np.zeros(n, bool)
    ab[ev["fila"][ev["abierto"] & (ev["pico"] >= 1.5)]] = True
    return {"cadaF": n * ANIOS_F / s["nF"].sum(), "cadaMF": n * ANIOS_F / s["nMF"].sum(), "media_F_2046": float(s["h46"].mean()),
            "p_0F_2046": float((s["h46"] == 0).mean()), "q_F_2046": pct(s["h46"], (10, 50, 90)), "pMF46": float(s["mf46"].mean()),
            "p50_js": float(rc["a50"].mean()), "p100_js": float(rc["a100"].mean()), "enRec_js": float(rc["rec"].mean()),
            "p50_con2026": float(rc26["a50"].mean()), "p50_solo_nuevos": float(rcn["a50"].mean()),
            "p100_solo_nuevos": float(rcn["a100"].mean()),
            "frac_abierto_detectado": float(ab.mean()), "riesgo_anual": riesgo,
            "_vec": {"nF": s["nF"], "nMF": s["nMF"], "h46": s["h46"], "mf46": s["mf46"], "a50": rc["a50"], "a100": rc["a100"], "rec": rc["rec"]}}


def error_mc(vec, grupo=400):
    """Desviación estándar de cada cifra de la página entre réplicas de `grupo` corridas."""
    n = len(vec["nF"]) // grupo
    f = lambda v: v[:n * grupo].reshape(n, grupo)
    return {"cadaF": float((grupo * ANIOS_F / f(vec["nF"]).sum(1)).std()), "cadaMF": float((grupo * ANIOS_F / f(vec["nMF"]).sum(1)).std()),
            "pMF46": float(f(vec["mf46"]).mean(1).std()), "p50": float(f(vec["a50"]).mean(1).std()),
            "p100": float(f(vec["a100"]).mean(1).std()), "enRec": float(f(vec["rec"]).mean(1).std()), "replicas": n}


# ------------------------------------------------------------------ PRUEBA 4
def _mecanismo(arg):
    p, mec, estados = arg
    out = {"mec": mec}
    for meta in (1.5, 2.0):
        v = escala_x(p, meta, mec=mec)
        if v is None:
            q = modificar(p, mec, BRACKET[mec][1])
            m = metricas(q, n=1000)
            out[str(meta)] = {"valor": None, "max_factor_en_tope": None if m is None else m["por_siglo"][3]}
            continue
        q = modificar(p, mec, v)
        m = metricas(q, seed=909)
        _, ev = futuros(q, estados, 8000, 77)
        sf = stats_futuro(ev, 8000)
        sf.pop("_vec"); sf.pop("riesgo_anual")
        out[str(meta)] = {"valor": v, "met": m, "fut": sf}
    return out


def prueba4(mod, p, a0, n34, procesos=7):
    titulo("PRUEBA 4 · El mismo '×2 de muy fuertes' implementado con distintos mecanismos")
    r = {}
    base = metricas(p, seed=909)
    _, evb = futuros(p, mod["estados_iniciales"], 8000, 77)
    fb = stats_futuro(evb, 8000)
    fb.pop("_vec"); fb.pop("riesgo_anual")
    r["base"] = {"met": base, "fut": fb}
    # verificación de las escalas publicadas con semilla independiente
    print("Verificación de las escalas publicadas (400 000 años, semilla independiente):")
    for meta, k in mod["escala_ruido"].items():
        m = metricas(modificar(p, "s", k), seed=909)
        print(f"  k={k}: muy fuertes × {m['por_siglo'][3] / base['por_siglo'][3]:.2f} (meta ×{meta}); fuertes+ × {m['por_siglo'][2] / base['por_siglo'][2]:.2f}")
        r[f"verif|{meta}"] = m["por_siglo"][3] / base["por_siglo"][3]
    with Pool(procesos) as pool:
        sal = pool.map(_mecanismo, [(p, mec, mod["estados_iniciales"]) for mec in ("s", "a", "w", "b", "c", "d", "r")], chunksize=1)
    for meta in ("1.5", "2.0"):
        print(f"\nMeta: muy fuertes (>=2.0) × {meta}")
        filas = [["línea de base (k=1)", "—", 1.0, base["cada_MF"], base["cada_F"], 100 / base["por_siglo"][1], base["sd"], base["asim"],
                  base["nina_por_siglo"][2], base["espera_mediana"], base["frac_esperas_lt5"], base["p_doble_20a"], fb["p50_js"], fb["p100_js"],
                  fb["pMF46"], fb["enRec_js"]]]
        for s in sal:
            d = s[meta]
            if d["valor"] is None:
                filas.append([MEC_TXT[s["mec"]], f"no alcanza en {BRACKET[s['mec']]}", "—", "—", "—", "—", "—", "—", "—", "—", "—", "—", "—", "—", "—", "—"])
                continue
            m, f = d["met"], d["fut"]
            filas.append([MEC_TXT[s["mec"]], d["valor"], m["por_siglo"][3] / base["por_siglo"][3], m["cada_MF"], m["cada_F"], 100 / m["por_siglo"][1],
                          m["sd"], m["asim"], m["nina_por_siglo"][2], m["espera_mediana"], m["frac_esperas_lt5"], m["p_doble_20a"],
                          f["p50_js"], f["p100_js"], f["pMF46"], f["enRec_js"]])
        tabla(["mecanismo", "valor", "factor MF logrado", "muy fuerte cada", "fuerte+ cada", "moderado+ cada", "sd", "asim",
               "Niña<=-1.5 /siglo", "espera mediana", "frac. esperas<5a", "P(doble en 20a) estac.", "pág.: golpe<2050", "pág.: golpe<2100",
               "pág.: MF<2047", "pág.: tiempo reconstr."], filas)
    r["mecanismos"] = sal

    # ---------- escenario "Si la tendencia sigue" (TEND de app.js)
    titulo("PRUEBA 4b · Escenario 'Si la tendencia sigue' (recta de la sd de 30 años desde 1945 -> k(t))")
    td = tendencia(mod)
    print(f"Recta ajustada a {len(td['pts'])} ventanas (centros {td['pts'][0, 0]:.0f}-{td['pts'][-1, 0]:.1f}): pendiente "
          f"{td['pend'] * 1000:+.2f} milésimas de °C/año; sd de referencia {td['sd0']}")
    filas = []
    for a in (2011, 2027, 2030, 2046, 2060, 2080, 2100):
        filas.append([a, float(td["sd_en"](a)), f"{(td['sd_en'](a) / td['sd0'] - 1) * 100:+.0f} %", float(td["k_en"](a))])
    tabla(["año", "sd recta (°C)", "vs sd0", "k(t)"], filas)
    r["tend"] = {"pend": td["pend"], "k": {str(f[0]): f[3] for f in filas}, "sd": {str(f[0]): f[1] for f in filas}}

    # (i) ¿la conversión sd -> k con 0.65 vale en todo el rango que recorre k(t)?
    print("\n(i) Relación k -> sd del modelo (la página supone sd/sd0 - 1 = 0.65·(k - 1)):")
    filas = []
    for k in (0.88, 1.0, 1.13, 1.26, 1.4, 1.6, 1.8, 2.0):
        m = metricas(modificar(p, "s", k), seed=910, n=1000)
        rr = m["sd"] / base["sd"]
        filas.append([k, m["sd"], f"{(rr - 1) * 100:+.1f} %", (rr - 1) / (k - 1) if k != 1 else float("nan"), m["cada_F"], m["cada_MF"]])
        r[f"tend|k{k}"] = {"sd": m["sd"], "pendiente_equiv": filas[-1][3], "cada_F": m["cada_F"], "cada_MF": m["cada_MF"]}
    tabla(["k", "sd", "Δsd", "Δsd/Δk (página: 0.65)", "fuerte+ cada", "muy fuerte cada"], filas)

    # (ii) ¿la pendiente observada es distinguible del azar del modelo estacionario?
    obs = json.loads((DATOS / "observado.json").read_text())
    sd30o = np.array(obs["sd30"])
    regular = sd30o[:-1]  # el último punto de observado.py es una ventana extra (los últimos 30 años)
    sel = regular[:, 0] >= 1945
    span = int(regular[sel][-1, 0] - regular[sel][0, 0]) + 30  # años de datos que entran en la recta
    X = ref(p)
    M = span * 12
    y = X[:, :M].reshape(X.shape[0], -1, 12)
    c1 = np.cumsum(np.pad(y.sum(2), ((0, 0), (1, 0))), 1)
    c2 = np.cumsum(np.pad((y ** 2).sum(2), ((0, 0), (1, 0))), 1)
    s1, s2 = c1[:, 30:] - c1[:, :-30], c2[:, 30:] - c2[:, :-30]
    sdm = np.sqrt(s2 / 360 - (s1 / 360) ** 2)
    tt = np.arange(sdm.shape[1])
    pend_m = np.polyfit(tt, sdm.T, 1)[0]
    pend_o = np.polyfit(regular[sel][:, 0], regular[sel][:, 1], 1)[0]
    pval = float((pend_m >= pend_o).mean())
    pval2 = float((np.abs(pend_m) >= abs(pend_o)).mean())
    print(f"\n(ii) Pendiente de la sd30 en {span} años de datos: observada {pend_o * 1000:+.2f} m°C/año (sin el punto extra; con él "
          f"{td['pend'] * 1000:+.2f}); en 4000 tramos del modelo SIN cambio: p95 {np.percentile(pend_m, 95) * 1000:+.2f}, "
          f"p97.5 {np.percentile(pend_m, 97.5) * 1000:+.2f}; P(pendiente >= obs) = {pval:.3f}; bilateral {pval2:.3f}")
    print("    Las ventanas móviles se solapan: el error estándar de MCO ingenuo subestima mucho la incertidumbre; esta prueba usa el modelo como nulo.")
    r["tend|signif"] = {"pend_obs": float(pend_o), "p95_modelo": float(np.percentile(pend_m, 95)), "p_unilateral": pval, "p_bilateral": pval2}
    # sensibilidad al año de arranque de la recta
    filas = []
    for desde in (1900, 1930, 1945, 1960, 1975):
        q = tendencia(mod, desde)
        filas.append([desde, q["pend"] * 1000, float(q["k_en"](2046)), float(q["k_en"](2100)), f"{(q['sd_en'](2100) / q['sd0'] - 1) * 100:+.0f} %"])
    tabla(["recta desde", "pendiente m°C/año", "k 2046", "k 2100", "sd 2100 vs sd0"], filas)
    r["tend|desde"] = filas

    # (iii) cifras de la página bajo TEND frente a escenarios constantes
    print("\n(iii) Cifras de la página (8000 futuros desde el estado de 2026):")
    filas = []
    for nombre, kw in (("Menos variable k=0.88", {"kmes": np.full(MESES_F, 0.88)}), ("Promedio 1950-2025 k=1", {}),
                       (f"Últimas décadas k={mod['escala_ruido']['1.5']}", {"kmes": np.full(MESES_F, mod["escala_ruido"]["1.5"])}),
                       (f"Si sigue subiendo k={mod['escala_ruido']['2.0']}", {"kmes": np.full(MESES_F, mod["escala_ruido"]["2.0"])}),
                       ("Si la tendencia sigue k(t)", {"kmes": td["kmes"]})):
        _, ev = futuros(p, mod["estados_iniciales"], 8000, 77, **kw)
        s = stats_futuro(ev, 8000)
        F = (~ev["abierto"]) & (ev["pico"] >= 1.5)
        t = ev["t"][F]
        dec = [np.sum((t >= y0) & (t < y0 + 25)) / (8000 * 25) for y0 in (2027, 2051, 2076)]
        filas.append([nombre, s["cadaF"], s["cadaMF"], s["pMF46"], s["p50_js"], s["p100_js"], s["enRec_js"],
                      *[f"{1 / v:.1f}" if v else "—" for v in dec]])
        r[f"tend|fut|{nombre}"] = {k: v for k, v in s.items() if not k.startswith("_") and k != "riesgo_anual"}
    tabla(["escenario", "fuerte+ cada", "muy fuerte cada", "MF<2047", "golpe<2050", "golpe<2100", "tiempo reconstr.",
           "fuerte+ cada 2027-50", "2051-75", "2076-2100"], filas)
    RES["p4"] = r


# ------------------------------------------------------------------ PRUEBA 5
def banco_mes(p, mes_fin, n=400000, anios=40, seed=2027):
    """Estados (T, h) al cierre del mes `mes_fin` (0 = enero) de un modelo estacionario."""
    return banco_estados(p, mes_fin=mes_fin, n=n, anios=anios, seed=seed)


def h_vecinos(Tb, hb, T0, g, m=300, ancho=0.15):
    """h para cada T0: se sortea entre los estados del banco con T a menos de `ancho` (o los m más cercanos)."""
    out = np.empty(len(T0))
    orden = np.argsort(Tb)
    Ts = Tb[orden]
    for i, t in enumerate(T0):
        lo, hi = np.searchsorted(Ts, t - ancho), np.searchsorted(Ts, t + ancho)
        if hi - lo < m:
            c = np.searchsorted(Ts, t)
            lo, hi = max(0, c - m // 2), min(len(Ts), c + m // 2)
        out[i] = hb[orden[g.integers(lo, hi)]]
    return out


def curso(p, T0, h0, seed, k=1.0, meses=36, mes0=11, t0=0.0, pico_obs=0.0, min_meses=5):
    """Cómo termina el evento en curso (réplica de enCurso de app.js) y la versión sin el filtro de 5 meses.

    Devuelve pico (max con lo ya observado), fin (año decimal: primer mes bajo 0.5), y si app.js lo detecta."""
    q = np.array(p, float)
    q[5] *= k
    x = media3(sim(q, meses, len(T0), seed, mes0=mes0, T0=T0, h0=h0))
    sobre = x >= 0.5
    corre = np.cumprod(sobre, axis=1)  # 1 mientras la racha inicial sigue
    L = corre.sum(1)
    pk = np.where(corre.astype(bool), x, -np.inf).max(1)
    pk = np.maximum(pk, pico_obs)
    fin = t0 + L / 12
    return {"pico": pk, "fin": fin, "L": L, "detecta": L >= min_meses, "cerrado": L < meses}


def prueba5(mod, p, a0, n34):
    titulo("PRUEBA 5 · Condición inicial (noviembre de 2026, T ≈ +3.1 °C) y fiabilidad de #ahora")
    r = {}
    N = 20000
    g = np.random.default_rng(8)
    ci = mod["condicion_inicial"]
    est = np.array(mod["estados_iniciales"])
    mes_ult = int(ci["mes"][5:]) - 1
    t0 = T0F  # primer mes simulado
    print(f"Condición publicada: T observada {ci['T_observada']} en {ci['mes']}; primer mes simulado {t0:.3f}; "
          f"estados de la página: T {est[:, 0].mean():.2f} ± {est[:, 0].std():.2f}, h {est[:, 1].mean():.2f} ± {est[:, 1].std():.2f}")

    # ---------- 5.1 ¿qué tan extremo es el punto de partida para el modelo?
    Tb, hb = banco_mes(p, mes_ult, n=400000)
    T_hoy = ci["T_observada"]
    f_all = float((Tb >= T_hoy).mean())
    f_18 = float((Tb[Tb >= 1.8] >= T_hoy).mean())
    print(f"\n5.1 En 400 000 {['eneros','febreros','marzos','abriles','mayos','junios','julios','agostos','setiembres','octubres','noviembres','diciembres'][mes_ult]} "
          f"del modelo estacionario: P(T >= {T_hoy}) = {f_all * 100:.3f} % (uno cada {1 / max(f_all, 1e-9):.0f} años); "
          f"entre los que tienen T >= 1.8: {f_18 * 100:.1f} % (la página dice {ci['frac_modelo_sobre_T'] * 100:.1f} %)")
    for k in (1.0, mod["escala_ruido"]["1.5"], mod["escala_ruido"]["2.0"]):
        Tk, _ = banco_estados(modificar(p, "s", k), mes_fin=mes_ult, n=200000, seed=2029)
        print(f"    con k={k:.3f}: P(T >= {T_hoy}) = {(Tk >= T_hoy).mean() * 100:.3f} %")
    r["extremo"] = {"p_T_mayor": f_all, "periodo_retorno": 1 / max(f_all, 1e-9), "frac_entre_fuertes": f_18}
    # h: ¿cuánto pesa lo que no se observa?
    hv = h_vecinos(Tb, hb, np.full(5000, T_hoy), g)
    cerca = np.abs(Tb - T_hoy) < 0.15
    print(f"    estados del modelo con |T - {T_hoy}| < 0.15: {cerca.sum()}; su h: media {hb[cerca].mean():.2f}, sd {hb[cerca].std():.2f}; "
          f"h de la página: media {est[:, 1].mean():.2f}, sd {est[:, 1].std():.2f}; KS p = {stats.ks_2samp(est[:, 1], hb[cerca]).pvalue:.3f}")
    r["h"] = {"n_vecinos": int(cerca.sum()), "h_vecinos": [float(hb[cerca].mean()), float(hb[cerca].std())],
              "h_pagina": [float(est[:, 1].mean()), float(est[:, 1].std())]}

    # ---------- 5.2 #ahora: pico y fecha de término, sensibilidad
    print("\n5.2 Lo que muestra #ahora (pico = max(simulado, observado); fin = primer mes con media trimestral < 0.5):")
    i = np.arange(N) % len(est)
    casos = {
        "página (300 estados), k=1": (est[i, 0], est[i, 1], 1.0),
        f"página, k={mod['escala_ruido']['1.5']} (escenario por defecto)": (est[i, 0], est[i, 1], mod["escala_ruido"]["1.5"]),
        "T de la página, h de vecinos del modelo": (est[i, 0], h_vecinos(Tb, hb, est[i, 0], g), 1.0),
        "T de la página, h = 0": (est[i, 0], np.zeros(N), 1.0),
        "T de la página, h cuartil bajo": (est[i, 0], np.full(N, np.percentile(est[:, 1], 25)), 1.0),
        "T de la página, h cuartil alto": (est[i, 0], np.full(N, np.percentile(est[:, 1], 75)), 1.0),
        "T = ONI ASO (2.46), h vecinos": (np.full(N, 2.46), h_vecinos(Tb, hb, np.full(N, 2.46), g), 1.0, 2.46),
        "T = 2.8, h vecinos": (np.full(N, 2.8), h_vecinos(Tb, hb, np.full(N, 2.8), g), 1.0, 2.8),
    }
    filas = []
    for nombre, caso in casos.items():
        T0, h0, k = caso[:3]
        po = caso[3] if len(caso) > 3 else OBS_PICO
        c = curso(p, T0, h0, 4242, k=k, mes0=MES0_F, t0=t0, pico_obs=po)
        d = c["detecta"]
        pk = np.percentile(c["pico"][d], [10, 50, 90])
        fn = np.percentile(c["fin"][d], [10, 50, 90])
        fn_all = np.percentile(c["fin"], [10, 50, 90])
        filas.append([nombre, f"{1 - d.mean():.1%}", "{:.2f} / {:.2f} / {:.2f}".format(*pk), float((c["pico"][d] > po + 0.05).mean()),
                      " / ".join(fechaM(v) for v in fn), " / ".join(fechaM(v) for v in fn_all)])
        r[f"ahora|{nombre}"] = {"no_detectado": float(1 - d.mean()), "pico": pk.tolist(), "fin": fn.tolist(), "fin_sin_filtro": fn_all.tolist(),
                                "p_supera_obs": float((c["pico"][d] > po + 0.05).mean())}
    tabla(["arranque", "futuros descartados (<5 meses)", "pico p10/p50/p90", "P(pico sube >0.05)", "fin p10/p50/p90 (como la página)",
           "fin sin descartar"], filas)
    print(f"    observado hasta ahora: pico {OBS_PICO} (trimestre provisional de 2 meses).")

    # ---------- 5.3 hindcast: ¿acierta el modelo el término de Niños pasados arrancando en noviembre?
    print("\n5.3 Retroprueba: arrancar en noviembre de cada Niño >= 1.0 de 1950-2025 (mismo método, k=1) y comparar con lo ocurrido")
    m34 = O.anomalia_movil(n34)
    idx = O.media3(m34)
    eo = ev_obs(idx, a0, 1950, 2026)
    filas, pit_fin, pit_pk, cub_fin, cub_pk, cub_fin_all, pit_fin_all = [], [], [], [], [], [], []
    ev_full = eventos2d(idx[None, :])
    for t, pico in zip(eo["t"], eo["pico"]):
        if pico < 1.0:
            continue
        kk = int(round((t - a0) * 12))
        j = [q for q in range(len(ev_full["k"])) if ev_full["k"][q] == kk][0]
        ini, L = ev_full["ini"][j], ev_full["meses"][j]
        y = a0 + kk // 12 if kk % 12 >= 6 else a0 + kk // 12 - 1
        nov = (y - a0) * 12 + mes_ult
        if not (ini <= nov < ini + L - 1) or idx[nov] < 0.5:
            continue
        pico_hasta = max(np.max(idx[ini:nov]) if nov > ini else -np.inf, (m34[nov - 1] + m34[nov]) / 2)
        T0 = np.full(4000, m34[nov]) + g.normal(0, 0.08, 4000)
        h0 = h_vecinos(Tb, hb, T0, g)
        c = curso(p, T0, h0, 77 + kk, mes0=(mes_ult + 1) % 12, t0=y + (mes_ult + 1) / 12, pico_obs=pico_hasta)
        d = c["detecta"]
        fin_obs = a0 + (ini + L) / 12
        f10, f50, f90 = np.percentile(c["fin"][d], [10, 50, 90])
        p10, p50, p90 = np.percentile(c["pico"][d], [10, 50, 90])
        pf, pp = rango(fin_obs, c["fin"][d]), rango(pico, c["pico"][d])
        a10, a50, a90 = np.percentile(c["fin"], [10, 50, 90])
        pit_fin.append(pf); pit_pk.append(pp)
        cub_fin.append(f10 <= fin_obs <= f90); cub_pk.append(p10 <= pico <= p90)
        cub_fin_all.append(a10 <= fin_obs <= a90); pit_fin_all.append(rango(fin_obs, c["fin"]))
        filas.append([f"{y}-{(y + 1) % 100:02d}", float(m34[nov]), float(pico_hasta), float(pico), f"{p10:.2f}–{p90:.2f}", fechaM(fin_obs),
                      f"{fechaM(f10)} – {fechaM(f90)}", f"{fechaM(f50)}", pf, f"{1 - d.mean():.0%}", f"{fechaM(a10)} – {fechaM(a90)}",
                      f"{fechaM(a50)}", pit_fin_all[-1]])
    tabla(["evento", "T nov", "pico hasta nov", "pico final obs", "pico modelo 10-90", "fin obs", "fin modelo 10-90", "fin mediana",
           "rango obs en fin", "descartados", "sin filtro: fin 10-90", "mediana", "rango obs"], filas)
    print(f"    cobertura del intervalo 10-90 (esperado 80 %): fin {np.mean(cub_fin):.0%} ({sum(cub_fin)}/{len(cub_fin)}); "
          f"pico {np.mean(cub_pk):.0%} ({sum(cub_pk)}/{len(cub_pk)}); rango medio del fin observado {np.mean(pit_fin):.2f} "
          f"(0.5 = sin sesgo; < 0.5 = el modelo prolonga los eventos más que la realidad)")
    print(f"    sin el filtro de 5 meses: cobertura del fin {np.mean(cub_fin_all):.0%} ({sum(cub_fin_all)}/{len(cub_fin_all)}), rango medio {np.mean(pit_fin_all):.2f}")
    r["retro"] = {"tabla": filas, "cobertura_fin": float(np.mean(cub_fin)), "cobertura_pico": float(np.mean(cub_pk)),
                  "pit_fin_medio": float(np.mean(pit_fin)), "pit_pico_medio": float(np.mean(pit_pk)), "n": len(filas),
                  "cobertura_fin_sin_filtro": float(np.mean(cub_fin_all)), "pit_fin_sin_filtro": float(np.mean(pit_fin_all))}

    # ---------- 5.4 cifras de largo plazo: ¿pesa el arranque?
    print("\n5.4 Cifras de largo plazo de la página según el arranque (k=1, 20 000 futuros):")
    Ts, hs = banco_mes(p, mes_ult, n=N, seed=2030)
    arr = {"página (300 estados)": dict(estados=est), "estacionario (noviembre cualquiera)": dict(T0=Ts, h0=hs),
           "desde cero (T=h=0)": dict(T0=np.zeros(N), h0=np.zeros(N))}
    res = {}
    for nombre, kw in arr.items():
        _, ev = futuros(p, kw.get("estados"), N, 4242, kw.get("T0"), kw.get("h0"))
        res[nombre] = stats_futuro(ev, N)
    filas = []
    for nombre, s in res.items():
        filas.append([nombre, s["media_F_2046"], s["p_0F_2046"], "{:.0f}/{:.0f}/{:.0f}".format(*s["q_F_2046"]), s["pMF46"], s["cadaF"], s["cadaMF"],
                      s["p50_js"], s["p50_con2026"], s["p50_solo_nuevos"], s["p100_js"], s["enRec_js"]])
        r[f"largo|{nombre}"] = {k: v for k, v in s.items() if k != "_vec"}
    tabla(["arranque", "fuertes+ 2027-2046 (media)", "P(ninguno)", "p10/med/p90", "P(muy fuerte <2047)", "cadaF", "cadaMF",
           "golpe<2050 (js)", "golpe<2050 (2026 siempre)", "golpe<2050 (solo nuevos)", "golpe<2100 (js)", "tiempo reconstr."], filas)
    a = res["página (300 estados)"]["riesgo_anual"]
    b = res["estacionario (noviembre cualquiera)"]["riesgo_anual"]
    tabla(["año"] + [str(y) for y in range(2027, 2037)], [["desde 2026"] + [f"{v * 100:.1f}" for v in a[:10]],
                                                       ["estacionario"] + [f"{v * 100:.1f}" for v in b[:10]]])
    r["riesgo_razon_5a"] = sum(a[:5]) / sum(b[:5])
    em = error_mc(res["página (300 estados)"]["_vec"])
    print(f"\n    Error Monte Carlo de las cifras de la página por usar N=400 corridas (sd entre {em['replicas']} réplicas): "
          + ", ".join(f"{k}: ±{v:.3f}" for k, v in em.items() if k != "replicas"))
    r["error_mc_400"] = em

    # ---------- 5.5 la cola: tarjeta "Tan fuerte como 2026 (+3 °C): uno cada N años"
    print("\n5.5 Cola del modelo: picos >= 3.0 °C (tarjeta 'Tan fuerte como 2026') y varianza de noviembre")
    filas = []
    for k in (1.0, mod["escala_ruido"]["1.5"], mod["escala_ruido"]["2.0"], 1.4):
        x = media3(sim(modificar(p, "s", k), 1200, 1000, 515, quemar=240))  # 100 000 años
        e = eventos2d(x)
        n3 = int((e["pico"] >= 3.0).sum())
        lo, hi = garwood(n3)
        sdn = x[:, 10::12].std()
        filas.append([k, n3, 100000 / max(n3, 1), f"{100000 / max(hi, 1e-9):.0f} – {100000 / max(lo, 1e-9):.0f}", float(sdn)])
        r[f"cola|{k}"] = {"n": n3, "cada": 100000 / max(n3, 1), "sd_nov": float(sdn)}
    tabla(["k", "picos >= 3.0 en 100 000 años", "uno cada (años)", "IC 95 % Monte Carlo", "sd de noviembre (°C)"], filas)
    xo = O.media3(O.anomalia_movil(n34))
    sdn_o = xo[(1950 - a0) * 12 + 10:(2026 - a0) * 12:12].std()
    lo, hi = garwood(1)
    print(f"    observado 1950-2025: sd de noviembre {sdn_o:.2f} °C (el modelo la subestima: no reproduce el bloqueo estacional, prueba 2). "
          f"Observado 1870-2026: 1 pico >= 3.0 (2026, solo con OISST; 0 con el ONI oficial) en 157 años -> 'uno cada' 95 %: "
          f"{157 / hi:.0f} – {157 / lo:.0f} años.")
    r["cola|obs"] = {"sd_nov": float(sdn_o), "ic_cada": [157 / hi, 157 / lo]}
    RES["p5"] = r


def fechaM(t):
    """Año decimal -> 'mmm aaaa' con la misma convención que fechaL de app.js."""
    M = "ene feb mar abr may jun jul ago set oct nov dic".split()
    return f"{M[int(round((t % 1) * 12)) % 12]} {int(np.floor(t + 1e-6))}"


# ------------------------------------------------------------------ PRUEBA 6
ESTACIONES = ["DJF", "JFM", "FMA", "MAM", "AMJ", "MJJ", "JJA", "JAS", "ASO", "SON", "OND", "NDJ"]


def leer_oni():
    """ONI oficial (NOAA CPC) como serie mensual desde enero de 1950 (trimestre centrado en el mes)."""
    v = []
    for ln in (O.RAW / "oni.ascii.txt").read_text().splitlines()[1:]:
        s, y, _, an = ln.split()
        assert ESTACIONES.index(s) == len(v) % 12 and int(y) == 1950 + len(v) // 12
        v.append(float(an))
    return np.array(v)


def cat(v):
    return "muy fuerte" if v >= 2 else "fuerte" if v >= 1.5 else "moderado" if v >= 1 else "débil"


def prueba6(mod, p, a0, n34):
    titulo("PRUEBA 6 · Errores de código y de método; catálogo propio frente al ONI oficial")
    r = {}
    idx = indice(n34)
    obs = json.loads((DATOS / "observado.json").read_text())

    # 6.1 el detector vectorizado reproduce el catálogo publicado y calibrar.tasas
    e = ev_obs(idx, a0, 1870, 2027)
    pub = [x for x in obs["eventos34"] if not x["en_curso"]]
    igual = len(pub) == len(e["t"]) and all(abs(x["pico_t"] - t) < 0.01 and abs(x["pico"] - v) < 0.006 and x["meses"] == m
                                            for x, t, v, m in zip(pub, e["t"], e["pico"], e["meses"]))
    print(f"6.1 catálogo recalculado == observado.json (eventos cerrados): {igual} ({len(pub)} eventos)")
    import calibrar as C
    T = C.simular(p, 1200, C.RNG(50, 7))
    T2 = sim(p, 1200, 50, 7)
    t1 = C.tasas(T)
    t2 = cuentas(eventos2d(media3(T2)), 50).sum(0) / 5000 * 100
    print(f"    sim() == calibrar.simular bit a bit: {np.array_equal(T, T2)}; tasas iguales: {np.allclose(t1, t2)}")
    r["repro_catalogo"] = bool(igual)
    r["repro_sim"] = bool(np.array_equal(T, T2) and np.allclose(t1, t2))

    # 6.2 inconsistencias de conteo
    e50 = ev_obs(idx, a0, 1950, 2026)
    print("\n6.2 Conteos 1950-2025 (eventos cerrados): >=0.5: {}, >=1.0: {}, >=1.5: {}, >=2.0: {}".format(*[(e50["pico"] >= u).sum() for u in UMB]))
    cal = [sum(1 for x in obs["eventos34"] if 1950 <= x["pico_t"] < 2026 and x["pico"] >= u) for u in UMB]
    print(f"    calibrar.py cuenta (pico redondeado a 2 decimales): {cal}")
    borde = [(x["pico_t"], x["pico"], x["cat"]) for x in obs["eventos34"] if x["pico"] in (0.5, 1.0, 1.5, 2.0)]
    print(f"    eventos cuyo pico redondeado cae justo en un umbral (pico_t, pico, categoría asignada): {borde}")
    Tp = a0 + len(n34) / 12 - 1950
    print(f"    'cada {Tp / (cal[2] + 1):.1f} / {Tp / (cal[3] + 1):.1f} años' de la página = {Tp:.2f}/{cal[2] + 1} y /{cal[3] + 1} (incluye 2026, aún abierto); "
          f"el modelo se calibró con {cal[2]} y {cal[3]} en 76 años (76/{cal[2]} = {76 / cal[2]:.1f}, 76/{cal[3]} = {76 / cal[3]:.1f}) y da "
          f"{100 / mod['modelo_100k_anios']['por_siglo'][2]:.1f} y {100 / mod['modelo_100k_anios']['por_siglo'][3]:.1f}")
    r["conteos"] = {"real": [int((e50["pico"] >= u).sum()) for u in UMB], "calibrar": cal, "borde": borde}

    # 6.3 arranque sin calentamiento del integrador en calibrar.py
    xa = media3(sim(p, 1200, 4000, 66))
    xb = media3(sim(p, 1200, 4000, 66, quemar=240))
    ta = cuentas(eventos2d(xa), 4000).sum(0) / 4000
    tb = cuentas(eventos2d(xb), 4000).sum(0) / 4000
    print(f"\n6.3 calibrar.py arranca cada siglo en T=h=0 sin calentamiento: tasas/siglo {np.round(ta, 2).tolist()} vs con 20 años de "
          f"calentamiento {np.round(tb, 2).tolist()} (sd {xa.std():.3f} vs {xb.std():.3f})")
    r["sin_quemar"] = {"sin": ta.tolist(), "con": tb.tolist()}

    # 6.4 bordes de la climatología móvil: emulación en tiempo real
    print("\n6.4 Borde de la climatología móvil (en los últimos 15 años la ventana no está centrada: 1996-2026 fija).")
    print("    Emulación: ¿qué pico habría tenido cada evento si la serie terminara 1 año después de su pico?")
    filas, difs = [], []
    for t, v in zip(e50["t"], e50["pico"]):
        if v < 1.0 or t > 2011:
            continue
        fin = int((np.floor(t) + 2 - a0) * 12)
        i2 = O.media3(O.anomalia_movil(n34[:fin]))
        k = int(round((t - a0) * 12))
        v2 = np.nanmax(i2[k - 6:k + 7])
        difs.append(v2 - v)
        filas.append([f"{t:.1f}", float(v), cat(v), float(v2), cat(v2), float(v2 - v)])
    tabla(["pico", "centrada (definitiva)", "cat.", "en tiempo real (ventana final)", "cat.", "diferencia"], filas)
    difs = np.array(difs)
    cambian = sum(1 for f in filas if f[2] != f[4])
    print(f"    sesgo medio del borde: {difs.mean():+.2f} °C (sd {difs.std():.2f}, rango {difs.min():+.2f} a {difs.max():+.2f}); "
          f"{cambian} de {len(filas)} eventos cambian de categoría")
    print("    -> los eventos de 2012-2026 (2015: 2.64, 2023: 1.92, 2026: 2.19) están medidos con la vara 'de borde' y se revisarán a la baja "
          "o al alza cuando existan los años posteriores.")
    r["borde_clim"] = {"sesgo": float(difs.mean()), "sd": float(difs.std()), "min": float(difs.min()), "max": float(difs.max()),
                       "cambian": cambian, "n": len(filas), "tabla": filas}
    # tendencia de la base en los últimos 30 años como estimación directa del sesgo esperado
    crudo = n34[: (len(n34) // 12) * 12].reshape(-1, 12).mean(1)
    an = a0 + np.arange(len(crudo))
    for y0 in (1950, 1980):
        sel = (an >= y0) & (an <= 2025)
        pend = np.polyfit(an[sel], crudo[sel], 1)[0] * 10
        print(f"    tendencia lineal de la anomalía original (base fija) {y0}-2025: {pend:+.3f} °C/década -> desfase esperado de una ventana "
              f"centrada 15 años atrás: {pend * 1.5:+.2f} °C")
        r[f"tendencia|{y0}"] = float(pend)

    # 6.5 comparación con el ONI oficial
    oni = leer_oni()
    mio = idx[(1950 - a0) * 12:]
    m = min(len(oni), len(mio))
    ok = ~np.isnan(mio[:m])
    d = mio[:m][ok] - oni[:m][ok]
    print(f"\n6.5 Índice propio (HadISST, clim. móvil 31 a) menos ONI oficial (ERSSTv5, bases de 30 a cada 5 a), {ok.sum()} trimestres 1950-2026:")
    print(f"    correlación {np.corrcoef(mio[:m][ok], oni[:m][ok])[0, 1]:.3f}; diferencia media {d.mean():+.3f}; RMS {np.sqrt((d ** 2).mean()):.3f}; "
          f"máx |dif| {np.abs(d).max():.2f}; sd propio {mio[:m][ok].std():.3f} vs ONI {oni[:m][ok].std():.3f}")
    alto = oni[:m][ok] >= 1.0
    print(f"    cuando ONI >= 1.0: diferencia media {d[alto].mean():+.3f} (n={alto.sum()}); cuando ONI <= -1.0: {d[oni[:m][ok] <= -1.0].mean():+.3f}")
    pend = np.polyfit(oni[:m][ok], mio[:m][ok], 1)
    print(f"    regresión propio = {pend[0]:.3f}·ONI {pend[1]:+.3f} (pendiente ~1: no hay amortiguamiento sistemático de los extremos)")
    r["oni_serie"] = {"corr": float(np.corrcoef(mio[:m][ok], oni[:m][ok])[0, 1]), "media": float(d.mean()), "rms": float(np.sqrt((d ** 2).mean())),
                      "max": float(np.abs(d).max()), "dif_calidos": float(d[alto].mean()), "pendiente": float(pend[0])}
    eo = eventos2d(np.round(oni, 1)[None, :])  # regla oficial: ONI redondeado a 0.1
    eo2 = eventos2d(oni[None, :])
    em = eventos2d(mio[None, :])
    to, tm = 1950 + eo["k"] / 12, 1950 + em["k"] / 12
    filas, usados = [], set()
    cambios = 0
    for t, v, L, ini in zip(to, eo["pico"], eo["meses"], eo["ini"]):
        # empareja por solapamiento de los intervalos
        j = [i for i in range(len(tm)) if em["ini"][i] < ini + L and ini < em["ini"][i] + em["meses"][i]]
        if j:
            jj = max(j, key=lambda i: em["pico"][i])
            usados.update(j)
            dif = em["pico"][jj] - v
            c1, c2 = cat(v), cat(em["pico"][jj])
            cambios += c1 != c2
            filas.append([f"{t:.2f}", float(v), c1, int(L), f"{tm[jj]:.2f}", float(em["pico"][jj]), c2, int(em["meses"][jj]), float(dif),
                          "" if c1 == c2 else "CAMBIA" + (" (+%d ev.)" % (len(j) - 1) if len(j) > 1 else "")])
        else:
            filas.append([f"{t:.2f}", float(v), cat(v), int(L), "—", "—", "sin evento", "—", "—", "FALTA en catálogo propio"])
    for i in range(len(tm)):
        if i not in usados:
            filas.append(["—", "—", "sin evento", "—", f"{tm[i]:.2f}", float(em["pico"][i]), cat(em["pico"][i]), int(em["meses"][i]), "—", "SOBRA (no está en ONI)"])
    print("    Evento por evento (El Niño; ONI con la regla oficial, redondeado a 0.1 °C; el de 2026 sigue abierto y en el índice propio aún no cumple 5 meses):")
    tabla(["pico ONI", "ONI", "cat. ONI", "meses", "pico propio", "propio", "cat. propia", "meses", "dif.", "nota"], filas)
    co = [int((eo["pico"] >= u).sum()) for u in UMB]
    co2 = [int((eo2["pico"] >= u).sum()) for u in UMB]
    cm = [int((em["pico"] >= u).sum()) for u in UMB]
    print(f"    conteos 1950-2026 (cerrados) >=0.5/1.0/1.5/2.0: ONI oficial {co} (sin redondear {co2}); catálogo propio {cm}")
    print(f"    eventos emparejados que cambian de categoría: {cambios}")
    r["oni_eventos"] = {"tabla": filas, "conteo_oni": co, "conteo_oni_sin_redondeo": co2, "conteo_propio": cm, "cambian": int(cambios)}
    # La Niña también
    eon = eventos2d(np.round(oni, 1)[None, :], signo=-1)
    emn = eventos2d(mio[None, :], signo=-1)
    print(f"    La Niña <= -0.5/-1.0/-1.5/-2.0: ONI {[int((eon['pico'] <= -u).sum()) for u in UMB]}; propio {[int((emn['pico'] <= -u).sum()) for u in UMB]}")
    r["oni_nina"] = {"oni": [int((eon['pico'] <= -u).sum()) for u in UMB], "propio": [int((emn['pico'] <= -u).sum()) for u in UMB]}
    # último valor
    print(f"    último trimestre disponible: ONI {oni[-1]:.2f} ({ESTACIONES[(len(oni) - 1) % 12]} {1950 + (len(oni) - 1) // 12}); "
          f"propio {np.nanmax(mio[-4:]):.2f} (último trimestre con dato)")

    # 6.7 empalme HadISST + NOAA CPC (OISST) del final de 2026: ¿cuánto depende el "récord" del conjunto de datos?
    print("\n6.7 Empalme del final de la serie (HadISST hasta {} + OISST de NOAA CPC con corrección de media en 24 meses):".format(
        obs["extension"]["hadisst_hasta"]))
    a0h, had = O.leer_psl("nino34.long.anom.data")
    cpc, ers = {}, {}
    for ln in (O.RAW / "sstoi.indices").read_text().splitlines()[1:]:
        q = ln.split()
        cpc[(int(q[0]), int(q[1]))] = float(q[9])
    for ln in (O.RAW / "ersst5.nino.mth.91-20.ascii").read_text().splitlines()[1:]:
        q = ln.split()
        ers[(int(q[0]), int(q[1]))] = float(q[9])
    Hh, Cc, Ee = [], [], []
    for i, v in enumerate(had):
        kk = (a0h + i // 12, i % 12 + 1)
        if kk in cpc and kk in ers and not np.isnan(v):
            Hh.append(v); Cc.append(cpc[kk]); Ee.append(ers[kk])
    Hh, Cc, Ee = map(np.array, (Hh, Cc, Ee))
    filas = []
    for etiqueta, sel in (("todos los meses comunes", np.ones(len(Hh), bool)), ("OISST >= 1.5", Cc >= 1.5), ("OISST >= 2.0", Cc >= 2.0),
                          ("2026 (ene-jun)", np.arange(len(Hh)) >= len(Hh) - 6)):
        filas.append([etiqueta, int(sel.sum()), float((Hh - Cc)[sel].mean()), float((Ee - Cc)[sel].mean()), float((Hh - Ee)[sel].mean()),
                      float(np.abs(Hh - Cc)[sel].max())])
    tabla(["meses", "n", "HadISST − OISST", "ERSST − OISST", "HadISST − ERSST", "máx |Had − OISST|"], filas)
    ult = [(y, m) for (y, m) in ((2026, 7), (2026, 8), (2026, 9), (2026, 10))]
    print("    2026 jul-oct, anomalía mensual (base de cada producto): " + "; ".join(
        f"{y}-{m:02d} Had {had[(y - a0h) * 12 + m - 1] if (y - a0h) * 12 + m - 1 < len(had) else float('nan'):.2f} / OISST {cpc.get((y, m), float('nan')):.2f}"
        for y, m in ult))
    print(f"    ONI oficial (ERSSTv5) ASO 2026 = {oni[-1]:.2f}; el índice propio para el mismo trimestre = {idx[(2026 - a0) * 12 + 8]:.2f}; "
          f"el 'hoy' de la página (oct-nov, 2 meses) = {OBS_PICO}. Récord ONI previo: 2.6 (OND/NDJ 2015).")
    r["empalme"] = {"filas": filas, "oni_aso2026": float(oni[-1]), "propio_aso2026": float(idx[(2026 - a0) * 12 + 8])}

    # 6.6 paridad JS / Python
    js = paridad_js(p)
    if js:
        x = media3(sim(p, 40000 * 12, 1, 77))
        ev = eventos2d(x)
        tp = cuentas(ev, 1).sum(0) / 40000 * 100
        print(f"\n6.6 modelo.js (40 000 años, como esperasLargas): sd {js['sd']:.3f}, asim {js['asim']:.3f}, eventos/siglo {np.round(js['por_siglo'], 2).tolist()}")
        print(f"    Python misma longitud (otra secuencia aleatoria): sd {x.std():.3f}, asim {stats.skew(x.ravel()):.3f}, eventos/siglo {np.round(tp, 2).tolist()}")
        print("    Cifras que muestra la página (N=400, semilla fija), por escenario:")
        tabla(["escenario", "k", "fuerte+ cada", "muy fuerte cada", "fuertes a 2046 (med, p10-p90)", "P(MF<2047)", "golpe<2050", "golpe<2100", "tiempo reconstr.",
               "espera mediana", "espera p10"],
              [[e["nombre"], e["k"], e["cadaF"], e["cadaMF"], f"{e['med46']} ({e['p10']}-{e['p90']})", e["pMF46"], e["p50"], e["p100"], e["enRec"], e["med"], e["p10w"]]
               for e in js["escenarios"]])
        print("    #ahora en la página (N=400): pico p10/p50/p90 y fin p10/p50/p90, futuros donde se detecta el evento abierto")
        tabla(["escenario", "pico", "fin", "n detectados / 400"],
              [[e["nombre"], " / ".join(f"{v:.2f}" for v in e["ahora"]["pico"]), " / ".join(fechaM(v) for v in e["ahora"]["fin"]), e["ahora"]["n"]]
               for e in js["escenarios"]])
        r["js"] = js
    RES["p6"] = r


JS_PRUEBA = r"""
import { crearRng, simular, media3, eventos, mediana } from "@@MODELO@@";
import { readFileSync } from "fs";
const mod = JSON.parse(readFileSync("@@DATOS@@", "utf8"));
const P = mod.parametros, T0F = mod.inicio_futuro.anio + mod.inicio_futuro.mes / 12;
const FIN = 2101, MESES = Math.round((FIN - T0F) * 12), N = 400, ANIOS_F = FIN - 2027;
function futuros(k) { const rng = crearRng(20261130), ini = mod.estados_iniciales, c = [];
  for (let i = 0; i < N; i++) { const [T0, h0] = ini[i % ini.length]; const x = media3(simular(P, k, MESES, mod.inicio_futuro.mes, T0, h0, rng)); c.push({ x, ev: eventos(x, T0F) }); } return c; }
function largas(k) { const A = 40000, x = media3(simular(P, k, A * 12, 0, 0, 0, crearRng(77))); const g = []; let ant = null;
  for (const e of eventos(x, 0)) if (e.pico >= 1.5) { if (ant !== null) g.push(e.pico_t - ant); ant = e.pico_t; } return { g, x }; }
function resumen(c) { let nF = 0, nMF = 0, conMF46 = 0; const h = [];
  for (const { ev } of c) { const nu = ev.filter((e) => !e.abierto); nF += nu.filter((e) => e.pico >= 1.5).length; nMF += nu.filter((e) => e.pico >= 2).length;
    h.push(nu.filter((e) => e.pico >= 1.5 && e.pico_t < 2047).length); if (nu.some((e) => e.pico >= 2 && e.pico_t < 2047)) conMF46++; }
  h.sort((a, b) => a - b);
  return { cadaF: (N * ANIOS_F) / nF, cadaMF: (N * ANIOS_F) / nMF, pMF46: conMF46 / N, med46: h[N >> 1], p10: h[Math.floor(N * 0.1)], p90: h[Math.floor(N * 0.9)] }; }
function recup(c, R) { let g50 = 0, g100 = 0, enRec = 0;
  for (const { ev } of c) { const t = ev.filter((e) => e.pico >= 1.5).map((e) => e.pico_t); let a50 = false, a100 = false, cub = 0, fp = 2027;
    for (let i = 0; i < t.length; i++) { if (i > 0 && t[i] - t[i - 1] < R) { a100 = true; if (t[i] < 2051) a50 = true; }
      const ini = Math.max(t[i], fp), fin = Math.min(t[i] + R, FIN); if (fin > ini) { cub += fin - ini; fp = fin; } }
    g50 += a50; g100 += a100; enRec += cub / ANIOS_F; }
  return { p50: g50 / N, p100: g100 / N, enRec: enRec / N }; }
const obs = JSON.parse(readFileSync("@@OBS@@", "utf8"));
const TEND = (() => { const pts = obs.sd30.filter(([a]) => a >= 1945), n = pts.length;
  const mx = pts.reduce((s, p) => s + p[0], 0) / n, my = pts.reduce((s, p) => s + p[1], 0) / n;
  const pend = pts.reduce((s, p) => s + (p[0] - mx) * (p[1] - my), 0) / pts.reduce((s, p) => s + (p[0] - mx) ** 2, 0);
  const sd0 = mod.modelo_100k_anios.sd, sdEn = (a) => my + pend * (a - mx), kEn = (a) => Math.max(0.5, 1 + (sdEn(a) / sd0 - 1) / 0.65);
  const f = (m) => kEn(T0F + m / 12); f.id = "tend"; return f; })();
function enCurso(c) { const o = obs.eventos34.find((e) => e.en_curso), v = c.map((f) => f.ev.find((e) => e.abierto)).filter(Boolean);
  const pico = v.map((e) => Math.max(e.pico, o ? o.pico : 0)).sort((a, b) => a - b), fin = v.map((e) => e.fin).sort((a, b) => a - b), q = (w, p) => w[Math.floor(w.length * p)];
  return { n: v.length, pico: [q(pico, 0.1), q(pico, 0.5), q(pico, 0.9)], fin: [q(fin, 0.1), q(fin, 0.5), q(fin, 0.9)] }; }
const esc = [["Menos variable", 0.88], ["Promedio 1950-2025", 1], ["Últimas décadas", mod.escala_ruido["1.5"]], ["Si sigue subiendo", mod.escala_ruido["2.0"]],
             ["Si la tendencia sigue", TEND], ["Prueba de estrés", 1.4]];
const out = { escenarios: [] };
for (const [nombre, k] of esc) { const c = futuros(k), fn = typeof k === "function";
  let g; if (fn) { g = []; for (const { ev } of c) { let ant = null; for (const e of ev) if (e.pico >= 1.5 && !e.abierto) { if (ant !== null) g.push(e.pico_t - ant); ant = e.pico_t; } } }
  else g = largas(k).g;
  const s = [...g].sort((a, b) => a - b);
  out.escenarios.push({ nombre, k: fn ? "k(t)" : k, ...resumen(c), ...recup(c, 5), med: mediana(g), p10w: s[Math.floor(s.length * 0.1)], ahora: enCurso(c) }); }
const { x } = largas(1); let m = 0, v = 0, s3 = 0; for (const t of x) m += t; m /= x.length; for (const t of x) { v += (t - m) ** 2; s3 += (t - m) ** 3; }
v /= x.length; out.sd = Math.sqrt(v); out.asim = s3 / x.length / v ** 1.5;
const ev = eventos(x, 0); out.por_siglo = [0.5, 1, 1.5, 2].map((u) => ev.filter((e) => e.pico >= u).length / 400);
console.log(JSON.stringify(out));
"""


def paridad_js(p):
    """Ejecuta site/js/modelo.js con node (si existe) replicando resumen()/recuperacion() de app.js."""
    try:
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "paridad.mjs"
            f.write_text(JS_PRUEBA.replace("@@MODELO@@", (RAIZ / "site/js/modelo.js").as_uri()).replace("@@DATOS@@", str(DATOS / "modelo.json")).replace("@@OBS@@", str(DATOS / "observado.json")))
            sal = subprocess.run(["node", str(f)], capture_output=True, text=True, timeout=300)
            if sal.returncode != 0:
                print("\n6.6 node falló:", sal.stderr[:300])
                return None
            return json.loads(sal.stdout)
    except (FileNotFoundError, subprocess.TimeoutExpired) as e:
        print("\n6.6 node no disponible:", e)
        return None


# ------------------------------------------------------------------ main
def a_json(o):
    if isinstance(o, dict):
        return {str(k): a_json(v) for k, v in o.items() if not str(k).startswith("_")}
    if isinstance(o, (list, tuple)):
        return [a_json(v) for v in o]
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (np.floating, np.integer, np.bool_)):
        return o.item()
    return o


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pruebas", default="1,2,3,4,5,6")
    ap.add_argument("--procesos", type=int, default=7)
    ap.add_argument("--rapido", action="store_true", help="menos arranques aleatorios en la prueba 3")
    ap.add_argument("--json", default=None, help="ruta donde volcar todos los resultados")
    a = ap.parse_args()
    np.set_printoptions(suppress=True, linewidth=200)
    mod, p, a0, n34 = cargar()
    print("parámetros publicados:", dict(zip(NOM, p.tolist())))
    t0 = time.time()
    for n in a.pruebas.split(","):
        t1 = time.time()
        f = globals()[f"prueba{n.strip()}"]
        if n.strip() == "3":
            f(mod, p, a0, n34, a.procesos, a.rapido)
        elif n.strip() == "4":
            f(mod, p, a0, n34, a.procesos)
        else:
            f(mod, p, a0, n34)
        print(f"\n[prueba {n.strip()}: {time.time() - t1:.0f} s]", flush=True)
    print(f"\n[total: {time.time() - t0:.0f} s]")
    if a.json:
        Path(a.json).write_text(json.dumps(a_json(RES), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
