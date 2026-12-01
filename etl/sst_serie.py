"""Serie continua de temperatura del mar en el Pacífico tropical, enero 1970 → último mes publicado.

Para el mapa animado "Todo desde 1970". Reutiliza la descarga y el recorte de etl/sst_mapa.py
(NOAA NCEI ERSST v5, rejilla de 2°). Anomalía contra la climatología mensual 1991-2020.

Salidas (livianas, para el navegador):
  site/data/sst_serie.bin   Int8: meses × filas × columnas; anomalía en décimas de °C, -128 = tierra
  site/data/sst_serie.json  rejilla, lista de meses, climatología (décimas de °C) para la temperatura real
Insumo intermedio: data/raw/sst/serie_1970.npz (centésimas de °C, para no volver a bajar).

Uso:  ~/.venvs/nino-2046/bin/python etl/sst_serie.py [--conservar-nc]
"""
import argparse
import datetime as dt
import json
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sst_mapa import CLIM, DIR_NC, OUT_LAT, OUT_LON, URL_BASE, bajar, leer_recorte, meses_publicados, ym  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
NPZ = RAIZ / "data" / "raw" / "sst" / "serie_1970.npz"
BIN = RAIZ / "site" / "data" / "sst_serie.bin"
META = RAIZ / "site" / "data" / "sst_serie.json"
INICIO = 1970


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--conservar-nc", action="store_true")
    args = ap.parse_args()
    hoy = dt.date.today()
    ultimos = meses_publicados(hoy.year) or meses_publicados(hoy.year - 1)
    fin = ultimos[-1]
    a_fin, m_fin = map(int, fin.split("-"))
    meses = [ym(a, m) for a in range(INICIO, a_fin + 1) for m in range(1, 13) if (a, m) <= (a_fin, m_fin)]
    clim_meses = [ym(a, m) for a in range(CLIM[0], CLIM[1] + 1) for m in range(1, 13)]
    todos = sorted(set(meses) | set(clim_meses))
    DIR_NC.mkdir(parents=True, exist_ok=True)
    print(f"{len(todos)} meses ({todos[0]} → {todos[-1]}) desde {URL_BASE}")
    with ThreadPoolExecutor(8) as ex:
        rutas = dict(zip(todos, ex.map(bajar, todos)))
    lat = lon = None
    cubo = {}
    for m, r in rutas.items():
        la, lo, s = leer_recorte(r)
        if lat is None:
            lat, lon = la, lo
        cubo[m] = s
    sst = np.stack([cubo[m] for m in meses])
    np.savez_compressed(NPZ, meses=np.array(meses), lat=lat, lon=lon,
                        sst_centi=np.where(np.isnan(sst), -32768, np.round(sst * 100)).astype(np.int16))
    clim = np.stack([np.mean([cubo[ym(a, mm)] for a in range(CLIM[0], CLIM[1] + 1)], axis=0) for mm in range(1, 13)])

    il = (lat >= OUT_LAT[0]) & (lat <= OUT_LAT[1])
    jl = (lon >= OUT_LON[0]) & (lon <= OUT_LON[1])
    anom = np.stack([sst[i] - clim[int(m[5:7]) - 1] for i, m in enumerate(meses)])[:, il][:, :, jl]
    clim_r = clim[:, il][:, :, jl]
    tierra = np.isnan(anom)
    a8 = np.clip(np.round(anom * 10), -127, 127)
    a8[tierra] = -128
    BIN.write_bytes(a8.astype(np.int8).tobytes())
    c10 = np.where(np.isnan(clim_r), None, np.round(clim_r * 10))
    META.write_text(json.dumps({
        "fuente": "NOAA NCEI ERSST v5, mensual, rejilla 2°x2° (dominio público)",
        "url": URL_BASE,
        "base_climatologica": f"{CLIM[0]}-{CLIM[1]} (media mensual por celda)",
        "generado_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        "formato": "sst_serie.bin = Int8, orden [mes][fila sur→norte][columna oeste→este]; anomalía en décimas de °C; -128 = tierra o sin dato. Temperatura real = anomalía + climatología del mes.",
        "rejilla": {"lon0": float(lon[jl][0]), "lat0": float(lat[il][0]), "dlon": 2, "dlat": 2, "nlon": int(jl.sum()), "nlat": int(il.sum())},
        "escala": 10,
        "meses": [meses[0], meses[-1]],
        "n_meses": len(meses),
        "clima": [[None if v is None else int(v) for v in fila.ravel().tolist()] for fila in c10],
    }, separators=(",", ":")), encoding="utf-8")
    print(f"{BIN.name}: {BIN.stat().st_size / 1024:.0f} KB · {META.name}: {META.stat().st_size / 1024:.0f} KB · {len(meses)} meses")
    # verificación: caja Niño 3.4 en dic-1997 y último mes
    la, lo = lat[il], lon[jl]
    caja = (np.abs(la)[:, None] <= 5) & (lo[None, :] >= 190) & (lo[None, :] <= 240)
    for m in ("1982-12", "1997-12", "2015-12", meses[-1]):
        i = meses.index(m)
        print(m, "Niño 3.4 de la rejilla:", round(float(np.nanmean(anom[i][caja])), 2))
    if not args.conservar_nc:
        shutil.rmtree(DIR_NC)
    return 0


if __name__ == "__main__":
    sys.exit(main())
