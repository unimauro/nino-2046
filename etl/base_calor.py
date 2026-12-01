"""Temperatura REAL del Pacífico central (Niño 3.4) y de la costa (Niño 1+2): lo medido y la base de calentamiento.

Uso: ~/.venvs/nino-2046/bin/python etl/base_calor.py  → site/data/base_calor.json

Por qué: la anomalía oficial se mide contra una base móvil de 30 años, que absorbe el calentamiento de fondo.
Para ver los picos reales, la página suma: normal del mes (1991-2020) + base de calentamiento del año + anomalía.

- Medido: NOAA ERSST v5 (ersst5.nino.mth.91-20.ascii) desde 1950, completado con OISST mensual (sstoi.indices)
  para los meses que ERSST aún no publica. Pico de cada año = mes más caliente.
- Base observada: tendencia lineal del promedio anual 1950-2025 (por región), anclada al centro de 1991-2020 (2005).
- Base futura por escenario: 0.8 × el calentamiento global del IPCC AR6 (Tabla SPM.1, mejor estimación,
  respecto de 1850-1900) desde 2026. 0.8 ≈ cociente entre el calentamiento del mar y el global en el AR6:
  supuesto propio. Ojo: desde 1980 esta zona del Pacífico casi no se calentó de fondo, a diferencia de lo que
  proyectan los modelos (discrepancia conocida); por eso la base observada va aparte.
"""
import json
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
RAW = RAIZ / "data" / "raw"
GSAT = {  # IPCC AR6 SPM Tabla SPM.1 (mejor estimación, °C sobre 1850-1900), en el centro de cada periodo
    "nada": [(2015, 1.1), (2030, 1.5), (2050, 2.4), (2090, 4.4), (2100, 4.8)],     # SSP5-8.5 (2100: extrapolado)
    "cambia": [(2015, 1.1), (2030, 1.5), (2050, 1.7), (2090, 1.8), (2100, 1.8)],    # SSP1-2.6
}
RATIO = 0.8
# Ajuste del modelo (calculado con los 400 futuros, clima constante): el pico más caliente de cada década
# sale 0.30 °C más alto que lo medido (28.88 °C, ERSST 1950-2025 sin tendencia) porque el modelo pone
# demasiados picos en abril-mayo, cuando el mar normal es más caliente. Se resta a todo lo simulado.
AJUSTE = -0.30


def main():
    ers = np.array([[float(x) for x in l.split()] for l in (RAW / "ersst5.nino.mth.91-20.ascii").read_text().splitlines()[1:]])
    oi = {}
    for l in (RAW / "sstoi.indices").read_text().splitlines()[1:]:
        p = l.split(); oi[(int(p[0]), int(p[1]))] = (float(p[2]), float(p[8]))
    real = {}
    for r in ers:
        real[(int(r[0]), int(r[1]))] = (r[2], r[8], "ERSST")
    for k, (n12, n34) in oi.items():
        if k not in real:
            real[k] = (n12, n34, "OISST")
    out = {"meta": {"fuente": "NOAA ERSST v5 (1950-) + OISST v2.1 para los meses recientes; IPCC AR6 SPM Tabla SPM.1",
                    "metodo": __doc__.strip(), "ratio_mar_global": RATIO, "ajuste_modelo": AJUSTE,
                    "ajuste_nota": "El modelo pone demasiados picos en abril-mayo, cuando el mar normal es más caliente; se corrige para que, con el clima de 1950-2025, el pico más caliente de cada década tenga la misma mediana que lo medido (28.88 °C)."}, "gsat": GSAT}
    for nombre, col, cl_col in (("n34", 1, 8), ("n12", 0, 2)):
        clim = [float(np.mean([real[(y, m)][col] for y in range(1991, 2021)])) for m in range(1, 13)]
        anios = sorted({y for (y, m) in real})
        anual = {y: np.mean([real[(y, m)][col] for m in range(1, 13)]) for y in anios if all((y, m) in real for m in range(1, 13)) and y <= 2025}
        ys = np.array(sorted(anual)); vs = np.array([anual[y] for y in ys])
        pend = float(np.polyfit(ys, vs, 1)[0])
        picos = []
        for y in anios:
            ms = [(m, real[(y, m)][col]) for m in range(1, 13) if (y, m) in real]
            m, v = max(ms, key=lambda x: x[1])
            picos.append([y, round(float(v), 2), m, len(ms) < 12])
        out[nombre] = {"clim": [round(c, 2) for c in clim], "tendencia_decada": round(pend * 10, 3), "picos": picos,
                       "ultimo": f"{max(real)[0]}-{max(real)[1]:02d}"}
        print(nombre, "tendencia", round(pend * 10, 3), "°C/década; picos recientes", picos[-5:])
    (RAIZ / "site" / "data" / "base_calor.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
