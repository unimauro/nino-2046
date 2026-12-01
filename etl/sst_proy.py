"""Proyección del mapa del calor para el verano 2027 (noviembre 2026 - junio 2027), por análogos.

Uso: ~/.venvs/nino-2046/bin/python etl/sst_proy.py   (después de etl/verano.py)
Salida: site/data/sst_proy.json con dos «eventos» en el mismo formato que sst_eventos.json / sst_absoluta.json
(anomalía y temperatura real, ×10), que el mapa del calor agrega a sus botones.

Cómo: el mapa de octubre 2026 (último medido) + el cambio que tuvo cada celda, desde octubre, en los Niños
análogos (1982-83 y 1997-98, o 2015-16 y 2023-24). Así se conserva lo propio de 2026 y se copia cómo
evolucionó el calor en otros Niños, incluido el orden en que se calienta la costa de norte a sur.
Luego se ajusta para que la costa (caja Niño 1+2) coincida con data/verano.json y el Pacífico central con la
misma proporción de los análogos. No es un pronóstico.
"""
import json
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
D = RAIZ / "site" / "data"
GRUPOS = {
    "2027-x": {"nombre": "Verano 2027 · como 1983 y 1998", "analogos": (1982, 1997), "clave": "extra"},
    "2027-r": {"nombre": "Verano 2027 · si se apaga rápido", "analogos": (2015, 2023), "clave": "rapido"},
}


def main():
    m = json.loads((D / "sst_serie.json").read_text())
    r = m["rejilla"]
    v = np.fromfile(D / "sst_serie.bin", dtype=np.int8).reshape(m["n_meses"], r["nlat"], r["nlon"]).astype(np.float32)
    tierra = v[0] == -128
    v[:, tierra] = np.nan
    v /= m["escala"]
    clim = np.array([[np.nan if x is None else x for x in c] for c in m["clima"]], dtype=np.float32).reshape(12, r["nlat"], r["nlon"]) / m["escala"]
    a0, m0 = map(int, m["meses"][0].split("-"))
    t = lambda a, mo: (a - a0) * 12 + mo - m0
    assert m["meses"][-1] == "2026-10"
    la = r["lat0"] + np.arange(r["nlat"]) * r["dlat"]
    lo = r["lon0"] + np.arange(r["nlon"]) * r["dlon"]
    box = lambda lon0, lon1, lat0, lat1: (la[:, None] >= lat0) & (la[:, None] <= lat1) & (lo[None, :] >= lon0) & (lo[None, :] <= lon1) & ~tierra
    b12, b34 = box(270, 280, -10, 0), box(190, 240, -5, 5)
    p12 = np.exp(-(np.maximum(0, 275 - lo[None, :]) / 15) ** 2 - (np.maximum(0, np.abs(la[:, None] + 5) - 5) / 10) ** 2)
    p34 = np.exp(-((lo[None, :] - 215) / 40) ** 2 - (np.maximum(0, np.abs(la[:, None]) - 5) / 10) ** 2) * (1 - p12)

    ver = {f["mes"]: f for f in json.loads((D / "verano.json").read_text())["futuro"]}
    vmeta = json.loads((D / "verano.json").read_text())["meta"]
    obs = json.loads((D / "observado.json").read_text())
    ext = {x["mes"]: x for x in obs["extension"]["meses"]}
    oct26 = v[t(2026, 10)]
    proy = [(2026, 11)] + [(2026, 12)] + [(2027, k) for k in range(1, 7)]
    salida = {"meta": {"metodo": __doc__.split("Cómo: ")[1].split("No es")[0].strip().replace("\n", " "),
                       "estado": "proyección propia por análogos, no pronóstico (el oficial es el de ENFEN)",
                       "fuente": "NOAA ERSST v5 (mapas) y OISST v2.1 (índices); ver etl/sst_proy.py"},
              "rejilla": {k: r[k] for k in ("lon0", "lat0", "dlon", "dlat", "nlon", "nlat")}, "escala": 10, "anom": [], "abs": []}
    meses_obs = [f"2026-{k:02d}" for k in range(1, 11)]
    for id_, g in GRUPOS.items():
        frames = [v[t(2026, k)] for k in range(1, 11)]
        resumen = []
        for L, (a, mo) in enumerate(proy, start=1):
            delta = np.nanmean([v[t(y + (9 + L) // 12, (9 + L) % 12 + 1)] - v[t(y, 10)] for y in g["analogos"]], axis=0)
            f = oct26 + delta
            # objetivos: costa según verano.json (o la medición semanal en noviembre); centro, proporción de los análogos
            if (a, mo) == (2026, 11):
                obj12, obj34 = vmeta["noviembre_2026"]["anom"], ext["2026-11"]["n34"]
            else:
                fv = ver[f"{a}-{mo:02d}"]
                obj12 = fv[g["clave"]] - fv["normal"]
                ratio = np.mean([np.nanmean(v[t(y + (9 + L) // 12, (9 + L) % 12 + 1)][b34]) / np.nanmean(v[t(y, 11)][b34]) for y in g["analogos"]])
                obj34 = ext["2026-11"]["n34"] * ratio
            f = f + (obj12 - np.nanmean(f[b12])) * p12
            f = f + (obj34 - np.nanmean(f[b34])) * p34
            f[tierra] = np.nan
            frames.append(f)
            resumen.append((f"{a}-{mo:02d}", round(float(np.nanmean(f[b34])), 2), round(float(np.nanmean(f[b12])), 2),
                            round(float(np.nanmax((f + clim[mo - 1])[box(276, 290, -16, 0)])), 1)))
        meses = meses_obs + [f"{a}-{mo:02d}" for a, mo in proy]
        q = lambda x: [None if np.isnan(z) else int(round(z * 10)) for z in x.ravel()]
        base = {"id": id_, "nombre": g["nombre"], "inicio": meses[0], "meses": meses, "proy_desde": len(meses_obs)}
        salida["anom"].append({**base, "cuadros": [q(f) for f in frames]})
        salida["abs"].append({**base, "cuadros": [q(f + clim[int(mm[5:]) - 1]) for f, mm in zip(frames, meses)]})
        print(id_, "mes, Niño3.4, Niño1+2, máximo costero real:", resumen)
    (D / "sst_proy.json").write_text(json.dumps(salida, separators=(",", ":")))
    print("sst_proy.json", round((D / "sst_proy.json").stat().st_size / 1024), "KB")


if __name__ == "__main__":
    main()
