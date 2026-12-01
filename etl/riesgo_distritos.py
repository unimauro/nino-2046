"""Riesgo por distrito ante El Niño 2026-27 + límites distritales simplificados.

Ejecutar SOLO con el venv del proyecto:
    ~/.venvs/nino-2046/bin/python -I etl/riesgo_distritos.py

Entradas (data/raw/distritos/, descargadas a mano; ver docs/riesgo_distritos.md):
  - peru_distrital_simple.geojson           (juaneladio/peru-geojson, MPL-2.0; INEI 2016)
  - x_fen_lluvias_13_excel/*.xlsx           (CENEPRED, escenario FEN lluvias, jun-2026)
  - x_trimestral_103_tabla/*.xlsx           (CENEPRED, escenario trimestral verano 2027, oct-2026)
  - x_deficit_2026_27_set_16_excel/*.xlsx   (CENEPRED, déficit hídrico 2026-27, act. set-2026)
  - x_sequia_fen_8_excel/*.xlsx             (CENEPRED, sequías asociadas al FEN, jul-2026)
  - x_heladas_15_excel/*.xlsx               (CENEPRED, heladas y friaje PMA 2025-2027, jun-2024)
  - inei_mapa_pobreza_2018_Libro.pdf        (INEI, Mapa de pobreza 2018, Anexo N° 1)

Salidas:
  - site/data/distritos_geo.json
  - site/data/riesgo_distritos.json
"""
import json
import os
import re
import sys
from collections import Counter

import openpyxl
from shapely.geometry import shape, Polygon, MultiPolygon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw", "distritos")
OUT = os.path.join(ROOT, "site", "data")
SIGRID = "https://sigrid.cenepred.gob.pe/sigridv3"

ORDEN = {"muy bajo": 0, "bajo": 1, "medio": 2, "alto": 3, "muy alto": 4}


def nivel(v):
    """Normaliza el texto de nivel tal como viene en la fuente (no inventa)."""
    if v is None:
        return None
    s = str(v).strip().lower()
    s = {"alta": "alto", "baja": "bajo", "media": "medio", "muy alta": "muy alto",
         "muy baja": "muy bajo"}.get(s, s)
    return s if s in ORDEN else None


def maximo(*vals):
    vals = [v for v in vals if v]
    return max(vals, key=lambda x: ORDEN[x]) if vals else None


def ub(v):
    if v is None:
        return None
    s = str(v).strip()
    if s.endswith(".0"):
        s = s[:-2]
    return s.zfill(6) if s.isdigit() else None


def leer(path, hoja, col_ub, cols):
    """Devuelve {ubigeo: {nombre: valor}} leyendo filas cuyo col_ub sea un ubigeo."""
    wb = openpyxl.load_workbook(os.path.join(RAW, path), read_only=True, data_only=True)
    ws = wb[hoja] if hoja else wb.worksheets[0]
    out = {}
    for r in ws.iter_rows(values_only=True):
        u = ub(r[col_ub]) if len(r) > col_ub else None
        if not u:
            continue
        out[u] = {k: r[i] for k, i in cols.items()}
    return out


# ---------------------------------------------------------------- pobreza INEI
def pobreza_inei():
    cache = os.path.join(RAW, "inei_pobreza_2018_anexo1.json")
    if os.path.exists(cache) and json.load(open(cache)).get("ilegibles") is not None:
        return json.load(open(cache))
    import pdfplumber
    rx = re.compile(r"^(\d{6})\s+(.+?)\s+(\d{1,3}(?: \d{3})*)\s+(\d{1,3},\d)\s+(\d{1,3},\d)"
                    r"\s+(\d+)\s+(\d{1,3}(?: \d{3})*)$")
    rx_cola = re.compile(r"^(\d{6})\s.*?\s(\d{1,2},\d)\s+(\d{1,3},\d)\s+(\d+)\s+(\d{1,3}(?: \d{3})*)$")
    rows, pages, ilegibles = {}, [], []
    with pdfplumber.open(os.path.join(RAW, "inei_mapa_pobreza_2018_Libro.pdf")) as p:
        for i in range(40, 100):
            t = p.pages[i].extract_text() or ""
            if "Anexo N° 1" not in t[:40]:
                continue
            pages.append(i + 1)
            for ln in t.split("\n"):
                m = rx.match(ln.strip())
                if m:
                    rows[m[1]] = dict(
                        nombre=m[2], pob2020=int(m[3].replace(" ", "")),
                        inf=float(m[4].replace(",", ".")), sup=float(m[5].replace(",", ".")),
                        grupo=int(m[6]), rank=int(m[7].replace(" ", "")))
                    continue
                # nombres largos se superponen a la columna de población en el PDF:
                # se recupera sólo el intervalo (población = None)
                m2 = rx_cola.match(ln.strip())
                if m2:
                    rows[m2[1]] = dict(nombre=None, pob2020=None,
                                       inf=float(m2[2].replace(",", ".")),
                                       sup=float(m2[3].replace(",", ".")), grupo=int(m2[4]),
                                       rank=int(m2[5].replace(" ", "")), poblacion_ilegible=True)
                elif re.match(r"^\d{6}\s", ln.strip()):
                    ilegibles.append(ln.strip())
    data = {"paginas_pdf": [pages[0], pages[-1]], "distritos": rows, "ilegibles": ilegibles}
    json.dump(data, open(cache, "w"), ensure_ascii=False)
    return data


