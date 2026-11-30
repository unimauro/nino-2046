#!/usr/bin/env python3
"""Mapa de la temperatura superficial del mar (TSM) en el Pacifico tropical
durante los grandes El Nino, a partir de NOAA ERSST v5 (rejilla de 2 grados).

Salidas:
  site/data/sst_eventos.json   anomalia (grados C x10) contra climatologia 1991-2020
  site/data/sst_absoluta.json  temperatura absoluta (grados C x10)
  data/raw/sst/ersst_v5_pacifico_tropical.npz  recorte regional de los insumos
  data/raw/sst/MANIFEST.json   lista de archivos fuente usados

Uso (con el venv del proyecto):
  ~/.venvs/nino-2046/bin/python -I etl/sst_mapa.py              # usa el recorte local
  ~/.venvs/nino-2046/bin/python -I etl/sst_mapa.py --actualizar # vuelve a NOAA
  ~/.venvs/nino-2046/bin/python -I etl/sst_mapa.py --actualizar --conservar-nc

Con --actualizar baja los netCDF mensuales que falten a data/raw/sst/nc/
(~135 KB cada uno, ~55 MB en total), reconstruye el recorte .npz y, salvo
que se pida --conservar-nc, borra los netCDF al terminar.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
DIR_RAW = RAIZ / "data" / "raw" / "sst"
DIR_NC = DIR_RAW / "nc"
NPZ = DIR_RAW / "ersst_v5_pacifico_tropical.npz"
MANIFEST = DIR_RAW / "MANIFEST.json"
SALIDA_ANOM = RAIZ / "site" / "data" / "sst_eventos.json"
SALIDA_ABS = RAIZ / "site" / "data" / "sst_absoluta.json"
CPC_ERSST = RAIZ / "data" / "raw" / "ersst5.nino.mth.91-20.ascii"
CPC_OISST = RAIZ / "data" / "raw" / "sstoi.indices"

URL_BASE = "https://www.ncei.noaa.gov/pub/data/cmb/ersst/v5/netcdf/"
AGENTE = "sst-mapa-etl/1.0"

# Recorte guardado en el .npz (mas amplio que el publicado, por si se quiere
# volver a 30S-30N sin bajar nada).
NPZ_LAT = (-30, 30)
NPZ_LON = (120, 290)
# Recorte publicado en los JSON.
OUT_LAT = (-24, 24)
OUT_LON = (120, 290)
PASO = 2
ESCALA = 10
CLIM = (1991, 2020)
ANIO_EN_CURSO = 2026

EVENTOS = [
    ("1982-83", "El Niño 1982-83", 1982),
    ("1997-98", "El Niño 1997-98", 1997),
    ("2015-16", "El Niño 2015-16", 2015),
    ("2023-24", "El Niño 2023-24", 2023),
]


def ym(a: int, m: int) -> str:
    return f"{a:04d}-{m:02d}"


def meses_evento(anio: int) -> list[str]:
    return [ym(anio, m) for m in range(1, 13)] + [ym(anio + 1, m) for m in range(1, 7)]


def meses_clim() -> list[str]:
    return [ym(a, m) for a in range(CLIM[0], CLIM[1] + 1) for m in range(1, 13)]


# --------------------------------------------------------------------------
# Descarga y recorte
# --------------------------------------------------------------------------

def _get(url: str, timeout: int = 60) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": AGENTE})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def meses_publicados(anio: int) -> list[str]:
    """Meses de `anio` que NOAA tiene publicados (lee el indice del directorio)."""
    html = _get(URL_BASE).decode("utf-8", "replace")
    enc = sorted(set(re.findall(rf"ersst\.v5\.({anio})(\d\d)\.nc", html)))
    return [f"{a}-{m}" for a, m in enc]


def bajar(mes: str) -> Path:
    destino = DIR_NC / f"ersst.v5.{mes.replace('-', '')}.nc"
    if destino.exists() and destino.stat().st_size > 50_000:
        return destino
    ultimo = None
    for _ in range(4):
        try:
            datos = _get(URL_BASE + destino.name)
            if datos[:3] != b"CDF" and datos[1:4] != b"HDF":
                raise OSError("no parece netCDF")
            destino.write_bytes(datos)
            return destino
        except Exception as e:  # noqa: BLE001 - se reintenta cualquier fallo de red
            ultimo = e
    raise RuntimeError(f"no se pudo bajar {destino.name}: {ultimo}")


def leer_recorte(ruta: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    import netCDF4

    with netCDF4.Dataset(ruta) as nc:
        lat = np.asarray(nc["lat"][:], dtype=float)
        lon = np.asarray(nc["lon"][:], dtype=float)
        sst = np.ma.filled(np.ma.masked_invalid(nc["sst"][0, 0, :, :]).astype(float), np.nan)
    sst[(sst < -5) | (sst > 45)] = np.nan
    if lat[0] > lat[-1]:  # garantizar sur -> norte
        lat, sst = lat[::-1], sst[::-1, :]
    il = (lat >= NPZ_LAT[0]) & (lat <= NPZ_LAT[1])
    jl = (lon >= NPZ_LON[0]) & (lon <= NPZ_LON[1])
    return lat[il], lon[jl], sst[np.ix_(il, jl)]


def construir_npz(conservar_nc: bool) -> None:
    DIR_NC.mkdir(parents=True, exist_ok=True)
    en_curso = meses_publicados(ANIO_EN_CURSO)
    if not en_curso:
        raise RuntimeError(f"NOAA no lista meses de {ANIO_EN_CURSO}")
    necesarios = set(meses_clim()) | set(en_curso)
    for _, _, a in EVENTOS:
        necesarios |= set(meses_evento(a))
    meses = sorted(necesarios)
    print(f"Bajando {len(meses)} meses de {URL_BASE} ...")
    with ThreadPoolExecutor(8) as ex:
        rutas = list(ex.map(bajar, meses))
    cubos, lat, lon = [], None, None
    for r in rutas:
        la, lo, s = leer_recorte(r)
        if lat is None:
            lat, lon = la, lo
        elif not (np.array_equal(la, lat) and np.array_equal(lo, lon)):
            raise RuntimeError(f"rejilla distinta en {r.name}")
        cubos.append(s)
    sst = np.stack(cubos)
    centi = np.where(np.isnan(sst), -32768, np.round(sst * 100)).astype(np.int16)
    np.savez_compressed(NPZ, meses=np.array(meses), lat=lat, lon=lon, sst_centi=centi)
    peso = sum(r.stat().st_size for r in rutas)
    MANIFEST.write_text(json.dumps({
        "fuente": "NOAA NCEI ERSST v5, netCDF mensual",
        "url_base": URL_BASE,
        "patron": "ersst.v5.YYYYMM.nc",
        "descargado_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        "n_archivos": len(meses),
        "bytes_netcdf": peso,
        "recorte": {"lat": NPZ_LAT, "lon": NPZ_LON, "variable": "sst", "unidad_npz": "centesimas de grado C (int16, -32768 = sin dato)"},
        "meses": meses,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Recorte: {NPZ.relative_to(RAIZ)} ({NPZ.stat().st_size/1024:.0f} KB); netCDF: {peso/1e6:.1f} MB")
    if not conservar_nc:
        shutil.rmtree(DIR_NC)
        print("netCDF borrados (use --conservar-nc para dejarlos).")


def cargar_npz():
    z = np.load(NPZ, allow_pickle=False)
    meses = [str(m) for m in z["meses"]]
    sst = z["sst_centi"].astype(float) / 100.0
    sst[z["sst_centi"] == -32768] = np.nan
    return meses, z["lat"].astype(float), z["lon"].astype(float), sst


# --------------------------------------------------------------------------
# Calculo
# --------------------------------------------------------------------------

def climatologia(meses, sst):
    idx = {m: i for i, m in enumerate(meses)}
    clim = np.empty((12,) + sst.shape[1:])
    for m in range(1, 13):
        ii = [idx[ym(a, m)] for a in range(CLIM[0], CLIM[1] + 1)]
        clim[m - 1] = sst[ii].mean(axis=0)  # NaN si falta cualquier anio
    return clim


def caja(campo, lat, lon, lat_a, lat_b, lon_a, lon_b):
    """Promedio de area de una caja cuyos bordes caen en centros o bordes de
    celda de 2 grados: pondera por coseno de latitud y por la fraccion de la
    celda que queda dentro de la caja."""
    def fraccion(c, a, b):
        return np.clip(np.minimum(c + PASO / 2, b) - np.maximum(c - PASO / 2, a), 0, PASO) / PASO
    w = np.outer(fraccion(lat, lat_a, lat_b) * np.cos(np.deg2rad(lat)), fraccion(lon, lon_a, lon_b))
    w = np.where(np.isnan(campo), 0, w)
    return float(np.nansum(campo * w) / w.sum())


def leer_cpc(ruta: Path) -> dict[str, tuple[float, float]]:
    """{YYYY-MM: (nino34 absoluta, nino34 anomalia)} de las tablas de CPC."""
    out = {}
    if not ruta.exists():
        return out
    for linea in ruta.read_text().splitlines():
        p = linea.split()
        if len(p) >= 10 and p[0].isdigit():
            out[ym(int(p[0]), int(p[1]))] = (float(p[8]), float(p[9]))
    return out


def a_lista(campo):
    plano = np.round(campo * ESCALA).ravel()
    return [None if np.isnan(v) else int(v) for v in plano]


def lon_txt(lo):
    return f"{lo:.0f}E" if lo <= 180 else f"{360 - lo:.0f}W"


def lat_txt(la):
    return "0" if la == 0 else (f"{abs(la):.0f}S" if la < 0 else f"{la:.0f}N")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--actualizar", action="store_true", help="bajar de NOAA y reconstruir el recorte")
    ap.add_argument("--conservar-nc", action="store_true", help="no borrar los netCDF descargados")
    args = ap.parse_args()

    if args.actualizar or not NPZ.exists():
        construir_npz(args.conservar_nc)
    meses, lat, lon, sst = cargar_npz()
    idx = {m: i for i, m in enumerate(meses)}
    clim = climatologia(meses, sst)
    mes_cal = np.array([int(m[5:]) - 1 for m in meses])
    anom = sst - clim[mes_cal]

    il = (lat >= OUT_LAT[0]) & (lat <= OUT_LAT[1])
    jl = (lon >= OUT_LON[0]) & (lon <= OUT_LON[1])
    olat, olon = lat[il], lon[jl]
    assert olat[0] == OUT_LAT[0] and olon[0] == OUT_LON[0]
    assert np.allclose(np.diff(olat), PASO) and np.allclose(np.diff(olon), PASO)

    en_curso = sorted(m for m in meses if m.startswith(str(ANIO_EN_CURSO)))
    ultimo = en_curso[-1]
    eventos = [(i, n, meses_evento(a)) for i, n, a in EVENTOS]
    eventos.append((str(ANIO_EN_CURSO), f"El Niño {ANIO_EN_CURSO} (en curso)", en_curso))

    rejilla = {"lon0": int(olon[0]), "lat0": int(olat[0]), "dlon": PASO, "dlat": PASO,
               "nlon": int(olon.size), "nlat": int(olat.size)}
    ahora = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    meta_comun = {
        "fuente": "NOAA NCEI Extended Reconstructed Sea Surface Temperature (ERSST) v5, mensual, rejilla 2°x2° (dominio público)",
        "url": URL_BASE,
        "base_climatologica": f"{CLIM[0]}-{CLIM[1]} (media mensual por celda, calculada en este ETL desde la variable sst de ERSST v5; no se usa la ssta del archivo, cuya base es 1971-2000)",
        "generado_utc": ahora,
        "ultimo_mes": ultimo,
    }
    orden = (f"Cada cuadro es una lista plana de nlat*nlon valores: filas de sur a norte, columnas de oeste a este; "
             f"indice = fila*nlon + columna; lat = lat0 + fila*dlat; lon (0-360 E) = lon0 + columna*dlon; "
             f"cada valor es el centro de una celda de 2°. null = tierra o sin dato. ")

    def paquete(cubo, nota):
        evs = []
        for ident, nombre, mm in eventos:
            evs.append({"id": ident, "nombre": nombre, "inicio": mm[0], "meses": mm,
                        "cuadros": [a_lista(cubo[idx[m]][np.ix_(il, jl)]) for m in mm]})
        return {"meta": {**meta_comun, "nota": orden + nota}, "rejilla": rejilla, "escala": ESCALA, "eventos": evs}

    salidas = [
        (SALIDA_ANOM, paquete(anom, "Valores = anomalía de TSM en °C x10 (entero). ERSST es una reconstrucción estadística suavizada: sirve para ver el patrón de gran escala, no detalles costeros. El evento 2026 está en curso y sus últimos meses pueden ser revisados por NOAA.")),
        (SALIDA_ABS, paquete(sst, "Valores = TSM absoluta en °C x10 (entero). Referencia: ~28 °C (280) es el umbral aproximado de convección profunda. El evento 2026 está en curso y sus últimos meses pueden ser revisados por NOAA.")),
    ]
    for ruta, obj in salidas:
        ruta.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"{ruta.relative_to(RAIZ)}: {ruta.stat().st_size/1024:.0f} KB")

    # ---------------- Verificacion ----------------
    print(f"\nRejilla publicada: {rejilla}; ultimo mes {ANIO_EN_CURSO}: {ultimo}")
    cpc_e, cpc_o = leer_cpc(CPC_ERSST), leer_cpc(CPC_OISST)
    revisar = ["1982-12", "1997-12", "2015-12", "2023-12"] + en_curso[-6:]
    print("\n(a) Nino 3.4 (5S-5N, 170W-120W): este ETL vs NOAA CPC")
    print("mes      | ETL abs  anom | CPC-ERSSTv5 abs  anom  dif | CPC-OISST abs  anom  dif")
    peor = 0.0
    for m in revisar:
        a_abs = caja(sst[idx[m]], lat, lon, -5, 5, 190, 240)
        a_an = caja(anom[idx[m]], lat, lon, -5, 5, 190, 240)
        fila = f"{m}  | {a_abs:6.2f} {a_an:+5.2f} |"
        for nombre, tabla in (("ersst", cpc_e), ("oisst", cpc_o)):
            if m in tabla:
                d = a_an - tabla[m][1]
                peor = max(peor, abs(d)) if nombre == "ersst" or m not in cpc_e else peor
                fila += f"      {tabla[m][0]:6.2f} {tabla[m][1]:+5.2f} {d:+5.2f} |"
            else:
                fila += "         --     --    -- |"
        print(fila)
    print(f"Mayor diferencia de anomalia (contra CPC-ERSSTv5; contra OISST donde no hay ERSST): {peor:.2f} °C")

    print("\n(b) Maximo de anomalia por evento dentro de la rejilla publicada")
    for ident, _, mm in eventos:
        sub = np.stack([anom[idx[m]][np.ix_(il, jl)] for m in mm])
        t, i, j = np.unravel_index(np.nanargmax(sub), sub.shape)
        ecu = np.abs(olat) <= 4
        sube = sub[:, ecu, :]
        t2, i2, j2 = np.unravel_index(np.nanargmax(sube), sube.shape)
        print(f"{ident:8s} max {sub[t, i, j]:+.2f} °C en {mm[t]} ({lat_txt(olat[i])}, {lon_txt(olon[j])})"
              f" | banda 4S-4N: {sube[t2, i2, j2]:+.2f} °C en {mm[t2]} ({lat_txt(olat[ecu][i2])}, {lon_txt(olon[j2])})")
    d97 = anom[idx["1997-12"]][np.ix_(il, jl)]
    i, j = np.unravel_index(np.nanargmax(d97), d97.shape)
    print(f"Orientacion: maximo de dic-1997 = {d97[i, j]:+.2f} °C en ({lat_txt(olat[i])}, {lon_txt(olon[j])}); "
          f"fila {i} de {olat.size}, columna {j} de {olon.size}")
    nulos = int(np.isnan(sst[idx['1997-12']][np.ix_(il, jl)]).sum())
    print(f"Celdas null por cuadro: {nulos} de {olat.size * olon.size}")
    return 0 if peor <= 0.2 else 1


if __name__ == "__main__":
    sys.exit(main())
