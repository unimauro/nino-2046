"""Plan de mitigación por departamento → ciudades → distritos más afectados (El Niño 2026-27 y después).

Une lo que ya está en el repo, sin inventar cifras:
- site/data/riesgo_regiones.json   niveles por mes y departamento (síntesis propia: lluvias, sequía, ríos bajos, dengue)
- site/data/riesgo_distritos.json  escenarios de riesgo CENEPRED por distrito, pobreza INEI 2018, población 2020
- site/data/plan_ayuda.json        acciones por peligro con fuente y estado
- site/data/migracion.json         reasentamiento (Ley 29869) y agua de Lima
- site/data/verano.json            temperatura del mar por análogos (estimación propia)
y agrega pocas fuentes nuevas (prensa: El Peruano, Gestión, etc.), cada una con su estado.

Dos plazos: (A) 2027 = temporada dic-2026 → nov-2027; (B) 2028 en adelante = adaptación.

Distritos más afectados: dentro de las provincias de cada ciudad principal, se ordena por
  puntaje = población 2020 × (n.º de peligros CENEPRED en «muy alto» + 0.3 × n.º en «alto»)
usando solo los peligros que importan en esa zona (costa: lluvias; sierra: lluvias, sequía, heladas;
selva: lluvias, sequía, friaje). Lluvias = nivel del estudio FEN de jun-2026 (máximo entre inundación y
huaicos); el escenario ene–mar 2027 (oct-2026) va aparte en cada distrito. Máximo 8 distritos por departamento, repartidos entre sus ciudades.

Estados: verificado (leído en la fuente oficial o calculado sobre su tabla), referencial (prensa o fuente
secundaria), proyección propia (síntesis o estimación de este sitio), sin_dato.

Uso: ~/.venvs/nino-2046/bin/python etl/mitigacion.py
Salidas: site/data/mitigacion.json y site/pdf/plan-mitigacion.pdf
"""
from __future__ import annotations

import datetime as dt
import json
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "site" / "data"
SALIDA_JSON = DATOS / "mitigacion.json"
SALIDA_PDF = RAIZ / "site" / "pdf" / "plan-mitigacion.pdf"

RREG = json.loads((DATOS / "riesgo_regiones.json").read_text())
RDIST = json.loads((DATOS / "riesgo_distritos.json").read_text())
AYUDA = json.loads((DATOS / "plan_ayuda.json").read_text())
MIGRA = json.loads((DATOS / "migracion.json").read_text())
VERANO = json.loads((DATOS / "verano.json").read_text())

HOY = "2026-12-01"
NIV = {"muy bajo": 0, "bajo": 1, "medio": 2, "alto": 3, "muy alto": 4}
NIVEL_MES = RREG["meta"]["niveles"]  # sin señal, vigilar, alto, muy alto
MESES = RREG["meta"]["meses"]
MES_C = {"01": "ene", "02": "feb", "03": "mar", "04": "abr", "05": "may", "06": "jun", "07": "jul", "08": "ago",
         "09": "set", "10": "oct", "11": "nov", "12": "dic"}

# ------------------------------------------------------------------ fuentes (id → nombre, url, estado)
F = {
    "cenepred_fen": ("CENEPRED — Escenarios de riesgo por lluvias asociadas a El Niño (jun-2026) y escenario ene–mar 2027 (oct-2026)",
                     "https://sigrid.cenepred.gob.pe/sigridv3/documento/22169", "verificado"),
    "cenepred_verano": ("CENEPRED — Escenario de riesgo por lluvias, verano 2027 (ago-2026)",
                        "https://sigrid.cenepred.gob.pe/sigridv3/documento/22390/descargar", "verificado"),
    "cenepred_sequia": ("CENEPRED — Escenario de riesgo por sequías asociadas a El Niño (jul-2026)",
                        "https://sigrid.cenepred.gob.pe/sigridv3/documento/22312/descargar", "verificado"),
    "cenepred_deficit": ("CENEPRED — Escenario de riesgo por déficit hídrico 2026-2027 (act. set-2026)",
                         "https://sigrid.cenepred.gob.pe/sigridv3/documento/22787", "verificado"),
    "cenepred_heladas": ("CENEPRED — Escenarios de riesgo por heladas y friaje (PMA 2025-2027)",
                         "https://sigrid.cenepred.gob.pe/sigridv3/documento/17665", "verificado"),
    "inei_pobreza": ("INEI — Mapa de pobreza distrital 2018 (población proyectada 2020)",
                     "https://www.inei.gob.pe/media/MenuRecursivo/publicaciones_digitales/Est/Lib1718/Libro.pdf", "verificado"),
    "indeci_congreso": ("INDECI — Exposición ante la Comisión de Vivienda del Congreso (17-mar-2026)",
                        "https://www3.congreso.gob.pe/Docs/comisiones2025/vivienda/files/indeci/indeci-17-03-2026_vf_2.pdf", "verificado"),
    "mef_pp0068": ("MEF — Atención de emergencias y reducción del riesgo ante El Niño (25-sep-2026)",
                   "https://www.mef.gob.pe/contenidos/presu_publ/capacita/2026/25092026_Atencion_emergencias_reduccion_riesgo_desastres_Fenomeno_El_Nino.pdf", "verificado"),
    "ops_sitrep": ("OPS/OMS — Reporte de Situación Regional N.° 1, Fenómeno El Niño (sep-2026)",
                   "https://www.paho.org/sites/default/files/2026/09/sitrep-1-paho-fenomenonino-11sept-2026-es.pdf", "verificado"),
    "cdc_dengue": ("CDC (EE. UU.) — MMWR 73(4): brote de dengue en el Perú, 2023",
                   "https://www.cdc.gov/mmwr/volumes/73/wr/mm7304a4.htm", "verificado"),
    "defensoria_227": ("Defensoría del Pueblo — Informe Defensorial N.° 227 (vaciante amazónica 2024)",
                       "https://sinia.minam.gob.pe/sites/default/files/archivos/public/docs/Informe-defensorial-n.%C2%B0-227-.pdf", "verificado"),
    "ds_heladas": ("DS N.° 009-2025-PCM — Plan Multisectorial ante Heladas y Friaje 2025-2027",
                   "https://busquedas.elperuano.pe/api/visor_html/2363371-1", "verificado"),
    "caf_9798": ("CAF — El Fenómeno El Niño 1997-1998, Vol. V Perú",
                 "https://dipecholac.net/docs/files/996-publicacion-caf-peru-nino-97-98.pdf", "verificado"),
    "ley_29869": ("Ley 29869 de reasentamiento poblacional (copia FAOLEX)",
                  "https://faolex.fao.org/docs/pdf/per113598.pdf", "verificado"),
    "aquafondo": ("Aquafondo (2016), Riesgos hídricos de Lima (MINAM-SINIA)",
                  "https://sinia.minam.gob.pe/sites/default/files/archivos/public/docs/estudio_riesgos_hidricos.pdf", "verificado"),
    "enfen_14": ("ENFEN — Comunicado Oficial N.° 14-2026",
                 "https://sinia.minam.gob.pe/sites/default/files/archivos/public/docs/Comunicado_Of_ENFEN%20N%C2%B0%2014-2026_0.pdf", "verificado"),
    # prensa / secundarias
    "mvcs_55": ("El Peruano, 8-sep-2026 — 55 puntos críticos (MVCS)",
                "https://elperuano.pe/noticia/304254-gobierno-intervendra-55-puntos-criticos-ante-el-fenomeno-el-nino", "referencial"),
    "midagri_800": ("El Peruano — Alistan paquete de S/ 800 millones para mitigar impactos de El Niño (MIDAGRI)",
                    "https://elperuano.pe/noticia/302676-alistan-paquete-de-s-800-millones-para-mitigar-impactos-de-el-nino", "referencial"),
    "sunass_1322": ("El Peruano — El Niño: las EPS podrán usar S/ 1,322 millones en prevención",
                    "https://www.elperuano.pe/noticia/301545-el-nino-las-eps-podran-usar-s-1322-mllns-en-prevencion", "referencial"),
    "sunass_101": ("Gestión — El Niño pone en riesgo más de 100 infraestructuras de agua potable en el norte (Sunass)",
                   "https://gestion.pe/economia/el-nino-pone-en-riesgo-mas-de-100-infraestructuras-de-agua-potable-en-el-norte-alerta-sunass-noticia/", "referencial"),
    "sunass_sequia": ("Gestión — Sunass: en zonas en riesgo de sequía la prioridad del agua será el consumo humano",
                      "https://gestion.pe/economia/sunass-en-zonas-en-riesgo-de-sequia-prioridad-del-agua-sera-el-consumo-humano-noticia/", "referencial"),
    "sac": ("Agraria.pe — Seguro Agrícola Catastrófico (hasta S/ 1,000 por ha)",
            "https://agraria.pe/index.php/noticias/midagri-mantiene-activo-el-seguro-agricola-ante-eventos-clim-41299", "referencial"),
    "agrorural": ("El Peruano, 17-feb-2026 — AGRO RURAL: protección de ganado ante heladas y friaje",
                  "https://elperuano.pe/noticia/289421-estado-protegera-a-mas-de-2-millones-de-cabezas-de-ganado", "referencial"),
    "bono_pesca": ("El Peruano, 19-nov-2026 — Bono de S/ 1,500 a pescadores artesanales",
                   "https://elperuano.pe/noticia/309335-gobierno-dara-bonos-de-s-1500-a-pescadores-artesanales-afectados-por-fenomeno-el-nino", "referencial"),
    "produce_emerg": ("El Peruano, 23-ago-2026 — Emergencia en pesca y acuicultura (DS 012-2026-PRODUCE)",
                      "https://elperuano.pe/noticia/303097-gobierno-declara-en-emergencia-por-120-dias-a-pesca-y-acuicultura-ante-el-nino", "referencial"),
    "anchoveta_2027": ("Infomercado — Anchoveta repuntaría en mayo de 2027 (PRODUCE)",
                       "https://infomercado.pe/anchoveta-repuntaria-en-mayo-de-2027-y-produce-alista-bonos-a-pescadores/", "referencial"),
    "minsa_alerta": ("Gestión, 22-oct-2026 — MINSA emite alerta epidemiológica por El Niño",
                     "https://gestion.pe/peru/minsa-emite-alerta-epidemiologica-por-riesgos-sanitarios-relacionados-al-fenomeno-el-nino-noticia/", "referencial"),
    "hidro_81": ("Minería & Energía — CENEPRED incluye hidroeléctricas en su mapa de riesgo (81 centrales en riesgo muy alto)",
                 "https://mineriaenergia.com/?p=67619", "referencial"),
    "minem_elec": ("MINEM — Empresas eléctricas del Estado refuercen prevención y respuesta ante El Niño",
                   "https://www.gob.pe/institucion/minem/noticias/1359839-minem-dispone-que-empresas-electricas-del-estado-refuercen-acciones-de-prevencion-y-respuesta-por-el-fenomeno-de-el-nino", "referencial"),
    "reconstruccion": ("Gestión, 15-mar-2023 — Reconstrucción con Cambios: drenaje pluvial al 1 %",
                       "https://gestion.pe/economia/sin-contar-emergencia-actual-reconstruccion-con-cambios-cuesta-casi-s-51000-millones-noticia/", "referencial"),
    "pna": ("Gestión — Perú aprueba Plan Nacional de Adaptación al Cambio Climático hacia el 2050",
            "https://gestion.pe/peru/peru-aprueba-plan-nacional-de-adaptacion-al-cambio-climatico-hacia-el-2050-noticia/", "referencial"),
    "mango": ("FreshPlaza — Un Niño extremo costaría al agro exportador cerca de US$ 1,500 millones en 2026-2027",
              "https://www.freshplaza.com/oceania/article/9875296/extreme-el-nino-could-cost-peru-s-agricultural-export-sector-nearly-1-5-billion-in-losses-in-2026-2027/", "referencial"),
    "gestion_lluvias": ("Gestión, 31-oct-2026 — El Niño mantendrá intensidad hasta febrero de 2027: qué regiones tendrán más lluvias",
                        "https://gestion.pe/peru/el-nino-mantendra-intensidad-hasta-febrero-de-2027-que-regiones-tendran-mas-lluvias-noticia/", "referencial"),
    "senamhi_avisos": ("SENAMHI — Avisos meteorológicos (página oficial; seguir el aviso vigente)",
                       "https://www.senamhi.gob.pe/?p=aviso-meteorologico", "referencial"),
    # propias
    "riesgo_regiones": ("Este sitio — Riesgo por mes y departamento (site/data/riesgo_regiones.json)",
                        "https://unimauro.github.io/nino-2046/data/riesgo_regiones.json", "proyección propia"),
    "verano": ("Este sitio — Temperatura del mar en la costa por análogos (site/data/verano.json)",
               "https://unimauro.github.io/nino-2046/data/verano.json", "proyección propia"),
}


