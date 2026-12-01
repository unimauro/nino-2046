"""Patrón espacial de El Niño, para dibujar mapas sintéticos de los futuros simulados.

El modelo de la página simula solo el índice Niño 3.4. Para mostrar el mar completo se usa
el patrón histórico: en cada celda, la anomalía mensual (1970-2026) se ajusta como
    anomalía ≈ a · T + b · max(T, 0)²
donde T es el Niño 3.4 (media de 3 meses) de la misma rejilla. El término b capta que en los
Niños muy fuertes el calor se concentra más en el Pacífico oriental y la costa del Perú.

Salida: site/data/patron_enso.json  (coeficientes ×1000 y R² ×100 por celda, para el
Pacífico de 2° y el planeta de 4°). Imprime una prueba: reconstrucción de dic-1997 y 2015.
"""
import json
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
D = RAIZ / "site" / "data"


def cargar(nombre):
    meta = json.loads((D / f"{nombre}.json").read_text())
    g = meta["rejilla"]
    datos = np.frombuffer((D / f"{nombre}.bin").read_bytes(), dtype=np.int8).reshape(meta["n_meses"], g["nlat"], g["nlon"]).astype(float)
    datos[datos == -128] = np.nan
    return meta, datos / 10.0


def nino34(meta, x):
    g = meta["rejilla"]
    lat = g["lat0"] + np.arange(g["nlat"]) * g["dlat"]
    lon = g["lon0"] + np.arange(g["nlon"]) * g["dlon"]
    caja = (np.abs(lat)[:, None] <= 5) & (lon[None, :] >= 190) & (lon[None, :] <= 240)
    t = np.array([np.nanmean(c[caja]) for c in x])
    t3 = t.copy()
    t3[1:-1] = (t[:-2] + t[1:-1] + t[2:]) / 3
    return t3, lat, lon


def ajustar(nombre):
    meta, x = cargar(nombre)
    T, lat, lon = nino34(meta, x)
    X = np.column_stack([T, np.maximum(T, 0) ** 2])
    n, nf, nc = x.shape
    Y = x.reshape(n, -1)
    a = np.full(nf * nc, np.nan); b = np.full(nf * nc, np.nan); r2 = np.full(nf * nc, np.nan)
    for k in range(nf * nc):
        y = Y[:, k]
        ok = ~np.isnan(y)
        if ok.sum() < 120:
            continue
        coef, *_ = np.linalg.lstsq(X[ok], y[ok], rcond=None)
        pred = X[ok] @ coef
        a[k], b[k] = coef
        r2[k] = 1 - np.sum((y[ok] - pred) ** 2) / np.sum((y[ok] - y[ok].mean()) ** 2)
    # prueba: reconstruir meses conocidos
    meses = [f"{1970 + i // 12}-{i % 12 + 1:02d}" for i in range(n)]
    for m in ("1997-12", "2015-12", meses[-1]):
        i = meses.index(m)
        rec = X[i] @ np.vstack([a, b])
        obs = Y[i]
        ok = ~np.isnan(obs) & ~np.isnan(rec)
        cor = np.corrcoef(obs[ok], rec[ok])[0, 1]
        print(f"  {nombre} {m}: Niño 3.4 {T[i]:+.2f}; correlación mapa real vs sintético {cor:.2f}; máximo real {np.nanmax(obs):.1f} vs sintético {np.nanmax(rec):.1f}")
    # R² en la caja Niño 1+2
    c12 = ((lat >= -10) & (lat <= 0))[:, None] & ((lon >= 270) & (lon <= 280))[None, :]
    print(f"  {nombre}: R² medio en Niño 1+2 = {np.nanmean(r2.reshape(nf, nc)[c12]):.2f}; en Niño 3.4 = {np.nanmean(r2.reshape(nf, nc)[(np.abs(lat)[:, None] <= 5) & (lon[None, :] >= 190) & (lon[None, :] <= 240)]):.2f}")
    a_ = lambda v: [None if np.isnan(z) else int(round(z * 1000)) for z in v]  # noqa: E731
    return {"rejilla": meta["rejilla"], "a": a_(a), "b": a_(b), "r2": [None if np.isnan(z) else int(round(z * 100)) for z in r2]}


def main():
    salida = {
        "metodo": "anomalía ≈ a·T + b·max(T,0)², ajuste por mínimos cuadrados con datos mensuales 1970-2026; T = Niño 3.4 (media de 3 meses) de la misma rejilla; coeficientes ×1000",
        "fuente": "NOAA ERSST v5 (ver sst_serie.json y sst_global.json)",
        "pacifico": ajustar("sst_serie"),
        "planeta": ajustar("sst_global"),
    }
    (D / "patron_enso.json").write_text(json.dumps(salida, separators=(",", ":")))
    print("patron_enso.json", (D / "patron_enso.json").stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
