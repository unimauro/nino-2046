"""Versión compacta de riesgo_distritos.json para el mapa (se carga solo al pedir la vista por distrito).

Uso: ~/.venvs/nino-2046/bin/python etl/riesgo_distritos_web.py  → site/data/riesgo_distritos_min.json
Niveles: 3 muy alto, 2 alto, 1 medio, 0 bajo, -1 sin dato / no evaluado.
Columnas: ubigeo, distrito, provincia, departamento, población 2020, pobreza %, lluvias FEN, sequía, heladas/friaje,
lluvias verano 2027 (inundación), lluvias verano 2027 (movimientos en masa).
"""
import json
from pathlib import Path

D = Path(__file__).resolve().parent.parent / "site" / "data"
N = {"muy alto": 3, "alto": 2, "medio": 1, "bajo": 0}
lv = lambda x: N.get(str(x or "").lower(), -1)
r = json.loads((D / "riesgo_distritos.json").read_text())
filas = []
for d in r["distritos"]:
    R = d["riesgo"]; det = R["lluvias_fen"].get("detalle", {})
    filas.append([d["ubigeo"], d["distrito"].title(), d["provincia"].title(), d["departamento"], (d.get("poblacion") or {}).get("valor"),
                  (d.get("pobreza_monetaria_pct") or {}).get("valor"), lv(R["lluvias_fen"]["nivel"]), lv(R["sequia"]["nivel"]),
                  lv(R["heladas_friaje"]["nivel"]), lv(det.get("verano_2027_inundacion")), lv(det.get("verano_2027_movimientos_en_masa"))])
fu = r["meta"]["fuentes"]
out = {"meta": {"columnas": ["ubigeo", "distrito", "provincia", "departamento", "poblacion_2020", "pobreza_pct", "lluvias_fen", "sequia", "heladas_friaje", "verano27_inundacion", "verano27_masa"],
                "fuentes": fu, "advertencias": r["meta"].get("advertencias", [])}, "d": filas}
(D / "riesgo_distritos_min.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
print(len(filas), round((D / "riesgo_distritos_min.json").stat().st_size / 1024), "KB")
print(json.dumps(fu, ensure_ascii=False)[:900])