def fuente(fid, estado=None):
    n, u, e = F[fid]
    return {"fuente_id": fid, "url": u, "estado": estado or e}  # nombre completo en meta.fuentes


def accion(texto, quien, cuando, fid, costo=None, costo_fid=None, base="de la fuente", estado=None):
    """base: 'de la fuente' = la acción la propone la fuente; 'síntesis propia' = la arma este sitio apoyándose en ella."""
    a = {"accion": texto, "quien": quien, "cuando": cuando}
    if costo:
        c = fuente(costo_fid or fid)
        a["costo_ref"] = {"texto": costo, **c}
    else:
        a["costo_ref"] = {"texto": "sin dato de costo específico", "estado": "sin_dato"}
    a.update(fuente(fid, estado))
    a["base"] = base
    if base == "síntesis propia" and a["estado"] == "verificado":
        a["nota"] = "La fuente respalda la idea; el detalle por departamento es síntesis propia."
    return a


# ------------------------------------------------------------------ zonas y ciudades
COSTA = {"TUMBES", "PIURA", "LAMBAYEQUE", "LA LIBERTAD", "ANCASH", "LIMA", "CALLAO", "ICA"}
COSTA_SUR = {"AREQUIPA", "MOQUEGUA", "TACNA"}
SELVA = {"LORETO", "UCAYALI", "MADRE DE DIOS", "SAN MARTIN", "AMAZONAS"}
NORTE_AGUA = {"TUMBES", "PIURA", "LAMBAYEQUE", "LA LIBERTAD", "ANCASH"}  # Sunass: 101 infraestructuras
MIDAGRI_540 = {"TUMBES", "PIURA", "LAMBAYEQUE", "LA LIBERTAD", "ANCASH", "LIMA", "ICA", "AREQUIPA"}
PESCA = {"TUMBES", "PIURA", "LAMBAYEQUE", "LA LIBERTAD", "ANCASH", "LIMA", "CALLAO", "ICA", "AREQUIPA", "MOQUEGUA", "TACNA"}
PRIORIDAD = ["TUMBES", "PIURA", "LAMBAYEQUE", "LA LIBERTAD", "ANCASH", "LIMA", "CALLAO", "ICA", "PUNO", "CUSCO",
             "APURIMAC", "AYACUCHO", "HUANCAVELICA", "AREQUIPA", "MOQUEGUA", "TACNA", "LORETO", "UCAYALI",
             "MADRE DE DIOS"]

