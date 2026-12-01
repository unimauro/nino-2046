"""Pronóstico de peligros por departamento para la temporada dic-2026 → nov-2027 (El Niño 2026-27).

Uso: ~/.venvs/nino-2046/bin/python etl/riesgo_regiones.py  (después de etl/sst_proy.py)
Salida: site/data/riesgo_regiones.json

Niveles por mes: 0 sin señal · 1 vigilar · 2 alto · 3 muy alto. Reglas (todas visibles en la página):
- Lluvias e inundaciones (costa): temperatura real del mar frente a cada tramo de la costa en la proyección
  del mapa del calor (etl/sst_proy.py). 3 = pasa los 27 °C aun si El Niño se apaga rápido; 2 = pasa los 27 °C
  solo si sigue como 1983 y 1998; 1 = pasa los 26 °C en ese caso. Umbral de 27 °C: referencial (Woodman 1999).
- Sequía (sierra sur): temporada de lluvias dic-mar; SENAMHI (informe 69-2026, citado por la prensa) advierte
  hasta 75 % menos lluvia en Puno. Puno 3, resto de la sierra sur 2. Referencial.
- Ríos bajos (Amazonía): vaciante ago-nov 2027, por analogía con 2023 y 2024 (récords en Manaos y el Solimões
  tras El Niño). 2 = posible, no automático: también depende del Atlántico norte. Referencial.
- Dengue (costa norte): mar-jun 2027, por analogía con la epidemia de 2023 tras el Niño costero. Referencial.
No es un pronóstico oficial: es una síntesis de proyecciones propias y advertencias publicadas.
"""
import json
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
D = RAIZ / "site" / "data"
MESES = ["2026-12"] + [f"2027-{m:02d}" for m in range(1, 12)]
TRAMO = {"TUMBES": -4, "PIURA": -6, "LAMBAYEQUE": -6, "LA LIBERTAD": -8, "ANCASH": -10, "LIMA": -12, "CALLAO": -12, "ICA": -14}
SIERRA_SUR = {"PUNO": 3, "CUSCO": 2, "APURIMAC": 2, "AYACUCHO": 2, "HUANCAVELICA": 2, "AREQUIPA": 2, "MOQUEGUA": 2, "TACNA": 2}
AMAZONIA = {"LORETO": 2, "UCAYALI": 2, "MADRE DE DIOS": 2}
DENGUE = {"TUMBES": 2, "PIURA": 2, "LAMBAYEQUE": 2, "LA LIBERTAD": 2, "ICA": 1, "LIMA": 1}
PELIGROS = {
    "lluvias": {"nombre": "Lluvias, inundaciones y huaicos", "color": "#38bdf8", "estado": "proyección propia",
                "regla": "Temperatura real del mar frente a la costa en la proyección del mapa del calor: muy alto si pasa los 27 °C aun si El Niño se apaga rápido; alto si los pasa solo en el caso 1983/1998; vigilar si pasa los 26 °C."},
    "sequia": {"nombre": "Sequía", "color": "#f59e0b", "estado": "referencial",
               "regla": "Temporada de lluvias de diciembre a marzo. SENAMHI (informe 69-2026, según la prensa) advierte hasta 75 % menos lluvia en Puno; la sierra sur tuvo sus peores sequías en 1983, 1998 y 2016."},
    "rios_bajos": {"nombre": "Ríos muy bajos", "color": "#a78bfa", "estado": "referencial",
                   "regla": "Vaciante de agosto a noviembre de 2027, como en 2023 y 2024 tras El Niño (récords mínimos en Manaos y el Solimões). Posible, no automático."},
    "dengue": {"nombre": "Dengue", "color": "#f472b6", "estado": "referencial",
               "regla": "De marzo a junio, tras las lluvias, como la epidemia de 2023 en la costa norte."},
}