# ---------------------------------------------------------------- geometría
GEO_PNUD = ["undp_distritos_inei2025_0.geojson", "undp_distritos_inei2025_1000.geojson"]
GEO_PNUD_URL = ("https://geosmarthosting.undp.org/arcgis/rest/services/Hosted/"
                "Distritos_INEI_2025_IDE_2024/FeatureServer/0")


def _features():
    """Límites INEI 2025 (1 891 distritos) del servicio ArcGIS del PNUD; si no están
    descargados, cae al repositorio juaneladio/peru-geojson (INEI 2016, MPL-2.0)."""
    if all(os.path.exists(os.path.join(RAW, f)) for f in GEO_PNUD):
        fs = []
        for f in GEO_PNUD:
            fs += json.load(open(os.path.join(RAW, f)))["features"]
        return "pnud", [(f["properties"]["ubigeo"], f["geometry"],
                         (f["properties"]["distrito"], f["properties"]["provincia"],
                          f["properties"]["departamen"])) for f in fs]
    src = json.load(open(os.path.join(RAW, "peru_distrital_simple.geojson")))
    return "juaneladio", [(f["properties"]["IDDIST"], f["geometry"],
                           (f["properties"]["NOMBDIST"], f["properties"]["NOMBPROV"],
                            f["properties"]["NOMBDEP"])) for f in src["features"]]


def geo(tol):
    origen, feats = _features()
    dist, sin_geom = [], []
    for u, gj, nom in feats:
        if not gj:  # la fuente trae algunos distritos sin geometría
            sin_geom.append(u)
            continue
        g = shape(gj)
        s = g.simplify(tol, preserve_topology=True)
        polys = [s] if isinstance(s, Polygon) else list(getattr(s, "geoms", []))
        anillos = []
        for pg in polys:
            if pg.is_empty or not isinstance(pg, Polygon):
                continue
            ring = [[round(x, 3), round(y, 3)] for x, y in pg.exterior.coords]
            dedup = [ring[0]] + [c for a, c in zip(ring, ring[1:]) if c != a]
            if len(dedup) >= 4:
                anillos.append(dedup)
        if not anillos:  # distrito diminuto: conservar su rectángulo envolvente
            x0, y0, x1, y1 = [round(v, 3) for v in g.bounds]
            anillos = [[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]]
        dist.append({"ubigeo": str(u).zfill(6), "poligonos": anillos, "_nombre": nom})
    return origen, dist, sin_geom


