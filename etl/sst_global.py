"""Serie global de anomalía de temperatura del mar, enero 1970 → último mes, en rejilla de 4°.

Para la vista "Planeta" del mapa de calor. Fuente: NOAA NCEI ERSST v5 (rejilla de 2°), promediada
en bloques de 2×2 celdas (4°) para que el archivo sea liviano. Latitud 58S-58N (fuera de eso el
hielo marino hace poco confiable la anomalía). Longitud desde 20E, con el Pacífico al centro.

Salidas:
  site/data/sst_global.bin   Int8 [mes][fila sur→norte][columna], anomalía en décimas de °C, -128 = tierra
  site/data/sst_global.json  rejilla, meses, climatología 1991-2020 (décimas de °C)
Uso:  ~/.venvs/nino-2046/bin/python etl/sst_global.py
"""
import datetime as dt
import json
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sst_mapa import CLIM, DIR_NC, URL_BASE, bajar, meses_publicados, ym  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
BIN = RAIZ / "site" / "data" / "sst_global.bin"
META = RAIZ / "site" / "data" / "sst_global.json"
INICIO, LAT_MAX, LON_INI, PASO = 1970, 58, 20, 4


def leer_global(ruta):
    import netCDF4
    with netCDF4.Dataset(ruta) as nc:
        lat = np.asarray(nc["lat"][:], dtype=float)
        lon = np.asarray(nc["lon"][:], dtype=float)
        sst = np.ma.filled(np.ma.masked_invalid(nc["sst"][0, 0, :, :]).astype(float), np.nan)
    sst[(sst < -5) | (sst > 45)] = np.nan
    if lat[0] > lat[-1]:
        lat, sst = lat[::-1], sst[::-1, :]
    return lat, lon, sst


def a_4grados(lat, lon, campo):
    """Promedia bloques de 2x2 celdas de 2° (ignora tierra) sobre 56S..56N centros, lon desde 20E."""
    orden = np.argsort((lon - LON_INI) % 360)
    lon2, c2 = ((lon[orden] - LON_INI) % 360) + LON_INI, campo[:, orden]
    il = (lat >= -LAT_MAX - 1) & (lat <= LAT_MAX + 1)
    lat2, c2 = lat[il], c2[il]
    nf, nc = len(lat2) // 2, len(lon2) // 2
    bloques = c2[: nf * 2, : nc * 2].reshape(nf, 2, nc, 2)
    with np.errstate(all="ignore"):
        out = np.nanmean(bloques, axis=(1, 3))
    lat4 = lat2[: nf * 2].reshape(nf, 2).mean(axis=1)
    lon4 = lon2[: nc * 2].reshape(nc, 2).mean(axis=1)
    return lat4, lon4, out


def main():
    hoy = dt.date.today()
    fin = (meses_publicados(hoy.year) or meses_publicados(hoy.year - 1))[-1]
    a_f, m_f = map(int, fin.split("-"))
    meses = [ym(a, m) for a in range(INICIO, a_f + 1) for m in range(1, 13) if (a, m) <= (a_f, m_f)]
    DIR_NC.mkdir(parents=True, exist_ok=True)
    print(f"{len(meses)} meses desde {URL_BASE}")
    with ThreadPoolExecutor(8) as ex:
        rutas = list(ex.map(bajar, meses))
    cubo = []
    for r in rutas:
        lat, lon, s = leer_global(r)
        la4, lo4, c4 = a_4grados(lat, lon, s)
        cubo.append(c4)
    sst = np.stack(cubo)
    idx = {m: i for i, m in enumerate(meses)}
    with np.errstate(all="ignore"):
        clim = np.stack([np.nanmean(sst[[idx[ym(a, mm)] for a in range(CLIM[0], CLIM[1] + 1)]], axis=0) for mm in range(1, 13)])
    anom = np.stack([sst[i] - clim[int(m[5:7]) - 1] for i, m in enumerate(meses)])
    a8 = np.clip(np.round(anom * 10), -127, 127)
    a8[np.isnan(anom)] = -128
    BIN.write_bytes(a8.astype(np.int8).tobytes())
    META.write_text(json.dumps({
        "fuente": "NOAA NCEI ERSST v5, mensual; promediado a 4°x4° (dominio público)",
        "url": URL_BASE,
        "base_climatologica": f"{CLIM[0]}-{CLIM[1]}",
        "generado_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        "formato": "Int8 [mes][fila sur→norte][columna oeste→este desde 20E]; décimas de °C; -128 = tierra",
        "rejilla": {"lon0": float(lo4[0]), "lat0": float(la4[0]), "dlon": PASO, "dlat": PASO, "nlon": len(lo4), "nlat": len(la4)},
        "escala": 10, "meses": [meses[0], meses[-1]], "n_meses": len(meses),
        "clima": [[None if np.isnan(v) else int(round(v * 10)) for v in fila.ravel()] for fila in clim],
    }, separators=(",", ":")), encoding="utf-8")
    print(f"rejilla lon0={lo4[0]} lat0={la4[0]} nlon={len(lo4)} nlat={len(la4)}; {BIN.stat().st_size/1024:.0f} KB + {META.stat().st_size/1024:.0f} KB")
    caja = (np.abs(la4)[:, None] <= 5) & (lo4[None, :] >= 190) & (lo4[None, :] <= 240)
    for m in ("1997-12", "2015-12", meses[-1]):
        print(m, "Niño 3.4 (4°):", round(float(np.nanmean(anom[idx[m]][caja])), 2))
    shutil.rmtree(DIR_NC)


if __name__ == "__main__":
    main()