def tramo_costa(proy):
    """Temperatura real por mes y tramo de costa, para cada variante de la proyección."""
    r = proy["rejilla"]
    la = [r["lat0"] + i * r["dlat"] for i in range(r["nlat"])]
    lo = [r["lon0"] + i * r["dlon"] for i in range(r["nlon"])]
    out = {}
    for ev in proy["abs"]:
        A = np.array([[np.nan if x is None else x / 10 for x in c] for c in ev["cuadros"]]).reshape(len(ev["cuadros"]), r["nlat"], r["nlon"])
        por = {}
        for lat in sorted(set(TRAMO.values())):
            i = la.index(lat)
            ok = [j for j in range(r["nlon"]) if lo[j] < 290 and not np.isnan(A[0, i, j])]
            j = max(ok)
            por[lat] = {m: float(A[k, i, j]) for k, m in enumerate(ev["meses"])}
        out[ev["id"]] = por
    return out


def main():
    zp = json.loads((D / "zonas_peru.json").read_text())
    proy = json.loads((D / "sst_proy.json").read_text())
    T = tramo_costa(proy)
    deps = []
    for d in zp["departamentos"]:
        did = d["id"].replace("Á", "A")
        niveles = {p: [0] * len(MESES) for p in PELIGROS}
        temp = None
        if did in TRAMO:
            lat = TRAMO[did]
            temp = {"rapido": [], "extra": []}
            for k, m in enumerate(MESES):
                rx, ex = T["2027-r"][lat].get(m), T["2027-x"][lat].get(m)
                temp["rapido"].append(None if rx is None else round(rx, 1))
                temp["extra"].append(None if ex is None else round(ex, 1))
                if rx is not None and rx >= 27:
                    niveles["lluvias"][k] = 3
                elif ex is not None and ex >= 27:
                    niveles["lluvias"][k] = 2
                elif ex is not None and ex >= 26:
                    niveles["lluvias"][k] = 1
        if did in SIERRA_SUR:
            for k, m in enumerate(MESES):
                if m in ("2026-12", "2027-01", "2027-02", "2027-03"):
                    niveles["sequia"][k] = SIERRA_SUR[did]
        if did in AMAZONIA:
            for k, m in enumerate(MESES):
                if m in ("2027-08", "2027-09", "2027-10", "2027-11"):
                    niveles["rios_bajos"][k] = AMAZONIA[did]
        if did in DENGUE:
            for k, m in enumerate(MESES):
                if m in ("2027-03", "2027-04", "2027-05", "2027-06"):
                    niveles["dengue"][k] = DENGUE[did]
        deps.append({
            "ubigeo": d["ubigeo"], "id": d["id"], "nombre": d["nombre"], "zona": d.get("zona"), "centro": d["centro"],
            "poligonos": d["poligonos"], "poblacion": d.get("poblacion"), "danos_2017": d.get("danos_2017"),
            "exposicion_quebradas": d.get("exposicion_quebradas"), "niveles": niveles,
            "maximo": [max(niveles[p][k] for p in PELIGROS) for k in range(len(MESES))],
            "temperatura_mar": temp,
        })
    out = {"meta": {"meses": MESES, "niveles": ["sin señal", "vigilar", "alto", "muy alto"], "peligros": PELIGROS,
                    "estado": "síntesis propia de proyecciones y advertencias publicadas; no es el pronóstico oficial (ENFEN, SENAMHI, CENEPRED, INDECI)",
                    "metodo": __doc__.split("No es un pronóstico")[0].strip()},
           "departamentos": deps}
    (D / "riesgo_regiones.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    for d in deps:
        act = {p: "".join(str(v) for v in d["niveles"][p]) for p in PELIGROS if any(d["niveles"][p])}
        if act:
            print(f"{d['nombre']:15} {act}")
    print("riesgo_regiones.json", round((D / "riesgo_regiones.json").stat().st_size / 1024), "KB")


if __name__ == "__main__":
    main()