def main():
    # ---- geometría: buscar la tolerancia más fina que deje el archivo ≤ 1.5 MB
    for tol in (0.001, 0.0015, 0.002, 0.003, 0.004, 0.005, 0.008):
        origen, dist, sin_geom = geo(tol)
        if origen == "pnud":
            fuente = ("Límites distritales INEI 2025 (capa 'Distritos_INEI_2025_IDE_2024', "
                      "servicio ArcGIS público alojado por el PNUD)")
            url, lic = GEO_PNUD_URL, ("Datos públicos del INEI; el servicio del PNUD no declara "
                                      "una licencia explícita (verificar antes de redistribuir). "
                                      "Alternativa con licencia MPL-2.0: juaneladio/peru-geojson.")
        else:
            fuente = "Límites INEI 2016 vía juaneladio/peru-geojson (peru_distrital_simple.geojson)"
            url, lic = "https://github.com/juaneladio/peru-geojson", "MPL-2.0"
        out = {"meta": {
            "fuente": fuente, "url": url, "licencia": lic,
            "simplificacion": f"descarga con maxAllowableOffset=0.0005 + shapely simplify "
                              f"(Douglas-Peucker) tolerancia {tol} grados (~{tol*111000:.0f} m), "
                              "preserve_topology=True; coordenadas a 3 decimales; sólo anillo "
                              "exterior (sin huecos)",
            "n_distritos": len(dist), "sin_geometria_en_fuente": sin_geom,
            "advertencia": "Límites censales/referenciales, no límites legales. La simplificación "
                           "puede dejar pequeños huecos o solapes entre vecinos.",
        }, "distritos": [{k: v for k, v in d.items() if k != "_nombre"} for d in dist]}
        txt = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
        if len(txt.encode()) <= 1_500_000:
            break
    open(os.path.join(OUT, "distritos_geo.json"), "w").write(txt)
    geo_ub = {d["ubigeo"]: d["_nombre"] for d in dist}
    print(f"geo: tol={tol} {len(dist)} distritos {len(txt.encode())/1e6:.2f} MB")

    # ---- CENEPRED
    inu = leer("x_fen_lluvias_13_excel/Tabla 1_Nivel Riesgo Inundación.xlsx", None, 0,
               {"dep": 1, "prov": 2, "dist": 3, "nivel": 18, "pob2017": 19, "pobr": 9})
    mm = leer("x_fen_lluvias_13_excel/Tabla2_Nivel de riesgo por movimientos en masa.xlsx", None, 0,
              {"dep": 1, "prov": 2, "dist": 3, "nivel": 19, "pob2017": 20})
    t_inu = leer("x_trimestral_103_tabla/Dist_Riesgo_Inundacion_PPVerano2027_ActOc.xlsx", None, 0,
                 {"nivel": 32})
    t_mm = leer("x_trimestral_103_tabla/Dist_Riesgo_MMasa_PPVerano2027_ActOct.xlsx", None, 0,
                {"nivel": 32})
    dh = leer("x_deficit_2026_27_set_16_excel/Tabla_ER_Deficit_Hidrico_2026_2027_ActSet2026.xlsx",
              "BDatos", 0, {"dep": 1, "prov": 2, "dist": 3, "nivel": 19})
    sfen = leer("x_sequia_fen_8_excel/Tabla_niveles_riesgo_sequias_fen.xlsx", "BD_ER_Sequias", 3,
                {"nivel": 9})
    hel = leer("x_heladas_15_excel/Anexo1_Nivel de riesgo por heladas_poblacion.xlsx",
               "Riesgo_Heladas_Poblacion", 0, {"nivel": 16})
    fri = leer("x_heladas_15_excel/Anexo4_Nivel de riesgo por friajes_poblacion.xlsx",
               "Riesgo_Friajes_Poblacion", 0, {"nivel": 16})
    pob = pobreza_inei()
    pdist = pob["distritos"]

    F = {
        "cenepred_fen_lluvias_2026": {"nombre": "CENEPRED — Estudio de escenarios de riesgo por inundaciones y "
                          "movimientos en masa ante lluvias intensas asociadas al Fenómeno El Niño "
                          "(actualizado con Informe Técnico N° 69-2026/SENAMHI-DMA-SPC)",
                "fecha": "2026-06-26", "url": f"{SIGRID}/documento/22169",
                "tabla": f"{SIGRID}/storage/escenario_climatico_llu/13_excel.zip"},
        "cenepred_lluvias_efm2027": {"nombre": "CENEPRED — Escenario de riesgo por lluvias, periodo enero–marzo 2027 "
                           "(actualización octubre 2026)",
                 "fecha": "2026-10", "url": f"{SIGRID}/documento/23278",
                 "tabla": f"{SIGRID}/storage/escenario_trimestral/103_tabla.zip"},
        "cenepred_deficit_hidrico_2026_27": {"nombre": "CENEPRED — Estudio de escenario de riesgo por déficit hídrico para el "
                         "periodo de lluvias 2026-2027 (actualización setiembre)",
               "fecha": "2026-09-25", "url": f"{SIGRID}/documento/22787",
               "tabla": f"{SIGRID}/storage/escenario_climatico_llu/16_excel.zip"},
        "cenepred_sequias_fen_2026": {"nombre": "CENEPRED — Estudio de escenario de riesgo por sequías asociadas al "
                           "Fenómeno El Niño (Informe Técnico N° 79-2026/SENAMHI-DMA-SPC)",
                 "fecha": "2026-07-30", "url": f"{SIGRID}/documento/22312",
                 "tabla": f"{SIGRID}/storage/escenario_sequia/8_excel.zip"},
        "cenepred_heladas_friaje_2024": {"nombre": "CENEPRED — Escenarios de riesgo por heladas y friajes en el marco del "
                         "Plan Multisectorial 2025-2027 (riesgo de la población)",
               "fecha": "2024-06-17", "url": f"{SIGRID}/documento/17665",
               "tabla": f"{SIGRID}/storage/escenario_climatico_bt/15_excel.zip"},
        "inei_mapa_pobreza_2018": {"nombre": "INEI — Mapa de pobreza monetaria provincial y distrital 2018 "
                           "(Anexo N° 1)", "fecha": "2020-02",
                 "url": "https://www.inei.gob.pe/media/MenuRecursivo/publicaciones_digitales/"
                        "Est/Lib1718/Libro.pdf"},
    }

    todos = sorted(set(inu) | set(mm) | set(dh) | set(geo_ub))
    out_d = []
    for u in todos:
        base = inu.get(u) or mm.get(u) or dh.get(u) or {}
        nom = (base.get("dist"), base.get("prov"), base.get("dep"))
        if not nom[0] and u in geo_ub:
            nom = geo_ub[u]
        # población
        if u in pdist and pdist[u]["pob2020"]:
            pobl = {"valor": pdist[u]["pob2020"], "anio": 2020,
                    "fuente": "INEI, población proyectada a 2020 (Mapa de pobreza 2018, Anexo N° 1)",
                    "estado": "verificado"}
        elif (inu.get(u) or {}).get("pob2017") is not None:
            pobl = {"valor": int(inu[u]["pob2017"]), "anio": 2017,
                    "fuente": "INEI Censo 2017 (POB_2017) según tabla CENEPRED FEN 2026",
                    "estado": "referencial"}
        else:
            pobl = {"valor": None, "anio": None, "fuente": None, "estado": "sin_dato"}
        c17 = (inu.get(u) or mm.get(u) or {}).get("pob2017")
        # pobreza
        if u in pdist:
            p = pdist[u]
            pobr = {"valor": round((p["inf"] + p["sup"]) / 2, 1), "anio": 2018,
                    "ic95": [p["inf"], p["sup"]],
                    "fuente": "INEI Mapa de pobreza 2018; valor = punto medio del IC 95 %",
                    "estado": "verificado"}
        else:
            pobr = {"valor": None, "anio": 2018, "fuente": "INEI Mapa de pobreza 2018 "
                    "(distrito no listado: creado después o agrupado)", "estado": "sin_dato"}
        # lluvias FEN
        ni, nm = nivel((inu.get(u) or {}).get("nivel")), nivel((mm.get(u) or {}).get("nivel"))
        n = maximo(ni, nm)
        lluv = {"nivel": n or "sin dato",
                "fuente": "cenepred_fen_lluvias_2026" if n else None,
                "estado": "verificado" if n else "sin_dato",
                "detalle": {"inundacion": ni or "sin dato", "movimientos_en_masa": nm or "sin dato",
                            "regla": "nivel = máximo entre inundación y movimientos en masa",
                            "verano_2027_inundacion": nivel((t_inu.get(u) or {}).get("nivel")) or "sin dato",
                            "verano_2027_movimientos_en_masa": nivel((t_mm.get(u) or {}).get("nivel")) or "sin dato"}}
        nd = nivel((dh.get(u) or {}).get("nivel"))
        seq = {"nivel": nd or "sin dato", "fuente": "cenepred_deficit_hidrico_2026_27" if nd else None,
               "estado": "verificado" if nd else "sin_dato",
               "detalle": {"sequias_fen_jul2026": nivel((sfen.get(u) or {}).get("nivel")) or "sin dato"}}
        nh, nf = nivel((hel.get(u) or {}).get("nivel")), nivel((fri.get(u) or {}).get("nivel"))
        nhf = maximo(nh, nf)
        hf = {"nivel": nhf or "sin dato", "fuente": "cenepred_heladas_friaje_2024" if nhf else None,
              "estado": "verificado" if nhf else "sin_dato",
              "detalle": {"heladas": nh or "no evaluado", "friaje": nf or "no evaluado",
                          "regla": "nivel = máximo entre heladas y friaje; 'no evaluado' = fuera "
                                   "del ámbito del estudio (no significa riesgo bajo)"}}
        out_d.append({"ubigeo": u, "distrito": nom[0], "provincia": nom[1], "departamento": nom[2],
                      "poblacion": pobl,
                      "poblacion_censo_2017": {"valor": int(c17) if c17 is not None else None,
                                               "fuente": "INEI Censo 2017 según tabla CENEPRED FEN 2026",
                                               "estado": "referencial" if c17 is not None else "sin_dato"},
                      "pobreza_monetaria_pct": pobr,
                      "riesgo": {"lluvias_fen": lluv, "sequia": seq, "heladas_friaje": hf},
                      "tiene_geometria": u in geo_ub})

    cnt = {k: Counter(d["riesgo"][k]["nivel"] for d in out_d) for k in ("lluvias_fen", "sequia", "heladas_friaje")}
    cruzan = sum(1 for d in out_d if d["tiene_geometria"])
    meta = {
        "titulo": "Riesgo por distrito ante El Niño 2026-27 (lluvias, sequía, heladas/friaje)",
        "generado": "2026-12-01", "script": "etl/riesgo_distritos.py",
        "fuentes": [{"id": k, **v} for k, v in F.items()],
        "nota_fuente": "en cada distrito, riesgo.*.fuente es el id de meta.fuentes",
        "conteos_por_nivel": {k: dict(v) for k, v in cnt.items()},
        "n_distritos": len(out_d), "n_con_geometria": cruzan,
        "n_geometria_sin_riesgo": len(set(geo_ub) - set(inu) - set(mm)),
        "estados": {"verificado": "leído en la tabla oficial (CENEPRED/INEI) descargada",
                    "referencial": "dato oficial tomado de una tabla secundaria",
                    "sin_dato": "la fuente no lo trae; no se imputa"},
        "advertencias": [
            "Los niveles son ESCENARIOS de riesgo (probabilidad × vulnerabilidad) elaborados por "
            "CENEPRED; no son pronósticos de daño ni de que ocurra un desastre.",
            "lluvias_fen: estudio FEN de junio 2026 (máximo entre inundación y movimientos en masa). "
            "En 'detalle' se agrega el escenario trimestral enero–marzo 2027 (oct-2026), que es más "
            "reciente y puede diferir.",
            "sequia: déficit hídrico 2026-27 (act. set-2026). En 'detalle' va el estudio de sequías "
            "asociadas al FEN (jul-2026), con otra metodología.",
            "heladas_friaje: estudio de 2024 (PMA 2025-2027), no específico de El Niño; heladas "
            "cubre sierra y friaje cubre selva; el resto queda 'sin dato'.",
            "CENEPRED también usa 'muy bajo'; se conserva tal cual (no se recodifica).",
            "Población principal: proyección INEI a 2020 (no es la más reciente); también se "
            "incluye Censo 2017 tal como lo trae CENEPRED.",
            "Pobreza: punto medio del intervalo de confianza al 95 % del Mapa de pobreza 2018; "
            "los intervalos son amplios en distritos pequeños.",
            "Algunos distritos pueden figurar en el riesgo sin polígono (ver n_con_geometria).",
        ]}
    open(os.path.join(OUT, "riesgo_distritos.json"), "w").write(
        json.dumps({"meta": meta, "distritos": out_d}, ensure_ascii=False, separators=(",", ":")))
    print("riesgo:", len(out_d), "distritos; con geometría:", cruzan)
    print("INEI pobreza parseados:", len(pdist), "págs", pob["paginas_pdf"])
    for k, v in cnt.items():
        print(k, dict(v))
    top = sorted((d for d in out_d if d["riesgo"]["lluvias_fen"]["nivel"] == "muy alto"),
                 key=lambda d: -(d["poblacion"]["valor"] or 0))[:15]
    for d in top:
        r = d["riesgo"]["lluvias_fen"]["detalle"]
        print(d["ubigeo"], d["distrito"], d["provincia"], d["departamento"], d["poblacion"]["valor"],
              "inu", r["inundacion"], "mm", r["movimientos_en_masa"])


if __name__ == "__main__":
    sys.exit(main())