# ciudad principal → provincias que la contienen (nombres como en la tabla CENEPRED)
CIUDADES = {
    "TUMBES": [("Tumbes", ["TUMBES"]), ("Zarumilla", ["ZARUMILLA"]), ("Zorritos", ["CONTRALMIRANTE VILLAR"])],
    "PIURA": [("Piura y Castilla", ["PIURA"]), ("Sullana", ["SULLANA"]), ("Paita", ["PAITA"]), ("Talara", ["TALARA"]),
              ("Chulucanas", ["MORROPON"]), ("Sechura", ["SECHURA"])],
    "LAMBAYEQUE": [("Chiclayo", ["CHICLAYO"]), ("Lambayeque", ["LAMBAYEQUE"]), ("Ferreñafe", ["FERREÑAFE"])],
    "LA LIBERTAD": [("Trujillo", ["TRUJILLO"]), ("Chepén", ["CHEPEN"]), ("Pacasmayo", ["PACASMAYO"]),
                    ("Ascope", ["ASCOPE"]), ("Virú", ["VIRU"])],
    "ANCASH": [("Chimbote y Nuevo Chimbote", ["SANTA"]), ("Huaraz", ["HUARAZ"]), ("Casma", ["CASMA"]), ("Huarmey", ["HUARMEY"])],
    "LIMA": [("Lima Metropolitana", ["LIMA"]), ("Huacho", ["HUAURA"]), ("Cañete", ["CAÑETE"]), ("Huaral", ["HUARAL"]),
             ("Chosica-Huarochirí", ["HUAROCHIRI"])],
    "CALLAO": [("Callao", ["CALLAO"])],
    "ICA": [("Ica", ["ICA"]), ("Chincha", ["CHINCHA"]), ("Pisco", ["PISCO"]), ("Nasca", ["NASCA"])],
    "AREQUIPA": [("Arequipa", ["AREQUIPA"]), ("Valle del Colca (Caylloma)", ["CAYLLOMA"]), ("Camaná", ["CAMANA"])],
    "MOQUEGUA": [("Moquegua", ["MARISCAL NIETO"]), ("Ilo", ["ILO"])],
    "TACNA": [("Tacna", ["TACNA"]), ("Candarave", ["CANDARAVE"])],
    "PUNO": [("Puno", ["PUNO"]), ("Juliaca", ["SAN ROMAN"]), ("Azángaro", ["AZANGARO"]), ("Ilave-Juli", ["EL COLLAO", "CHUCUITO"])],
    "CUSCO": [("Cusco", ["CUSCO"]), ("Sicuani", ["CANCHIS"]), ("Espinar", ["ESPINAR"]), ("Santo Tomás", ["CHUMBIVILCAS"])],
    "APURIMAC": [("Abancay", ["ABANCAY"]), ("Andahuaylas", ["ANDAHUAYLAS"]), ("Chalhuanca", ["AYMARAES"])],
    "AYACUCHO": [("Huamanga", ["HUAMANGA"]), ("Puquio", ["LUCANAS"]), ("Huanta", ["HUANTA"])],
    "HUANCAVELICA": [("Huancavelica", ["HUANCAVELICA"]), ("Lircay", ["ANGARAES"]), ("Castrovirreyna", ["CASTROVIRREYNA"])],
    "LORETO": [("Iquitos", ["MAYNAS"]), ("Yurimaguas", ["ALTO AMAZONAS"]), ("Contamana", ["UCAYALI"]),
               ("Caballococha", ["MARISCAL RAMON CASTILLA"])],
    "UCAYALI": [("Pucallpa", ["CORONEL PORTILLO"]), ("Atalaya", ["ATALAYA"])],
    "MADRE DE DIOS": [("Puerto Maldonado", ["TAMBOPATA"])],
    "AMAZONAS": [("Chachapoyas", ["CHACHAPOYAS"]), ("Bagua", ["BAGUA"])],
    "CAJAMARCA": [("Cajamarca", ["CAJAMARCA"]), ("Jaén", ["JAEN"])],
    "HUANUCO": [("Huánuco", ["HUANUCO"]), ("Tingo María", ["LEONCIO PRADO"])],
    "JUNIN": [("Huancayo", ["HUANCAYO"]), ("La Oroya", ["YAULI"]), ("Satipo", ["SATIPO"])],
    "PASCO": [("Cerro de Pasco", ["PASCO"])],
    "SAN MARTIN": [("Tarapoto", ["SAN MARTIN"]), ("Moyobamba", ["MOYOBAMBA"])],
}


def zona(dep):
    if dep in COSTA:
        return "costa"
    if dep in SELVA:
        return "selva"
    return "sierra"


PELIGROS_ZONA = {"costa": ["lluvias"], "sierra": ["lluvias", "sequia", "heladas"], "selva": ["lluvias", "sequia", "friaje"]}
NOMBRE_P = {"lluvias": "lluvias, inundaciones y huaicos", "sequia": "falta de agua (déficit hídrico)",
            "heladas": "heladas", "friaje": "friaje"}


# ------------------------------------------------------------------ distritos
def niveles_distrito(x):
    r = x["riesgo"]
    lf = r["lluvias_fen"]
    det = lf.get("detalle") or {}
    ll = lf["nivel"] if lf["nivel"] in NIV else None  # estudio FEN jun-2026 (nivel principal del sitio)
    hf = (r["heladas_friaje"].get("detalle") or {})
    return {
        "lluvias": ll,
        "sequia": r["sequia"]["nivel"] if r["sequia"]["nivel"] in NIV else None,
        "heladas": hf.get("heladas") if hf.get("heladas") in NIV else None,
        "friaje": hf.get("friaje") if hf.get("friaje") in NIV else None,
    }


DIST = defaultdict(list)
for x in RDIST["distritos"]:
    DIST[x["departamento"]].append(x)


def puntaje(x, relevantes):
    nv = niveles_distrito(x)
    ma = sum(1 for p in relevantes if nv[p] == "muy alto")
    al = sum(1 for p in relevantes if nv[p] == "alto")
    pob = x["poblacion"]["valor"] or 0
    return pob * (ma + 0.3 * al), ma, al, nv


def ficha_distrito(x, relevantes):
    s, ma, al, nv = puntaje(x, relevantes)
    pel = [{"peligro": NOMBRE_P[p], "nivel": nv[p]} for p in relevantes if nv[p] in ("alto", "muy alto")]
    nivel = "muy alto" if ma else ("alto" if al else "medio o menor")
    return {
        "ubigeo": x["ubigeo"], "nombre": x["distrito"].title(), "provincia": x["provincia"].title(),
        "poblacion": x["poblacion"]["valor"], "poblacion_anio": 2020,
        "pobreza_pct": x["pobreza_monetaria_pct"]["valor"],
        "peligros": pel, "nivel": nivel,
        "lluvias_ene_mar_2027": {k: (x["riesgo"]["lluvias_fen"].get("detalle") or {}).get(f"verano_2027_{k}")
                                 for k in ("inundacion", "movimientos_en_masa")},
        "estado": "verificado",
        "_s": s,
    }


def conteos_dep(dep):
    out = {}
    for p in ["lluvias", "sequia", "heladas", "friaje"]:
        ds = [x for x in DIST[dep] if niveles_distrito(x)[p] == "muy alto"]
        out[p] = {"distritos_muy_alto": len(ds), "poblacion_2020": sum(x["poblacion"]["valor"] or 0 for x in ds)}
    return out


# ------------------------------------------------------------------ peligros por departamento
def meses_txt(arr, umbral=2):
    idx = [i for i, v in enumerate(arr) if v >= umbral]
    if not idx:
        return None
    a, b = MESES[idx[0]], MESES[idx[-1]]
    return f"{MES_C[a[5:]]}-{a[:4]} a {MES_C[b[5:]]}-{b[:4]}"


