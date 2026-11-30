"""Paso 1: series observadas y catálogo de eventos El Niño (1870-2026).

Fuente: HadISST vía NOAA PSL (Niño 3.4 y Niño 1+2, anomalías mensuales).
Para no confundir calentamiento global con El Niño, la anomalía se recalcula
contra una climatología móvil de 31 años centrada (como hace la NOAA al
actualizar su base cada 5 años). Así un evento de 1900 y uno de 2023 se miden
con la misma vara.

Salida: site/data/observado.json
"""
import json
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
RAW = RAIZ / "data" / "raw"
OUT = RAIZ / "site" / "data"


def leer_psl(nombre):
    lineas = (RAW / nombre).read_text().splitlines()
    a0, a1 = map(int, lineas[0].split())
    filas = []
    for ln in lineas[1:]:
        p = ln.split()
        if len(p) == 13 and p[0].isdigit() and a0 <= int(p[0]) <= a1:
            filas.append([float(x) for x in p[1:]])
    serie = np.array(filas).ravel()
    serie[serie < -90] = np.nan
    ultimo = int(np.max(np.where(~np.isnan(serie))))
    return a0, serie[: ultimo + 1]


def anomalia_movil(serie, ventana=31):
    """Re-ancla la anomalía a una climatología móvil de `ventana` años por mes."""
    n_anios = int(np.ceil(len(serie) / 12))
    m = np.full(n_anios * 12, np.nan)
    m[: len(serie)] = serie
    m = m.reshape(n_anios, 12)
    base = np.empty_like(m)
    h = ventana // 2
    for i in range(n_anios):
        lo, hi = max(0, i - h), min(n_anios, i + h + 1)
        if hi - lo < ventana:  # bordes: ventana fija completa
            lo, hi = (0, ventana) if i < h else (n_anios - ventana, n_anios)
        base[i] = np.nanmean(m[lo:hi], axis=0)
    return (m - base).ravel()[: len(serie)]


def media3(x):
    y = np.full_like(x, np.nan)
    y[1:-1] = (x[:-2] + x[1:-1] + x[2:]) / 3
    return y


def eventos(idx, a0, umbral, min_meses, categorias):
    """Episodios donde la media trimestral supera `umbral` >= min_meses seguidos."""
    out, i, n = [], 0, len(idx)
    while i < n:
        if not np.isnan(idx[i]) and idx[i] >= umbral:
            j = i
            while j + 1 < n and not np.isnan(idx[j + 1]) and idx[j + 1] >= umbral:
                j += 1
            if j - i + 1 >= min_meses or j == n - 2:  # el último puede seguir en curso
                k = i + int(np.nanargmax(idx[i : j + 1]))
                pico = float(idx[k])
                cat = next(c for lim, c in categorias if pico >= lim)
                out.append({
                    "inicio": round(a0 + i / 12, 3),
                    "fin": round(a0 + (j + 1) / 12, 3),
                    "pico_t": round(a0 + k / 12, 3),
                    "pico": round(pico, 2),
                    "meses": j - i + 1,
                    "cat": cat,
                    "en_curso": bool(j >= n - 2),
                })
            i = j + 1
        else:
            i += 1
    return out


# Niño 3.4 (Pacífico central): criterio NOAA/ONI
CAT_34 = [(2.0, "muy_fuerte"), (1.5, "fuerte"), (1.0, "moderado"), (0.5, "debil")]
# Niño 1+2 (costa peruana): umbrales tipo ICEN del ENFEN
CAT_12 = [(3.0, "extraordinario"), (1.7, "fuerte"), (1.0, "moderado"), (0.4, "debil")]


def main():
    a0, n34 = leer_psl("nino34.long.anom.data")
    _, n12 = leer_psl("nino12.long.anom.data")
    i34 = media3(anomalia_movil(n34))
    i12 = media3(anomalia_movil(n12))
    ev34 = eventos(i34, a0, 0.5, 5, CAT_34)
    ev12 = eventos(i12, a0, 0.4, 3, CAT_12)

    def r(x):
        return [None if np.isnan(v) else round(float(v), 2) for v in x]

    datos = {
        "fuente": "HadISST (NOAA PSL), anomalía re-anclada a climatología móvil de 31 años; media móvil de 3 meses",
        "inicio": a0,
        "n34": r(i34),
        "n12": r(i12),
        "eventos34": ev34,
        "eventos12": ev12,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "observado.json").write_text(json.dumps(datos, separators=(",", ":")))

    # Resumen en consola: intervalos entre eventos por categoría
    for nombre, ev, grupos in [
        ("Niño 3.4", ev34, [("todos", None), (">= moderado", {"moderado", "fuerte", "muy_fuerte"}),
                            (">= fuerte", {"fuerte", "muy_fuerte"}), ("muy fuerte", {"muy_fuerte"})]),
        ("Niño 1+2 (costero)", ev12, [("todos", None), (">= moderado", {"moderado", "fuerte", "extraordinario"}),
                                      (">= fuerte", {"fuerte", "extraordinario"}), ("extraordinario", {"extraordinario"})]),
    ]:
        print(f"\n== {nombre}: {len(ev)} eventos ==")
        for etiqueta, cats in grupos:
            sel = [e for e in ev if cats is None or e["cat"] in cats]
            t = np.array([e["pico_t"] for e in sel])
            for desde in (1870, 1950):
                tt = t[t >= desde]
                if len(tt) > 1:
                    d = np.diff(tt)
                    print(f"  {etiqueta:14s} desde {desde}: n={len(tt):3d}  cada {(2026 - desde) / len(tt):5.1f} años "
                          f"(intervalo mediano {np.median(d):4.1f}, rango {d.min():.1f}-{d.max():.1f})")
        print("  ", ", ".join(f"{int(e['pico_t'])}({e['cat'][:2]} {e['pico']})" for e in ev if e["cat"] not in ("debil",)))


if __name__ == "__main__":
    main()