def peligros_2027(dep, reg, cont):
    out = []
    nm = RREG["meta"]["peligros"]
    for p in ["lluvias", "sequia", "rios_bajos", "dengue"]:
        arr = reg["niveles"][p]
        mx = max(arr)
        if mx == 0:
            continue
        out.append({"peligro": nm[p]["nombre"], "nivel_max": NIVEL_MES[mx], "meses_alto": meses_txt(arr) or "solo «vigilar»",
                    "regla": nm[p]["regla"], "tipo": "síntesis propia (no es el pronóstico oficial)",
                    **fuente("riesgo_regiones", "proyección propia" if nm[p]["estado"] == "proyección propia" else "referencial")})
    for p, fid in [("lluvias", "cenepred_fen"), ("sequia", "cenepred_deficit"), ("heladas", "cenepred_heladas"), ("friaje", "cenepred_heladas")]:
        c = cont[p]
        if c["distritos_muy_alto"]:
            out.append({"peligro": f"{NOMBRE_P[p].capitalize()} — escenario CENEPRED",
                        "nivel_max": "muy alto",
                        "meses_alto": {"lluvias": "dic-2026 a abr-2027", "sequia": "dic-2026 a mar-2027",
                                       "heladas": "may a ago-2027", "friaje": "may a ago-2027"}[p],
                        "cifra": f"{c['distritos_muy_alto']} distritos en riesgo muy alto ({c['poblacion_2020']:,} hab. en 2020)",
                        "tipo": "escenario oficial de riesgo (no es pronóstico de daño)",
                        **fuente(fid, "verificado"),
                        "nota": "Conteo propio sobre la tabla oficial; meses típicos del peligro (síntesis propia)."})
    if reg.get("temperatura_mar"):
        t = reg["temperatura_mar"]
        r_ = max(v for v in t["rapido"] if v is not None)
        e_ = max(v for v in t["extra"] if v is not None)
        out.append({"peligro": "Mar más caliente (calor en la costa)",
                    "nivel_max": "muy alto" if r_ >= 27 else ("alto" if e_ >= 27 else "vigilar"),
                    "meses_alto": "dic-2026 a abr-2027",
                    "cifra": f"Mar frente a la costa: hasta {r_:.1f} °C si El Niño se apaga rápido y {e_:.1f} °C si sigue como 1983/1998",
                    "tipo": "estimación propia por análogos (el pronóstico oficial es el de ENFEN)",
                    **fuente("riesgo_regiones", "proyección propia"),
                    "nota": "Temperatura del aire: sin pronóstico oficial numérico por ciudad; seguir los avisos de SENAMHI (sin_dato)."})
    if dep in PESCA:
        out.append({"peligro": "Pesca: anchoveta y pesca artesanal", "nivel_max": "afectada", "meses_alto": "dic-2026 a jul-2027",
                    "cifra": "Pesca y acuicultura en emergencia desde el 23-ago-2026 (DS 012-2026-PRODUCE); PRODUCE estima que la anchoveta repunte hacia may-2027",
                    "tipo": "medida oficial reportada por la prensa", **fuente("produce_emerg")})
    return out


# ------------------------------------------------------------------ riesgos por ciudad
def riesgos_ciudad(dep, reg, provs, nombre):
    ds = [x for x in DIST[dep] if x["provincia"] in provs]
    pob = sum(x["poblacion"]["valor"] or 0 for x in ds)
    nv = [niveles_distrito(x) for x in ds]

    def pob_ma(p):
        return sum((x["poblacion"]["valor"] or 0) for x, n in zip(ds, nv) if n[p] == "muy alto")

    mx = {p: max(reg["niveles"][p]) for p in reg["niveles"]}
    z = zona(dep)
    R = {"poblacion_2020": pob, "distritos": len(ds),
         "exposicion_cenepred": {NOMBRE_P[p]: pob_ma(p) for p in ["lluvias", "sequia", "heladas", "friaje"] if pob_ma(p)},
         }
    # agua
    if mx["lluvias"] >= 2 and dep in NORTE_AGUA:
        R["agua"] = {"nivel": "alto", "texto": "Las lluvias y huaicos pueden romper captaciones y tuberías y enturbiar el agua: cortes de días. Sunass ubicó 101 infraestructuras de agua y desagüe en riesgo en el norte.", **fuente("sunass_101")}
    elif mx["sequia"] >= 2:
        R["agua"] = {"nivel": "alto" if mx["sequia"] == 3 else "medio", "texto": "Menos lluvia de diciembre a marzo: menos agua en manantiales, reservorios y ríos; la prioridad legal es el consumo humano.", **fuente("sunass_sequia")}
    elif dep in ("LIMA", "CALLAO"):
        R["agua"] = {"nivel": "medio", "texto": "Lima y Callao dependen del Rímac, Chillón y Lurín. Las represas de altura guardan unos 4.7 meses de consumo (cálculo propio sobre Aquafondo). Un huaico en el Rímac puede cortar la planta de La Atarjea por horas o días.", **fuente("aquafondo"), "nota": "El riesgo de corte por huaico es síntesis propia (antecedente: 2017)."}
    elif mx["rios_bajos"] >= 2:
        R["agua"] = {"nivel": "alto", "texto": "Con ríos muy bajos, comunidades ribereñas pierden su fuente de agua y su vía de transporte (en 2024 faltaron agua y alimentos en 102 comunidades aisladas de Loreto).", **fuente("defensoria_227")}
    else:
        R["agua"] = {"nivel": "sin_dato", "texto": "No se encontró un escenario oficial de agua potable para esta ciudad.", "estado": "sin_dato"}
    # alimentos
    if dep in MIDAGRI_540 and mx["lluvias"] >= 2:
        R["alimentos"] = {"nivel": "alto", "texto": "Riesgo para arroz, limón, mango y otros cultivos del norte por lluvia, calor y plagas; MIDAGRI ubicó ~540 puntos críticos en 8 regiones de la costa. Si se corta la Panamericana, sube el precio en los mercados.", **fuente("midagri_800"), "nota": "La subida de precios es síntesis propia (antecedentes 1998, 2017, 2023); sin cifra oficial para 2027."}
    elif mx["sequia"] >= 2:
        R["alimentos"] = {"nivel": "alto", "texto": "Agricultura de secano (papa, quinua, pastos) y ganado altoandino expuestos a la sequía; CENEPRED cuenta 170,284 ha de secano y 1.13 millones de alpacas en distritos de riesgo muy alto (todo el país).", **fuente("cenepred_sequia")}
    elif mx["rios_bajos"] >= 2:
        R["alimentos"] = {"nivel": "alto", "texto": "La vaciante encarece y retrasa el transporte fluvial de alimentos y combustible.", **fuente("defensoria_227")}
    elif dep in PESCA:
        R["alimentos"] = {"nivel": "medio", "texto": "Menos anchoveta y pesca artesanal; ingresos de pescadores en riesgo.", **fuente("produce_emerg")}
    else:
        R["alimentos"] = {"nivel": "sin_dato", "texto": "Sin escenario oficial de abastecimiento para esta ciudad.", "estado": "sin_dato"}
    # salud
    if mx["dengue"] >= 2:
        R["salud"] = {"nivel": "alto", "texto": "Dengue tras las lluvias (mar–jun). En 2023 Piura tuvo 130 y Lambayeque 115 muertes por dengue; el 54 % de los fallecidos eran adultos mayores.", **fuente("cdc_dengue")}
    elif mx["dengue"] == 1:
        R["salud"] = {"nivel": "medio", "texto": "Vigilar dengue en mar–jun; en 2026 los casos ya subían en el país (71,256 hasta la semana 40, según prensa).", **fuente("minsa_alerta")}
    elif z == "sierra":
        R["salud"] = {"nivel": "medio", "texto": "Heladas (may–ago): infecciones respiratorias y neumonía en niños y adultos mayores; con sequía, noches más frías.", **fuente("ds_heladas")}
    elif mx["rios_bajos"] >= 2:
        R["salud"] = {"nivel": "alto", "texto": "Comunidades aisladas sin atención: se necesitan brigadas médicas.", **fuente("defensoria_227")}
    else:
        R["salud"] = {"nivel": "sin_dato", "texto": "Sin escenario oficial de salud específico.", "estado": "sin_dato"}
    # calor
    if reg.get("temperatura_mar"):
        R["calor"] = {"nivel": "alto" if max(v for v in reg["temperatura_mar"]["rapido"] if v) >= 27 else "medio",
                      "texto": "Mar más caliente y noches calurosas en verano; sin pronóstico oficial numérico de temperatura del aire por ciudad.",
                      **fuente("riesgo_regiones", "proyección propia")}
    # energía
    R["energia"] = {"nivel": "sin_dato", "texto": "No hay un pronóstico oficial de cortes por ciudad. A nivel nacional, CENEPRED (según prensa) ubica 81 centrales hidroeléctricas en riesgo muy alto por huaicos y deslizamientos.", **fuente("hidro_81"), "estado": "sin_dato"}
    return R


# ------------------------------------------------------------------ acciones
def lista_d(ds, n=4):
    return ", ".join(d["nombre"] for d in ds[:n])


def acciones_2027(dep, reg, cont, top):
    mx = {p: max(reg["niveles"][p]) for p in reg["niveles"]}
    A = []
    tl = [d for d in top if any(p["peligro"].startswith("lluvias") for p in d["peligros"])]
    if mx["lluvias"] >= 2 or cont["lluvias"]["distritos_muy_alto"] >= 10:
        A.append(accion(f"Limpiar cauces y quebradas y reforzar defensas en los puntos críticos, empezando por los distritos en riesgo muy alto ({lista_d(tl) or 'ver lista CENEPRED'}).",
                        "Gobierno regional y municipalidades; MVCS e INDECI apoyan", "dic-2026 a ene-2027 (antes del pico de feb–mar)",
                        "cenepred_verano", "S/ 25.5 millones para 55 puntos en 8 regiones (cifra nacional, no por departamento)", "mvcs_55", base="síntesis propia"))
        A.append(accion("Ubicar refugios y rutas de evacuación, y probar las alertas al celular (SISMATE) con simulacros.",
                        "Municipalidades e INDECI", "dic-2026 a feb-2027", "indeci_congreso"))
        A.append(accion("Ejecutar ya el presupuesto de prevención (PP 0068): a set-2026 iba en 45 % a nivel nacional.",
                        "Gobierno regional y municipalidades; MEF supervisa", "dic-2026 a mar-2027", "mef_pp0068"))
    if dep in NORTE_AGUA and mx["lluvias"] >= 2:
        A.append(accion("Proteger captaciones, plantas y tuberías de agua; tener cisternas, cloro y repuestos listos para cortes.",
                        "EPS de agua (con Sunass y OTASS), municipalidades", "dic-2026 a abr-2027", "sunass_101",
                        "Las EPS del país pueden usar hasta S/ 1,322 millones de sus reservas para prevención", "sunass_1322", base="síntesis propia"))
    if dep in MIDAGRI_540 and mx["lluvias"] >= 2:
        A.append(accion("Proteger canales, bocatomas y drenes agrícolas; registrar a los productores para el Seguro Agrícola Catastrófico.",
                        "MIDAGRI, Agro Rural, juntas de usuarios", "dic-2026 a abr-2027", "midagri_800",
                        "Paquete MIDAGRI de S/ 800 millones (nacional, ~540 puntos críticos)", "midagri_800", base="síntesis propia"))
    if mx["dengue"] >= 1:
        A.append(accion("Eliminar criaderos de zancudo y poner larvicida en el agua guardada ANTES de las lluvias; preparar triaje para fiebre.",
                        "DIRESA/GERESA, municipalidades, familias", "dic-2026 a jun-2027", "cdc_dengue"))
    if mx["sequia"] >= 2 or cont["sequia"]["distritos_muy_alto"] >= 5:
        A.append(accion("Rehabilitar reservorios, canales y riego; cosechar y guardar agua; almacenar forraje para el ganado.",
                        "MIDAGRI, gobierno regional, juntas de usuarios y comunidades", "dic-2026 a mar-2027", "cenepred_sequia"))
        A.append(accion("Dar prioridad al agua para consumo humano y tener cisternas para los centros poblados sin fuente.",
                        "EPS, municipalidades, ANA", "dic-2026 a nov-2027", "sunass_sequia"))
        A.append(accion("Inscribir y reportar pérdidas al Seguro Agrícola Catastrófico (hasta S/ 1,000 por ha).",
                        "MIDAGRI (FOGASA), agencias agrarias", "ene a may-2027", "sac", "Hasta S/ 1,000 por hectárea", "sac"))
    if cont["heladas"]["distritos_muy_alto"] or cont["friaje"]["distritos_muy_alto"]:
        A.append(accion("Preparar la temporada de heladas y friaje 2027: cobertizos, kits veterinarios, kits de abrigo y vacunas para niños y adultos mayores.",
                        "MIDAGRI-Agro Rural, MIMP, MINSA, gobierno regional (Plan Multisectorial 2025-2027)", "mar a ago-2027", "ds_heladas",
                        "En 2026, Agro Rural: 3,766 cobertizos y 17,805 kits veterinarios (nacional)", "agrorural", base="síntesis propia"))
    if mx["rios_bajos"] >= 2:
        A.append(accion("Hacer la lista de comunidades nativas que pueden quedar aisladas y llevar agua, alimentos y brigadas médicas antes de la vaciante.",
                        "Gobierno regional (COER), municipalidades, MINSA, FF. AA.", "may a nov-2027", "defensoria_227"))
    if dep in PESCA:
        A.append(accion("Pagar a tiempo el bono a pescadores artesanales y ordenar la pesca de especies que llegan con el mar caliente.",
                        "PRODUCE, con IMARPE", "dic-2026 a jul-2027", "bono_pesca", "S/ 1,500 por pescador (2 × S/ 750), ~60,000 pescadores (nacional)", "bono_pesca"))
    if reg.get("temperatura_mar"):
        A.append(accion("Seguir los avisos de calor de SENAMHI: agua segura, sombra y horarios en colegios y trabajo al aire libre.",
                        "Municipalidades, MINEDU (UGEL), MINSA", "dic-2026 a abr-2027", "senamhi_avisos", base="síntesis propia",
                        estado="referencial"))
    return A


def acciones_2028(dep, reg, cont):
    mx = {p: max(reg["niveles"][p]) for p in reg["niveles"]}
    z = zona(dep)
    A = []
    if mx["lluvias"] >= 2 or cont["lluvias"]["distritos_muy_alto"] >= 10:
        A.append(accion("Construir drenaje pluvial y soluciones integrales en quebradas, no solo reponer lo dañado.",
                        "ANIN, gobierno regional y municipalidades", "2028 en adelante", "reconstruccion",
                        base="síntesis propia"))
        A.append(accion("Reasentar a quienes viven en zonas de muy alto riesgo no mitigable, con tierra segura, servicios antes de mudarse y cerca del trabajo; impedir que se vuelva a ocupar la zona.",
                        "Municipalidad (declara la zona), CENEPRED, PCM", "2028 en adelante", "ley_29869"))
        A.append(accion("Cuidar las cuencas y cauces antes de que llueva: según la CAF, es lo que más reduce daños.",
                        "ANA, gobierno regional", "permanente", "caf_9798"))
    if mx["sequia"] >= 2 or z == "sierra":
        A.append(accion("Obras de mediano plazo para no depender solo de la lluvia: qochas, reservorios, riego tecnificado, proteger bofedales y cabeceras de cuenca.",
                        "MIDAGRI (Sierra Azul), MINAM, gobierno regional y comunidades", "2028 en adelante", "cenepred_sequia"))
    if cont["heladas"]["distritos_muy_alto"] or cont["friaje"]["distritos_muy_alto"]:
        A.append(accion("Viviendas y escuelas abrigadas (aislamiento térmico) y cobertizos permanentes en los distritos de heladas y friaje muy alto, en vez de repartir kits cada año.",
                        "MVCS, MINEDU, MIDAGRI, gobierno regional", "2028 en adelante", "ds_heladas", base="síntesis propia"))
    if mx["rios_bajos"] >= 2:
        A.append(accion("Política de Estado para vaciantes cada vez más largas: registro de comunidades, rutas alternas y agua segura.",
                        "Estado en su conjunto (no precisa entidad)", "2028 en adelante", "defensoria_227"))
    if mx["dengue"] >= 1:
        A.append(accion("Vigilancia y control del zancudo todo el año, no solo en emergencia.",
                        "MINSA, DIRESA, municipalidades", "permanente", "cdc_dengue", base="síntesis propia"))
    if dep in PESCA:
        A.append(accion("Adaptar la pesca a un mar más caliente: pesca de especies de oportunidad, crédito y venta para pescadores artesanales.",
                        "PRODUCE, IMARPE", "2028 en adelante", "produce_emerg", base="síntesis propia"))
    if dep in ("LIMA", "CALLAO"):
        A.append(accion("Ampliar el almacenamiento y las fuentes de agua de Lima (represas de altura, pozos, reúso) para resistir cortes y años secos.",
                        "Sedapal, MVCS, ANA", "2028 en adelante", "aquafondo", base="síntesis propia"))
    A.append(accion("Aplicar las medidas del Plan Nacional de Adaptación (agua, agricultura, pesca, salud, bosques) en el plan regional.",
                    "Gobierno regional, MINAM", "2028 en adelante", "pna", base="síntesis propia"))
    A.append(accion("Energía: no se encontró un plan oficial por región para la baja de agua en hidroeléctricas; pedir a MINEM/COES el escenario 2027-2028.",
                    "MINEM, COES", "2028 en adelante", "minem_elec", base="síntesis propia", estado="sin_dato"))
    return A


# ------------------------------------------------------------------ armado
def construir():
    regs = {d["id"]: d for d in RREG["departamentos"]}
    deps = []
    for dep in PRIORIDAD + [d for d in regs if d not in PRIORIDAD]:
        reg = regs[dep]
        z = zona(dep)
        rel = PELIGROS_ZONA[z]
        cont = conteos_dep(dep)
        ciudades = CIUDADES.get(dep, [])
        # candidatos por ciudad
        cand = {}
        for nom, provs in ciudades:
            fs = [ficha_distrito(x, rel) for x in DIST[dep] if x["provincia"] in provs]
            fs = [f for f in fs if f["_s"] > 0]
            fs.sort(key=lambda f: -f["_s"])
            cand[nom] = fs
        # reparto round-robin por puntaje, máx. 8
        elegidos = {nom: [] for nom, _ in ciudades}
        total = 0
        ronda = 0
        while total < 8 and any(len(cand[n]) > ronda for n in cand):
            orden = sorted([n for n in cand if len(cand[n]) > ronda], key=lambda n: -cand[n][ronda]["_s"])
            for n in orden:
                if total >= 8:
                    break
                elegidos[n].append(cand[n][ronda])
                total += 1
            ronda += 1
        top = sorted([f for v in elegidos.values() for f in v], key=lambda f: -f["_s"])
        ciud_out = []
        for nom, provs in ciudades:
            ds = elegidos[nom]
            for f in ds:
                f.pop("_s", None)
            ciud_out.append({"nombre": nom, "provincias": [p.title() for p in provs],
                             "distritos_mas_afectados": ds,
                             "nota_distritos": None if ds else "Ningún distrito de esta provincia figura en riesgo alto o muy alto en los peligros evaluados para la zona.",
                             "riesgos": riesgos_ciudad(dep, reg, provs, nom)})
        for f in top:
            f.pop("_s", None)
        d2017 = reg["danos_2017"]
        deps.append({
            "id": dep, "nombre": reg["nombre"], "zona": z, "prioridad": dep in PRIORIDAD,
            "poblacion": reg["poblacion"],
            "referencia_2017": {k: d2017.get(k) for k in ("damnificados", "afectados", "fallecidos", "viviendas_destruidas_inhabitables")}
            | {"estado": d2017.get("estado"), "fuente": "INDECI, Compendio Estadístico 2017 (vía riesgo_regiones.json)"},
            "peligros_evaluados_para_distritos": [NOMBRE_P[p] for p in rel],
            "cenepred_muy_alto": cont,
            "peligros_2027": peligros_2027(dep, reg, cont),
            "ciudades": ciud_out,
            "acciones_2027": acciones_2027(dep, reg, cont, top),
            "acciones_2028_mas": acciones_2028(dep, reg, cont),
        })

    nac_cont = {p: {"distritos_muy_alto": sum(d["cenepred_muy_alto"][p]["distritos_muy_alto"] for d in deps),
                    "poblacion_2020": sum(d["cenepred_muy_alto"][p]["poblacion_2020"] for d in deps)}
                for p in ["lluvias", "sequia", "heladas", "friaje"]}
    nacional = {
        "pronostico_oficial": [
            {"texto": "El ENFEN mantiene la «Alerta de El Niño Costero». Para el verano 2026-2027 espera lluvias sobre lo normal en la costa norte y central, y bajo lo normal en la sierra sur.", **fuente("enfen_14")},
            {"texto": "Según la prensa (31-oct-2026), las lluvias seguirían sobre lo normal en la costa norte, costa central y sierra norte occidental; normales o bajo lo normal en la sierra sur oriental, la sierra centro-oriental y la Amazonía, con mayor déficit en la región del Titicaca.", **fuente("gestion_lluvias")},
            {"texto": "Comunicado ENFEN N.° 21-2026 (30-nov): magnitud extraordinaria hasta febrero y fuerte hasta mayo; El Niño costero seguiría hasta julio de 2027. No se pudo abrir el comunicado original en esta revisión: tomado del resumen del propio sitio.", "fuente": "ENFEN N.° 21-2026 (vía plan_ayuda.json)", "url": "https://www.gob.pe/institucion/senamhi/colecciones/1308-comunicados-enfen", "estado": "referencial"},
            {"texto": "Desde el 1-sep-2026 (DS 124-2026-PCM) hay 893 distritos en emergencia por peligro inminente de lluvias; en agosto, 607 distritos por déficit hídrico.", **fuente("ops_sitrep")},
        ],
        "cenepred_muy_alto_total": nac_cont,
        "cenepred_muy_alto_nota": "Suma propia de distritos en riesgo muy alto en las tablas CENEPRED (lluvias = estudio FEN jun-2026). Es la población total de esos distritos, no la población directamente expuesta.",
        "acciones_2027": [
            accion("Comisión Nacional de Gestión del Riesgo de El Niño: coordinar a los ministerios y priorizar los distritos de riesgo muy alto.", "PCM", "dic-2026 a nov-2027", "midagri_800"),
            accion("Tener ayuda humanitaria en almacenes adelantados (Arequipa y Lambayeque) y especialistas listos para desplegarse.", "INDECI", "dic-2026 a abr-2027", "indeci_congreso"),
            accion("Mantener abiertos los establecimientos de salud (633 de 8,714 ya afectados por lluvias en 2026).", "MINSA y gobiernos regionales", "dic-2026 a jun-2027", "ops_sitrep"),
            accion("Revisar el riesgo de las hidroeléctricas y las líneas de transmisión, y tener respaldo térmico.", "MINEM, COES, empresas eléctricas", "dic-2026 a nov-2027", "minem_elec", base="síntesis propia"),
            accion("No abrir temporadas de anchoveta con muchos juveniles; reabrir cuando IMARPE confirme la recuperación.", "PRODUCE, IMARPE", "dic-2026 a jul-2027", "anchoveta_2027"),
        ],
        "acciones_2028_mas": [
            accion("Prevención antes que reconstrucción: en 1997-98, aun gastando el 4 % del gasto público en mitigación, los daños llegaron a US$ 3,500 millones.", "MEF, PCM, gobiernos regionales", "2028 en adelante", "caf_9798"),
            accion("Plan Nacional de Adaptación hacia 2050: medidas en agua, agricultura, pesca y acuicultura, bosques y salud (el número exacto de medidas difiere según la versión).", "MINAM y sectores", "2028 en adelante", "pna"),
            accion("Preparar las ciudades que reciben población desplazada, no solo los lugares que se dejan.", "MVCS, gobiernos regionales", "2028 en adelante", "ley_29869", base="síntesis propia"),
        ],
        "contexto_adicional": [
            {"texto": "El agro exportador podría perder cerca de US$ 1,500 millones en 2026-2027; el mango, la caída más fuerte (178,595 t esperadas frente a 557,440 habituales).", **fuente("mango"), "nota": "Cifra no confirmada en una segunda fuente."},
            {"texto": "CENEPRED (según prensa) ubica 81 centrales hidroeléctricas en riesgo muy alto por huaicos y deslizamientos en 13 departamentos, y 11 en riesgo muy alto de inundación.", **fuente("hidro_81")},
        ],
    }

    meta = {
        "titulo": "Plan de mitigación ante El Niño 2026-27 y después: por departamento, ciudad y distrito",
        "fecha": HOY,
        "script": "etl/mitigacion.py",
        "plazos": {"2027": "temporada El Niño dic-2026 → nov-2027", "2028_mas": "adaptación ante Niños más frecuentes y mar más caliente"},
        "estados": {"verificado": "Leído en la fuente oficial o calculado sobre su tabla.",
                    "referencial": "Prensa o fuente secundaria (incluye notas de El Peruano y Andina).",
                    "proyección propia": "Síntesis o estimación de este sitio; no es pronóstico oficial.",
                    "sin_dato": "No hay dato o no se encontró una fuente que lo respalde."},
        "metodo": ("Distritos: dentro de cada ciudad principal (sus provincias), puntaje = población 2020 × (n.º de peligros CENEPRED "
                   "en «muy alto» + 0.3 × n.º en «alto»), con los peligros de la zona (costa: lluvias; sierra: lluvias, sequía, heladas; "
                   "selva: lluvias, sequía, friaje). Lluvias = nivel del estudio FEN de jun-2026 (máximo entre inundación y huaicos); "
                   "el escenario ene–mar 2027 (oct-2026) se muestra aparte en cada distrito. "
                   "Máximo 8 distritos por departamento, repartidos por turnos entre las ciudades. Las acciones marcadas «síntesis propia» "
                   "las arma este sitio a partir de la fuente citada; las marcadas «de la fuente» las propone la fuente misma."),
        "advertencias": [
            "Este plan es una síntesis ciudadana; no reemplaza los planes oficiales (PCM, INDECI, CENEPRED, gobiernos regionales).",
            "Los niveles de CENEPRED son escenarios de riesgo (peligro × vulnerabilidad), no pronósticos de daño.",
            "Los niveles por mes (riesgo_regiones) son síntesis propia de este sitio, no el pronóstico oficial del ENFEN.",
            "Costos: casi todos son cifras nacionales tomadas de la prensa; no hay presupuesto oficial por departamento o ciudad (sin_dato).",
            "Temperatura del aire por ciudad: sin pronóstico oficial numérico (sin_dato). La del mar es estimación propia por análogos.",
            "Energía: no se encontró un escenario oficial de cortes por región (sin_dato).",
            "Población: proyección INEI 2020; pobreza: Mapa INEI 2018 (intervalos amplios en distritos pequeños).",
            "Heladas y friaje: estudio CENEPRED de 2024 (no específico de El Niño).",
            "Los niveles de agua, alimentos, salud y calor por ciudad los asigna este sitio (síntesis propia); el estado indica la calidad de la fuente del texto.",
            "Los costos de referencia son cifras nacionales; no deben dividirse ni sumarse por departamento.",
        ],
        "notas_campos": {
            "distritos_mas_afectados": "Niveles y población leídos en CENEPRED (escenarios 2024-2026) e INEI (población 2020, pobreza 2018): estado verificado. El orden es cálculo propio.",
            "riesgos.exposicion_cenepred": "Población total (2020) de los distritos en riesgo muy alto según CENEPRED, no la población directamente expuesta. Cálculo propio sobre la tabla oficial.",
            "riesgos.*.nivel": "Síntesis propia: el nivel lo asigna este sitio; el texto se apoya en la fuente (fuente_id) y su estado.",
            "fuente_id": "Ver meta.fuentes para el nombre completo.",
        },
        "fuentes": [{"id": k, "nombre": v[0], "url": v[1], "estado": v[2]} for k, v in F.items()],
    }
    return {"meta": meta, "nacional": nacional, "departamentos": deps}


# ------------------------------------------------------------------ PDF
def pdf(data):
    import matplotlib
    from pathlib import Path as _P
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    from xml.sax.saxutils import escape

    # mismos estilos que etl/informes.py (copiados, no importados: aquel módulo corre la simulación al importarse)
    FUENTES = _P(matplotlib.get_data_path()) / "fonts" / "ttf"
    pdfmetrics.registerFont(TTFont("DV", str(FUENTES / "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("DVB", str(FUENTES / "DejaVuSans-Bold.ttf")))
    pdfmetrics.registerFont(TTFont("DVI", str(FUENTES / "DejaVuSans-Oblique.ttf")))
    pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB", italic="DVI", boldItalic="DVB")
    TINTA, TENUE = "#1b2733", "#5a6b7a"
    ST = {
        "titulo": ParagraphStyle("titulo", fontName="DVB", fontSize=24, leading=29, textColor=TINTA, spaceAfter=8),
        "subt": ParagraphStyle("subt", fontName="DV", fontSize=13, leading=17, textColor=TENUE, spaceAfter=14),
        "h1": ParagraphStyle("h1", fontName="DVB", fontSize=14.5, leading=18, textColor=TINTA, spaceBefore=6, spaceAfter=6),
        "h2": ParagraphStyle("h2", fontName="DVB", fontSize=11, leading=14, textColor=TINTA, spaceBefore=8, spaceAfter=4),
        "p": ParagraphStyle("p", fontName="DV", fontSize=9.6, leading=13.6, textColor=TINTA, spaceAfter=5),
        "nota": ParagraphStyle("nota", fontName="DV", fontSize=8.3, leading=11.3, textColor=TENUE, spaceAfter=4),
        "aviso": ParagraphStyle("aviso", fontName="DV", fontSize=10, leading=14.2, textColor=TINTA),
        "celda": ParagraphStyle("celda", fontName="DV", fontSize=8.2, leading=10.6, textColor=TINTA),
        "celdab": ParagraphStyle("celdab", fontName="DVB", fontSize=8.2, leading=10.6, textColor=TINTA),
    }
    ANCHO = A4[0] - 3.6 * cm
    PIE = "Elaborado por Unimauro · unimauro.github.io · Creemos en el Amor de los Seres Humanos"
    ETQ = {"verificado": "V", "referencial": "R", "proyección propia": "P", "sin_dato": "S/D"}

    def P_(t, s="p"):
        return Paragraph(t, ST[s])

    def tabla(filas, anchos):
        datos = [[P_(str(c), "celdab" if i == 0 else "celda") for c in fila] for i, fila in enumerate(filas)]
        t = Table(datos, colWidths=[a * cm for a in anchos], hAlign="LEFT", repeatRows=1)
        est = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, 0), 0.8, colors.HexColor("#8a99a8")),
               ("LINEBELOW", (0, -1), (-1, -1), 0.5, colors.HexColor("#c5cfd8")),
               ("TOPPADDING", (0, 0), (-1, -1), 2.6), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.6)]
        for i in range(1, len(filas), 2):
            est.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#f2f5f8")))
        t.setStyle(TableStyle(est))
        return t

    def caja(contenido, fondo="#fff6df", borde="#e0b84a"):
        t = Table([[contenido]], colWidths=[ANCHO])
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(fondo)),
                               ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor(borde)),
                               ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                               ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
        return t

    def pie(canvas, doc):
        canvas.saveState()
        canvas.setFont("DV", 7.6)
        canvas.setFillColor(colors.HexColor(TENUE))
        canvas.drawString(1.8 * cm, 1.1 * cm, PIE)
        canvas.drawRightString(A4[0] - 1.8 * cm, 1.1 * cm, f"pág. {doc.page}")
        canvas.setStrokeColor(colors.HexColor("#c5cfd8"))
        canvas.line(1.8 * cm, 1.45 * cm, A4[0] - 1.8 * cm, 1.45 * cm)
        canvas.restoreState()

    e = escape
    fuentes_idx = {f["url"]: i + 1 for i, f in enumerate(data["meta"]["fuentes"])}

    def ref(o):
        n = fuentes_idx.get(o.get("url"))
        return f"[{n}] {ETQ.get(o.get('estado'), '?')}" if n else ETQ.get(o.get("estado"), "?")

    H = [P_("Plan de mitigación ante El Niño", "titulo"),
         P_("Por departamento, ciudad y distrito · 2027 y desde 2028 · versión del " + data["meta"]["fecha"], "subt"),
         caja(P_("<b>Cómo leer este plan.</b> Es una síntesis ciudadana hecha con datos oficiales (CENEPRED, INEI, ENFEN, INDECI, "
                 "MINSA, PRODUCE, MIDAGRI, Sunass) y prensa. No reemplaza los planes oficiales. Cada dato lleva su fuente [n] y su estado: "
                 "<b>V</b> verificado en la fuente oficial · <b>R</b> referencial (prensa) · <b>P</b> proyección o síntesis propia · "
                 "<b>S/D</b> sin dato. Los niveles de CENEPRED son escenarios de riesgo, no pronósticos de daño.", "aviso")),
         Spacer(1, 10), P_("Lo que dice el pronóstico oficial", "h1")]
    for c in data["nacional"]["pronostico_oficial"]:
        H.append(P_(f"• {e(c['texto'])} <font color='{TENUE}'>{ref(c)}</font>"))
    n = data["nacional"]["cenepred_muy_alto_total"]
    H += [P_("Distritos en riesgo muy alto (CENEPRED, todo el país)", "h2"),
          tabla([["Peligro", "Distritos", "Habitantes (2020)"]] +
                [[NOMBRE_P[p].capitalize(), f"{n[p]['distritos_muy_alto']:,}", f"{n[p]['poblacion_2020']:,}"] for p in n], [7, 3, 4]),
          P_(e(data["nacional"]["cenepred_muy_alto_nota"]) + " Un distrito puede estar en más de un peligro.", "nota"),
          P_("Acciones nacionales · 2027", "h2")]
    for a in data["nacional"]["acciones_2027"]:
        H.append(P_(f"• {e(a['accion'])} <i>({e(a['quien'])})</i> <font color='{TENUE}'>{ref(a)}</font>"))
    H.append(P_("Acciones nacionales · 2028 en adelante", "h2"))
    for a in data["nacional"]["acciones_2028_mas"]:
        H.append(P_(f"• {e(a['accion'])} <i>({e(a['quien'])})</i> <font color='{TENUE}'>{ref(a)}</font>"))

    H += [Spacer(1, 8), P_("Resumen por departamento", "h1")]
    filas = [["Departamento", "Peligros principales 2027", "Distritos muy alto (lluvias / falta de agua / heladas)"]]
    for d in data["departamentos"]:
        if not d["prioridad"]:
            continue
        pel = "; ".join(f"{p['peligro']} ({p['nivel_max']})" for p in d["peligros_2027"] if "CENEPRED" not in p["peligro"])
        c = d["cenepred_muy_alto"]
        filas.append([d["nombre"], e(pel) or "—", f"{c['lluvias']['distritos_muy_alto']} / {c['sequia']['distritos_muy_alto']} / {c['heladas']['distritos_muy_alto']}"])
    H.append(tabla(filas, [3.2, 9.6, 4.6]))

    for d in data["departamentos"]:
        if not d["prioridad"]:
            continue
        H += [PageBreak(), P_(d["nombre"], "h1"),
              P_(f"Zona: {d['zona']} · Población {d['poblacion']['valor']:,} (Censo {d['poblacion']['anio']}) · "
                 f"Peligros evaluados por distrito: {', '.join(d['peligros_evaluados_para_distritos'])}.", "nota")]
        r17 = d["referencia_2017"]
        if r17.get("damnificados"):
            H.append(P_(f"Referencia Niño Costero 2017: {r17['damnificados']:,} damnificados, {r17['afectados']:,} afectados, "
                        f"{r17['fallecidos']} fallecidos (INDECI).", "nota"))
        H.append(P_("Peligros 2027", "h2"))
        for p in d["peligros_2027"]:
            extra = p.get("cifra") or ""
            H.append(P_(f"• <b>{e(p['peligro'])}</b>: {p['nivel_max']} · {e(p['meses_alto'])}. {e(extra)} "
                        f"<font color='{TENUE}'>{ref(p)}</font>"))
        filas = [["Ciudad", "Distrito", "Hab. 2020", "Pobreza %", "Peligros (CENEPRED)"]]
        for c in d["ciudades"]:
            if not c["distritos_mas_afectados"]:
                filas.append([e(c["nombre"]), "—", "", "", "sin riesgo alto o muy alto en los peligros evaluados"])
            for x in c["distritos_mas_afectados"]:
                filas.append([e(c["nombre"]), e(x["nombre"]), f"{x['poblacion']:,}", f"{x['pobreza_pct']:.0f}" if x["pobreza_pct"] is not None else "s/d",
                              e("; ".join(f"{q['peligro']}: {q['nivel']}" for q in x["peligros"]))])
        H += [P_("Ciudades y distritos más afectados", "h2"), tabla(filas, [3.3, 3.2, 1.9, 2.0, 7.0]),
              P_("Orden: población × peligros en riesgo muy alto/alto (cálculo propio sobre tablas CENEPRED e INEI). Máx. 8 por departamento.", "nota")]
        filas = [["Ciudad", "Agua", "Alimentos", "Salud"]]
        for c in d["ciudades"]:
            R = c["riesgos"]
            filas.append([e(c["nombre"])] + [f"<b>{R[k]['nivel']}</b> {ref(R[k])}" for k in ("agua", "alimentos", "salud")])
        H += [P_("Riesgos por ciudad (nivel y fuente)", "h2"), tabla(filas, [4.4, 4.3, 4.3, 4.4])]
        c0 = d["ciudades"][0]["riesgos"] if d["ciudades"] else None
        if c0:
            for k, lab in (("agua", "Agua"), ("alimentos", "Alimentos"), ("salud", "Salud")):
                H.append(P_(f"<b>{lab}:</b> {e(c0[k]['texto'])}", "nota"))
        H.append(P_("Qué hacer en 2027", "h2"))
        filas = [["Acción", "Quién", "Cuándo", "Costo de referencia", "Fuente"]]
        for a in d["acciones_2027"]:
            filas.append([e(a["accion"]), e(a["quien"]), e(a["cuando"]), e(a["costo_ref"]["texto"]) + f" {ref(a['costo_ref'])}", ref(a) + (" · síntesis" if a["base"] != "de la fuente" else "")])
        H.append(tabla(filas, [6.4, 3.6, 2.4, 3.2, 1.8]))
        H.append(P_("Qué hacer desde 2028", "h2"))
        filas = [["Acción", "Quién", "Fuente"]]
        for a in d["acciones_2028_mas"]:
            filas.append([e(a["accion"]), e(a["quien"]), ref(a) + (" · síntesis" if a["base"] != "de la fuente" else "")])
        H.append(tabla(filas, [10.4, 5.0, 2.0]))

    H += [PageBreak(), P_("Fuentes", "h1")]
    for i, f in enumerate(data["meta"]["fuentes"], 1):
        H.append(P_(f"[{i}] {e(f['nombre'])} — {ETQ[f['estado']]} — <font color='#2d7fb8'>{e(f['url'])}</font>", "nota"))
    H.append(P_("Advertencias", "h2"))
    for a in data["meta"]["advertencias"]:
        H.append(P_("• " + e(a), "nota"))

    SALIDA_PDF.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(SALIDA_PDF), pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm, topMargin=1.6 * cm,
                            bottomMargin=2.0 * cm, title="Plan de mitigación ante El Niño", author="Unimauro",
                            subject="Síntesis ciudadana; no reemplaza los planes oficiales", creator="etl/mitigacion.py")
    doc.build(H, onFirstPage=pie, onLaterPages=pie)


def main():
    data = construir()
    SALIDA_JSON.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    print(f"{SALIDA_JSON.relative_to(RAIZ)}: {SALIDA_JSON.stat().st_size / 1024:.1f} KB, {len(data['departamentos'])} departamentos")
    pdf(data)
    print(f"{SALIDA_PDF.relative_to(RAIZ)}: {SALIDA_PDF.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
