#!/usr/bin/env python3
"""
zonas.py — genera los tres archivos de "zonas afectadas" del sitio:

  site/data/mundo.json        contornos simplificados de países (Natural Earth 110m)
  site/data/zonas_mundo.json  regiones del mundo con impacto documentado de El Niño
  site/data/zonas_peru.json   impacto, población, daños y exposición por departamento

Uso:
  ~/.venvs/nino-2046/bin/python etl/zonas.py

Solo usa la biblioteca estándar. Los insumos viven en data/raw/zonas/ (el GeoJSON de
Natural Earth se descarga si falta). Las cifras curadas (daños, ejemplos históricos)
están escritas en este archivo junto a su fuente y su estado:

  "verificado"  = la cifra se localizó en la fuente original (PDF/página oficial o
                  artículo científico) o en dos fuentes independientes coincidentes.
  "referencial" = fuente secundaria única (prensa que cita a la entidad), cifras que
                  varían entre fuentes, o atribución a El Niño discutida.
  "sin_dato"    = no se encontró cifra verificable; el valor es null.

Detalle de fuentes y limitaciones: docs/zonas.md
"""
import json
import math
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
RAW = RAIZ / "data" / "raw" / "zonas"
SALIDA = RAIZ / "site" / "data"

NE_URL = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/"
          "master/geojson/ne_110m_admin_0_countries.geojson")
NE_ARCHIVO = RAW / "ne_110m_admin_0_countries.geojson"
WIKI_POB = RAW / "wiki_departamentos_poblacion.json"

# Insumos que viven en otro repo del autor (solo lectura).
OAP = Path("/Users/unimauro/Documents/Repos/observatorio-ambiental-peruano/public/data")
QUEBRADAS = OAP / "nino" / "quebradas.json"
DEPARTAMENTOS = OAP / "peru-departamentos.geojson"

HOY = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


# --------------------------------------------------------------------------- geometría
def _dist_seg(p, a, b):
    (x, y), (x1, y1), (x2, y2) = p, a, b
    dx, dy = x2 - x1, y2 - y1
    if dx == 0 and dy == 0:
        return math.hypot(x - x1, y - y1)
    t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)))
    return math.hypot(x - (x1 + t * dx), y - (y1 + t * dy))


def douglas_peucker(pts, tol):
    """Simplificación Douglas-Peucker iterativa (en grados)."""
    if tol <= 0 or len(pts) < 5:
        return pts
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    pila = [(0, len(pts) - 1)]
    while pila:
        i, j = pila.pop()
        dmax, k = 0.0, -1
        for m in range(i + 1, j):
            d = _dist_seg(pts[m], pts[i], pts[j])
            if d > dmax:
                dmax, k = d, m
        if k >= 0 and dmax > tol:
            keep[k] = True
            pila += [(i, k), (k, j)]
    return [p for p, f in zip(pts, keep) if f]


def anillo(coords, dec, tol=0.0):
    """Redondea, simplifica y quita puntos consecutivos repetidos. Devuelve None si
    el anillo queda degenerado (< 4 vértices contando el cierre)."""
    pts = [(float(x), float(y)) for x, y, *_ in coords]
    pts = douglas_peucker(pts, tol)
    out = []
    for x, y in pts:
        p = [round(x, dec), round(y, dec)]
        if dec == 0:
            p = [int(p[0]), int(p[1])]
        if not out or out[-1] != p:
            out.append(p)
    if out and out[0] != out[-1]:
        out.append(out[0])
    return out if len(out) >= 4 else None


def exteriores(geom):
    """Anillos exteriores de un Polygon/MultiPolygon (se descartan los huecos)."""
    if geom["type"] == "Polygon":
        return [geom["coordinates"][0]]
    return [pol[0] for pol in geom["coordinates"]]


def area_centroide(ring):
    a = cx = cy = 0.0
    for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
        f = x1 * y2 - x2 * y1
        a += f
        cx += (x1 + x2) * f
        cy += (y1 + y2) * f
    a *= 0.5
    if a == 0:
        xs = [p[0] for p in ring]
        ys = [p[1] for p in ring]
        return 0.0, (sum(xs) / len(xs), sum(ys) / len(ys))
    return abs(a), (cx / (6 * a), cy / (6 * a))


def centro_poligono(pts):
    ring = pts + [pts[0]] if pts[0] != pts[-1] else pts
    _, (cx, cy) = area_centroide(ring)
    return [round(cx, 1), round(cy, 1)]


def escribir(nombre, obj):
    SALIDA.mkdir(parents=True, exist_ok=True)
    ruta = SALIDA / nombre
    ruta.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")),
                    encoding="utf-8")
    kb = ruta.stat().st_size / 1024
    print(f"  {nombre}: {kb:.1f} KB")
    return kb


# --------------------------------------------------------------------------- 1. mundo
def construir_mundo():
    if not NE_ARCHIVO.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        print("  descargando Natural Earth 110m…")
        urllib.request.urlretrieve(NE_URL, NE_ARCHIVO)
    ne = json.loads(NE_ARCHIVO.read_text(encoding="utf-8"))
    paises, n_pts = [], 0
    for f in ne["features"]:
        p = f["properties"]
        if p["ADM0_A3"] == "ATA":          # Antártida: fuera del mapa
            continue
        iso = p["ISO_A3"] if p["ISO_A3"] != "-99" else p["ADM0_A3"]
        pols = []
        for r in exteriores(f["geometry"]):
            a = anillo(r, dec=1, tol=0.04)
            if a:
                pols.append(a)
                n_pts += len(a)
        pols.sort(key=len, reverse=True)
        paises.append({"iso3": iso, "nombre": p.get("NAME_ES") or p["NAME"], "poligonos": pols})
    paises.sort(key=lambda d: d["iso3"])
    obj = {
        "meta": {
            "fuente": "Natural Earth, Admin 0 – Countries, escala 1:110m (dominio público)",
            "url": "https://www.naturalearthdata.com/downloads/110m-cultural-vectors/",
            "descarga": NE_URL,
            "generado_utc": HOY,
            "coordenadas": "[lon, lat] en grados decimales (WGS84), 1 decimal",
            "notas": [
                "Solo anillos exteriores (sin huecos); Antártida excluida.",
                "iso3 = ISO 3166-1 alfa-3; donde Natural Earth no lo trae (-99) se usa "
                "ADM0_A3: FRA, NOR y los no-ISO CYN (Chipre del Norte), SOL (Somalilandia), "
                "KOS (Kosovo).",
                "Fronteras a escala 1:110m: sirven para un mapa mundial, no para análisis.",
            ],
            "paises": len(paises),
            "vertices": n_pts,
        },
        "paises": paises,
    }
    return obj


# --------------------------------------------------------------------------- 2. zonas del mundo
F = {  # catálogo de fuentes reutilizadas
    "cpc": {"nombre": "NOAA Climate Prediction Center — ENSO Global Impacts (Warm Episode Relationships)",
            "url": "https://www.cpc.ncep.noaa.gov/products/precip/CWlink/ENSO/ENSO-Global-Impacts/"},
    "iri": {"nombre": "IRI (Columbia University) — ENSO Essentials: teleconexiones de El Niño",
            "url": "https://iri.columbia.edu/our-expertise/climate/enso/enso-essentials/"},
    "indeci2017": {"nombre": "INDECI, Compendio Estadístico 2017 – Gestión Reactiva, cap. I «Informe preliminar "
                             "sobre el Niño Costero enero-mayo 2017» (SINPAD/COEN, corte 4-jul-2017, 95.5 % procesado)",
                   "url": "https://cdn.www.gob.pe/uploads/document/file/1048401/20180227171454120200726-15599-1ptpifw.pdf"},
    "cepig2015": {"nombre": "INDECI-CEPIG (2015), Probable escenario de riesgo ante la ocurrencia del Fenómeno "
                            "El Niño extraordinario y lluvias intensas 2015-2016",
                  "url": "https://sigrid.cenepred.gob.pe/sigridv3/documento/1975/descargar"},
    "caf_ecu": {"nombre": "CAF (2000), Las lecciones de El Niño 1997-1998: Ecuador",
                "url": "https://www.dipecholac.net/docs/files/995-publicacion-caf-ecuador-nino-97-98.pdf"},
    "caf2000": {"nombre": "CAF (2000), Las lecciones de El Niño: memorias del fenómeno El Niño 1997-1998, "
                          "retos y propuestas para la región andina (US$ de 1998)",
                "url": "https://scioteca.caf.com/"},
    "cm2023": {"nombre": "Callahan, C. y Mankin, J. (2023), Persistent effect of El Niño on global economic "
                         "growth, Science 380",
               "url": "https://doi.org/10.1126/science.adf2983"},
}


def ej(evento, anio, dato, fuente, url, estado, nota=None):
    d = {"evento": evento, "anio": anio, "dato": dato, "fuente": fuente, "url": url, "estado": estado}
    if nota:
        d["nota"] = nota
    return d


# senal: consistencia de la teleconexión en los mapas NOAA CPC/IRI — "robusta" (aparece
# en casi todos los eventos fuertes) o "moderada" (aparece en parte de los eventos).
ZONAS_MUNDO = [
    dict(id="costa_norte_peru_ecuador", nombre="Costa norte del Perú y costa de Ecuador", ambito="latam",
         paises=["PER", "ECU"], tipo="lluvia_extrema", tipos=["lluvia_extrema", "pesca"],
         temporada="diciembre-abril", senal="robusta",
         poligono=[[-81.5, -8.5], [-78.6, -8.5], [-78.6, -3], [-78.8, 1.2], [-80.3, 1.2], [-81.5, -2], [-81.6, -5]],
         descripcion="El mar caliente frente a la costa dispara lluvias torrenciales, desbordes y huaicos en un desierto que no está construido para la lluvia.",
         ejemplo=ej("Niño Costero", "2017",
                    "Perú: 285,453 damnificados, 1,454,051 afectados y 138 fallecidos; 63,802 viviendas destruidas o inhabitables.",
                    F["indeci2017"]["nombre"], F["indeci2017"]["url"], "verificado",
                    "Informe preliminar al 95.5 % de procesamiento; no es el cierre definitivo."),
         ejemplos_extra=[
             ej("El Niño 1997-98", "1997-1998", "Perú: 531,104 damnificados (dic-jun) y daños por US$ 3,500 millones (>4.5 % del PBI de 1997).",
                F["cepig2015"]["nombre"] + " (cita a INDECI y CAF)", F["cepig2015"]["url"], "verificado"),
             ej("El Niño 1997-98", "1997-1998", "Ecuador: pérdidas por US$ 2,882 millones; al menos 286 muertes.",
                F["caf_ecu"]["nombre"] + "; muertes: BID, Economic and Social Effects of El Niño in Ecuador 1997-1998",
                F["caf_ecu"]["url"], "verificado"),
             ej("El Niño 1982-83", "1982-1983", "Perú: 1,269,240 damnificados.",
                F["cepig2015"]["nombre"] + " (estadística oficial INDECI)", F["cepig2015"]["url"], "verificado"),
         ],
         fuente_principal=F["cpc"], estado="verificado"),

    dict(id="altiplano_sur_andino", nombre="Altiplano y sur andino (Perú-Bolivia)", ambito="latam",
         paises=["PER", "BOL"], tipo="sequia", tipos=["sequia"],
         temporada="diciembre-marzo", senal="robusta",
         poligono=[[-74, -13], [-69, -13], [-66, -16], [-66, -21], [-69, -21], [-72, -17.5], [-74, -15.5]],
         descripcion="Menos lluvia en plena campaña agrícola: sequía, heladas y pérdida de cultivos y ganado en la sierra sur y el altiplano.",
         ejemplo=ej("El Niño 2015-16", "2015-2016",
                    "Bolivia: el lago Poopó (el segundo del país) se secó en diciembre de 2015; en 2016 la sequía afectó a más de 177,000 familias rurales y se declaró emergencia nacional.",
                    "NASA Earth Observatory, «Bolivia's Lake Poopó Disappears» (2016); The New Humanitarian (12-dic-2016), citando a Defensa Civil de Bolivia",
                    "https://earthobservatory.nasa.gov/images/87363/bolivias-lake-poopo-disappears", "referencial",
                    "El secado del Poopó combina El Niño con desvío de agua para minería y riego y con el retroceso glaciar."),
         ejemplos_extra=[
             ej("El Niño 1997-98", "1997-1998", "Bolivia: pérdidas por US$ 527 millones.",
                F["caf2000"]["nombre"], F["caf2000"]["url"], "referencial",
                "Cifra tomada del deck previo del autor (charla-elnino-api-2026); la fuente original no se reabrió en esta sesión."),
         ],
         fuente_principal=F["cpc"], estado="referencial"),

    dict(id="amazonia_norte", nombre="Amazonía norte y Guayanas", ambito="latam",
         paises=["BRA", "COL", "VEN", "GUY", "SUR", "PER"], tipo="sequia", tipos=["sequia", "incendios"],
         temporada="julio-marzo", senal="robusta",
         poligono=[[-70, -5], [-70, 4], [-60, 6], [-51, 5], [-49, 0], [-52, -4], [-60, -6]],
         descripcion="Ríos en mínimos históricos, comunidades aisladas, incendios y mortandad de peces y delfines.",
         ejemplo=ej("Sequía amazónica (El Niño 2023-24)", "2023",
                    "El río Negro en el puerto de Manaos bajó a 12.70 m el 26 de octubre de 2023, el nivel más bajo desde que hay registro (1902).",
                    "Espinoza, J.C. et al. (2024), The new record of drought and warmth in the Amazon in 2023 related to regional and global climatic features, Scientific Reports 14",
                    "https://www.nature.com/articles/s41598-024-58782-5", "verificado",
                    "Los dos mínimos anteriores (1963 y 2010) también ocurrieron con El Niño (NOAA Climate.gov)."),
         ejemplos_extra=[],
         fuente_principal=F["cpc"], estado="verificado"),

    dict(id="nordeste_brasil", nombre="Nordeste de Brasil", ambito="latam",
         paises=["BRA"], tipo="sequia", tipos=["sequia"],
         temporada="febrero-mayo", senal="moderada",
         poligono=[[-45, -3], [-37, -3.5], [-35, -6], [-35.5, -10], [-39, -15], [-44, -14], [-46, -9]],
         descripcion="Falla la estación lluviosa del sertón: sequía, pérdida de cosechas de secano y hambre rural.",
         ejemplo=ej("Sequía del Nordeste (El Niño 1997-98)", "1998",
                    "Unos 10 millones de personas en 1,233 municipios afectados; 4.8 millones en «riesgo inmediato de hambre» a inicios de mayo de 1998.",
                    "FAO/SMIA (GIEWS), informe especial 1998, con cifras de la SUDENE",
                    "https://www.fao.org/docrep/004/w8748e/w8748e00.htm", "verificado",
                    "No todo El Niño trae sequía al Nordeste: también depende del Atlántico tropical."),
         ejemplos_extra=[],
         fuente_principal=F["cpc"], estado="verificado"),

    dict(id="sudeste_sudamerica", nombre="Sur de Brasil, Uruguay, Paraguay y noreste argentino", ambito="latam",
         paises=["BRA", "URY", "PRY", "ARG"], tipo="lluvia_extrema", tipos=["lluvia_extrema"],
         temporada="septiembre-enero (y otoño siguiente)", senal="robusta",
         poligono=[[-60, -23], [-52, -23], [-48.5, -27], [-51, -32], [-54, -35], [-59, -35], [-61, -30]],
         descripcion="Lluvias muy por encima de lo normal y crecidas de los ríos Paraguay, Paraná y Uruguay.",
         ejemplo=ej("Inundaciones de la cuenca del Plata (El Niño 2015-16)", "diciembre 2015",
                    "Más de 150,000 personas evacuadas en Paraguay, Argentina, Uruguay y Brasil; solo en Paraguay unas 144,000.",
                    "NASA Scientific Visualization Studio, «El Niño Fueled Rains Swamp South America» (2016); Al Jazeera (31-dic-2015)",
                    "https://svs.gsfc.nasa.gov/4687", "verificado"),
         ejemplos_extra=[],
         fuente_principal=F["cpc"], estado="verificado"),

    dict(id="colombia_venezuela", nombre="Colombia y Venezuela", ambito="latam",
         paises=["COL", "VEN"], tipo="sequia", tipos=["sequia", "incendios"],
         temporada="junio-marzo", senal="robusta",
         poligono=[[-77, 1], [-77.5, 8], [-72, 12.3], [-62, 10.8], [-61, 7], [-67, 4], [-71, 1]],
         descripcion="Menos lluvia: ríos y embalses bajos, racionamiento de agua y energía, incendios forestales.",
         ejemplo=ej("El Niño 2015-16", "2015-2016",
                    "Colombia: la sequía costó 1.6 billones de pesos en prevención y atención de emergencias; entre 237 y 300 municipios tuvieron problemas de abastecimiento de agua.",
                    "El Tiempo y Portafolio (2016), con cifras del Gobierno; Ministerio de Vivienda de Colombia",
                    "https://www.eltiempo.com/archivo/documento/CMS-16610226", "referencial",
                    "El número de municipios varía según la fecha y la fuente."),
         ejemplos_extra=[
             ej("El Niño 1997-98", "1997-1998", "Pérdidas: Colombia US$ 564 millones; Venezuela US$ 72 millones.",
                F["caf2000"]["nombre"], F["caf2000"]["url"], "referencial",
                "Cifra tomada del deck previo del autor; la fuente original no se reabrió en esta sesión."),
         ],
         fuente_principal=F["cpc"], estado="referencial"),

    dict(id="corredor_seco", nombre="Centroamérica: Corredor Seco y Canal de Panamá", ambito="latam",
         paises=["GTM", "SLV", "HND", "NIC", "CRI", "PAN"], tipo="sequia", tipos=["sequia"],
         temporada="junio-septiembre", senal="robusta",
         poligono=[[-92.3, 14.6], [-90, 16], [-86, 14.8], [-84, 11], [-79, 9.6], [-78.5, 8], [-81.5, 7.3], [-86, 10.5], [-90, 13]],
         descripcion="Canícula prolongada: se pierden las cosechas de maíz y frijol de subsistencia y baja el agua del Canal.",
         ejemplo=ej("El Niño 2015-16", "2016",
                    "Más de 3.5 millones de personas necesitaban asistencia humanitaria y 1.6 millones estaban en inseguridad alimentaria; pérdidas de 50-90 % de las cosechas.",
                    "FAO, Dry Corridor Central America – Situation Report, junio 2016",
                    "https://www.fao.org/fileadmin/user_upload/emergencies/docs/DryCorridor-SitRepJune2016.pdf", "verificado"),
         ejemplos_extra=[
             ej("Sequía del Canal de Panamá (El Niño 2023-24)", "2023",
                "El Canal redujo los tránsitos diarios de 36 a 24 hacia noviembre de 2023; el estudio de atribución concluye que la sequía habría sido improbable sin El Niño.",
                "World Weather Attribution (2024), vía Carbon Brief; Woodwell Climate Research Center",
                "https://www.carbonbrief.org/drought-behind-panama-canals-2023-shipping-disruption-unlikely-without-el-nino/", "referencial",
                "La cifra de 24 tránsitos proviene de una fuente secundaria (no de la Autoridad del Canal)."),
         ],
         fuente_principal=F["cpc"], estado="verificado"),

    dict(id="caribe", nombre="Caribe", ambito="latam",
         paises=["CUB", "HTI", "DOM", "JAM", "PRI", "TTO"], tipo="sequia", tipos=["sequia"],
         temporada="junio-noviembre", senal="moderada",
         poligono=[[-85, 23.5], [-74, 21], [-65, 19.5], [-60, 16], [-60, 11.5], [-63, 11.5], [-68, 16.5], [-78, 17], [-85, 19.5]],
         descripcion="Temporada lluviosa débil: racionamiento de agua y pérdida de cosechas en islas que dependen de la lluvia.",
         ejemplo=ej("Sequía del Caribe 2013-2016 (El Niño 2015-16)", "2015",
                    "La peor sequía en la región desde 1950: alcanzó cerca del 98 % de la superficie terrestre del Caribe; Haití perdió más del 50 % de sus cosechas.",
                    "Herrera, D. et al. (2018), Exacerbation of the 2013-2016 Pan-Caribbean drought by anthropogenic warming, Geophysical Research Letters 45; NOAA, State of the Climate 2015",
                    "https://pmc.ncbi.nlm.nih.gov/articles/PMC6282810/", "verificado",
                    "El estudio atribuye la sequía en parte a El Niño y en parte al calentamiento global."),
         ejemplos_extra=[],
         fuente_principal=F["cpc"], estado="verificado"),

    dict(id="mexico", nombre="México (centro y sur)", ambito="latam",
         paises=["MEX"], tipo="incendios", tipos=["sequia", "incendios"],
         temporada="marzo-junio del año siguiente", senal="moderada",
         poligono=[[-106, 24], [-98, 26], [-96, 19], [-90, 21.5], [-87, 21], [-88.5, 17.5], [-93, 15], [-98, 15.8], [-105, 19]],
         descripcion="Sequía de invierno-primavera y, tras ella, temporadas de incendios forestales excepcionales.",
         ejemplo=ej("Incendios forestales (El Niño 1997-98)", "1998",
                    "14,445 incendios forestales, el doble del promedio de 30 años (6,942), y unas 849 mil hectáreas afectadas.",
                    "FAO, Global Forest Fire Assessment 1990-2000 (México); cifras de CONAFOR/SEMARNAT citadas por UAEH y prensa",
                    "https://www.fao.org/4/AD653E/ad653e88.htm", "referencial",
                    "La superficie varía entre 848,960 y 849,632 ha según la fuente; no se abrió el anuario de CONAFOR."),
         ejemplos_extra=[],
         fuente_principal=F["cpc"], estado="referencial"),

    dict(id="chile_central", nombre="Chile central", ambito="latam",
         paises=["CHL"], tipo="lluvia_extrema", tipos=["lluvia_extrema"],
         temporada="junio-septiembre", senal="moderada",
         poligono=[[-72.5, -30], [-70, -30], [-70.3, -38.5], [-73.8, -38.5]],
         descripcion="Inviernos más lluviosos: ríos atmosféricos, crecidas y aluviones entre Coquimbo y La Araucanía.",
         ejemplo=ej("Temporales de invierno (El Niño 2023-24)", "agosto 2023",
                    "Más de 33,200 damnificados y 41,500 personas aisladas tras cinco días de lluvias en el centro-sur.",
                    "SENAPRED, balance del 24-ago-2023, vía agencia EFE/El Mercurio",
                    "https://reliefweb.int/disaster/fl-2023-000110-chl", "referencial",
                    "Los especialistas hablan de un papel intensificador de El Niño, no de causa única."),
         ejemplos_extra=[],
         fuente_principal=F["cpc"], estado="referencial"),

    dict(id="mar_humboldt", nombre="Mar del Perú y norte de Chile (corriente de Humboldt)", ambito="latam",
         paises=["PER", "CHL"], tipo="pesca", tipos=["pesca"],
         temporada="durante todo el evento", senal="robusta",
         poligono=[[-82, -4], [-80.8, -4], [-76.5, -13], [-71.5, -17.5], [-70.5, -23], [-73, -23], [-78, -15], [-82, -8]],
         descripcion="El agua caliente hunde la termoclina: la anchoveta se profundiza, migra al sur o colapsa, y con ella la pesca y las aves guaneras.",
         ejemplo=ej("El Niño 1997-98", "1997-1998",
                    "La biomasa de anchoveta peruana cayó de unos 5.8 millones de toneladas (mayo de 1997) a 1.2 millones (septiembre de 1998), el nivel más bajo de la década.",
                    "Ñiquen, M. y Bouchon, M. (2004), Impact of El Niño events on pelagic fisheries in Peruvian waters, Deep-Sea Research II 51",
                    "https://www.sciencedirect.com/science/article/abs/pii/S0967064504000529", "verificado",
                    "Es biomasa estimada por cruceros, no desembarque."),
         ejemplos_extra=[],
         fuente_principal={"nombre": "IMARPE / ENFEN (Comité Multisectorial para el Estudio Nacional del Fenómeno El Niño)",
                           "url": "https://enfen.imarpe.gob.pe/"},
         estado="verificado"),

    dict(id="indonesia", nombre="Indonesia y Malasia insular", ambito="mundo",
         paises=["IDN", "MYS"], tipo="incendios", tipos=["sequia", "incendios"],
         temporada="junio-noviembre", senal="robusta",
         poligono=[[95, 5.5], [105, 5], [118, 7], [127, 2], [141, -2], [141, -9], [120, -11], [105, -8], [97, -1]],
         descripcion="Sequía que convierte las quemas agrícolas y las turberas drenadas en incendios fuera de control y humo regional.",
         ejemplo=ej("Crisis de incendios (El Niño 2015-16)", "2015",
                    "2.6 millones de hectáreas quemadas y un costo de US$ 16.1 mil millones, cerca del 1.9 % del PBI de Indonesia.",
                    "Banco Mundial (2016), The Cost of Fire: An Economic Analysis of Indonesia's 2015 Fire Crisis",
                    "https://openknowledge.worldbank.org/entities/publication/391e19f4-18f7-56c2-8c28-bb89cc9e7d6f", "verificado",
                    "Los incendios son provocados; El Niño agravó la sequía que los descontroló."),
         ejemplos_extra=[],
         fuente_principal=F["cpc"], estado="verificado"),

    dict(id="australia_oriental", nombre="Australia oriental", ambito="mundo",
         paises=["AUS"], tipo="sequia", tipos=["sequia", "incendios", "calor"],
         temporada="junio-noviembre", senal="robusta",
         poligono=[[138, -17], [146, -18], [153.5, -25], [153.5, -32], [150, -38], [141, -38.5], [138, -33]],
         descripcion="Invierno y primavera secos: sequía agrícola y veranos con mayor riesgo de incendios forestales.",
         ejemplo=ej("Sequía de 1982-83", "1982-1983",
                    "Pérdidas superiores a A$ 3,000 millones; la sequía antecedió a los incendios del Miércoles de Ceniza (16-feb-1983).",
                    "Bureau of Meteorology (Australia), reseña de la sequía de 1982-83 y «What is El Niño and how does it impact Australia?»",
                    "http://www.bom.gov.au/climate/updates/articles/a008-el-nino-and-australia.shtml", "verificado",
                    "Según el BoM, 9 de los 10 inviernos-primaveras más secos del este de Australia ocurrieron en años de El Niño."),
         ejemplos_extra=[],
         fuente_principal={"nombre": "Bureau of Meteorology (Australia) — El Niño and Australia",
                           "url": "http://www.bom.gov.au/climate/updates/articles/a008-el-nino-and-australia.shtml"},
         estado="verificado"),

    dict(id="gran_barrera", nombre="Gran Barrera de Coral", ambito="mundo",
         paises=["AUS"], tipo="calor", tipos=["calor"],
         temporada="febrero-abril del año siguiente", senal="moderada",
         poligono=[[142.5, -10.5], [145, -10.5], [147.5, -15], [153, -21], [153.5, -24.5], [151.5, -24.5], [146, -19], [143, -14]],
         descripcion="Olas de calor marinas que blanquean y matan corales; el daño se suma al calentamiento de fondo.",
         ejemplo=ej("Blanqueamiento masivo (El Niño 2015-16)", "2016",
                    "Se perdió el 29 % de la cobertura de coral de aguas someras de toda la Gran Barrera.",
                    "Great Barrier Reef Marine Park Authority (2017), Final report: 2016 coral bleaching event on the Great Barrier Reef",
                    "https://elibrary.gbrmpa.gov.au/jspui/bitstream/11017/3206/1/Final-report-2016-coral-bleaching-GBR.pdf", "verificado"),
         ejemplos_extra=[],
         fuente_principal={"nombre": "NOAA Coral Reef Watch", "url": "https://coralreefwatch.noaa.gov/"},
         estado="verificado"),

    dict(id="india", nombre="India", ambito="mundo",
         paises=["IND"], tipo="sequia", tipos=["sequia", "calor"],
         temporada="junio-septiembre", senal="moderada",
         poligono=[[69, 23], [72, 30], [80, 30], [88, 26], [87, 21], [80.5, 13], [77.5, 8.3], [74, 13], [72.5, 19]],
         descripcion="Monzón débil: menos lluvia para la siembra de verano de la que dependen cientos de millones de personas.",
         ejemplo=ej("Monzón de 2015 (El Niño 2015-16)", "2015",
                    "La lluvia del monzón (junio-septiembre) fue el 86 % del promedio histórico: un déficit del 14 %, segundo año deficitario consecutivo.",
                    "India Meteorological Department, Southwest Monsoon 2015 – End of Season Report",
                    "https://www.emc.ncep.noaa.gov/monsoondesk/Monsoon2015/imdreport/SWMonsoon_2015.pdf", "verificado",
                    "No todos los Niños debilitan el monzón (1997 fue casi normal)."),
         ejemplos_extra=[],
         fuente_principal=F["cpc"], estado="verificado"),

    dict(id="sudeste_asiatico", nombre="Sudeste asiático continental (Vietnam, Tailandia, Camboya)", ambito="mundo",
         paises=["VNM", "THA", "KHM", "LAO"], tipo="sequia", tipos=["sequia", "calor"],
         temporada="diciembre-mayo", senal="robusta",
         poligono=[[97.5, 20], [102, 22.5], [108, 21.5], [109.5, 13], [105, 8.5], [100, 12.5], [98, 15]],
         descripcion="Estación seca más larga y calurosa: ríos bajos, arrozales perdidos e intrusión de agua salada en los deltas.",
         ejemplo=ej("Sequía e intrusión salina (El Niño 2015-16)", "2016",
                    "Vietnam: más de 2 millones de personas afectadas y la mayor intrusión de agua salada en el delta del Mekong en 90 años.",
                    "PNUD Viet Nam (2016), Viet Nam Drought and Saltwater Intrusion; OCHA/ECHO (abril 2016)",
                    "https://www.undp.org/vietnam/publications/viet-nam-drought-and-saltwater-intrusion", "verificado"),
         ejemplos_extra=[],
         fuente_principal=F["cpc"], estado="verificado"),

    dict(id="filipinas", nombre="Filipinas", ambito="mundo",
         paises=["PHL"], tipo="sequia", tipos=["sequia"],
         temporada="octubre-mayo", senal="robusta",
         poligono=[[117, 7], [120, 18.8], [122.5, 18.8], [126.8, 9], [126, 5.5], [121, 5]],
         descripcion="Menos lluvia y menos tifones: embalses bajos, arroz y maíz perdidos.",
         ejemplo=ej("El Niño 2023-24", "2024",
                    "Daños agrícolas por unos 9.5 mil millones de pesos filipinos y 175,063 agricultores y pescadores afectados (al 21-may-2024).",
                    "Departamento de Agricultura de Filipinas, vía Philstar y Manila Bulletin (21-may-2024)",
                    "https://www.philstar.com/headlines/2024/05/21/2356847/agriculture-losses-due-el-nio-reach-p95-billion", "verificado",
                    "Corte parcial; en junio de 2024 el Departamento habló de unos 9.8 mil millones."),
         ejemplos_extra=[],
         fuente_principal=F["cpc"], estado="verificado"),

    dict(id="papua_nueva_guinea", nombre="Papúa Nueva Guinea", ambito="mundo",
         paises=["PNG"], tipo="sequia", tipos=["sequia"],
         temporada="junio-diciembre", senal="robusta",
         poligono=[[141, -2], [151, -2], [152, -6], [150, -10.5], [141, -9.5]],
         descripcion="Sequía y heladas en las tierras altas, donde la población vive de huertos de camote.",
         ejemplo=ej("Sequía y heladas (El Niño 1997-98)", "1997",
                    "Unos 1.2 millones de habitantes rurales (casi el 40 % de la población rural) sufrieron escasez severa de alimentos.",
                    "Allen, B. y Bourke, R.M., The 1997-98 Drought in Papua New Guinea (ANU Press); evaluación ACIAR/AusAID",
                    "https://press-files.anu.edu.au/downloads/press/p78541/mobile/ch17.html", "verificado"),
         ejemplos_extra=[],
         fuente_principal=F["cpc"], estado="verificado"),

    dict(id="africa_austral", nombre="África austral", ambito="mundo",
         paises=["ZWE", "ZMB", "MWI", "MOZ", "ZAF", "BWA", "LSO", "SWZ", "NAM", "AGO", "MDG"], tipo="sequia", tipos=["sequia"],
         temporada="noviembre-marzo", senal="robusta",
         poligono=[[12, -17], [23, -13], [33, -9.5], [40.5, -11], [35.5, -24], [32.5, -29], [27, -34], [18, -34.5], [15, -27]],
         descripcion="Falla la temporada de lluvias del maíz: cosechas perdidas e inseguridad alimentaria regional.",
         ejemplo=ej("Sequía de 2015-16", "2016",
                    "Unos 40 millones de personas en inseguridad alimentaria; la SADC declaró desastre regional y pidió US$ 2,400 millones.",
                    "SADC, Regional Humanitarian Appeal (26-jul-2016)",
                    "https://www.sadc.int/latest-news/sadc-launches-us24-billion-appeal-assist-millions-hit-el-nino-induced-drought", "verificado",
                    "La SADC la calificó como la peor sequía en 35 años; las cifras oscilan entre 39 y 41 millones según la fecha."),
         ejemplos_extra=[],
         fuente_principal=F["cpc"], estado="verificado"),

    dict(id="africa_oriental", nombre="África oriental ecuatorial (Somalia, Kenia, sur de Etiopía)", ambito="mundo",
         paises=["SOM", "KEN", "ETH", "TZA", "UGA"], tipo="lluvia_extrema", tipos=["lluvia_extrema"],
         temporada="octubre-diciembre", senal="robusta",
         poligono=[[34, -4.5], [34, 4.5], [41, 4.5], [48, 8], [51, 11.5], [47, 2], [41.5, -2], [39.5, -5.5]],
         descripcion="Las «lluvias cortas» se vuelven torrenciales: desbordes de los ríos Juba y Shabelle, desplazados y brotes de enfermedades.",
         ejemplo=ej("Inundaciones (El Niño 2023-24)", "octubre-diciembre 2023",
                    "Somalia: 2.48 millones de personas afectadas, 118 muertes y más de 800,000 desplazados a inicios de diciembre.",
                    "FEWS NET, East Africa Seasonal Monitor (noviembre-diciembre 2023), con cifras de OCHA",
                    "https://fews.net/east-africa/seasonal-monitor/november-2023", "verificado",
                    "En 2023 coincidió con un Dipolo del Índico positivo, que refuerza el mismo efecto."),
         ejemplos_extra=[],
         fuente_principal=F["cpc"], estado="verificado"),

    dict(id="etiopia", nombre="Etiopía (norte y centro)", ambito="mundo",
         paises=["ETH", "ERI"], tipo="sequia", tipos=["sequia"],
         temporada="junio-septiembre", senal="robusta",
         poligono=[[36, 8], [36.5, 14.5], [40, 14.8], [43, 11.5], [43, 8.5], [40, 7]],
         descripcion="Fallan las lluvias principales (kiremt): se pierden cosechas y ganado en las tierras altas.",
         ejemplo=ej("Sequía de 2015 (El Niño 2015-16)", "2015-2016",
                    "10.2 millones de personas necesitaban asistencia alimentaria en 2016; la producción agrícola cayó entre 50 y 90 % en algunas regiones.",
                    "Gobierno de Etiopía y socios humanitarios, Humanitarian Requirements Document 2016; FAO Ethiopia Situation Report (febrero 2016)",
                    "https://reliefweb.int/report/ethiopia/fao-ethiopia-situation-report-february-2016", "verificado"),
         ejemplos_extra=[],
         fuente_principal=F["cpc"], estado="verificado"),

    dict(id="sur_eeuu", nombre="Sur de Estados Unidos y California", ambito="mundo",
         paises=["USA", "MEX"], tipo="lluvia_extrema", tipos=["lluvia_extrema"],
         temporada="diciembre-marzo", senal="robusta",
         poligono=[[-124, 40], [-120, 34], [-114, 31.5], [-106, 31], [-97, 26], [-90, 29], [-82, 25], [-80, 26], [-81, 31.5], [-90, 33.5], [-105, 35], [-118, 38.5]],
         descripcion="Inviernos más húmedos y tormentosos de California a Florida; el norte del país, en cambio, tiene inviernos suaves.",
         ejemplo=ej("Invierno de El Niño 1997-98", "1997-1998",
                    "Pérdidas directas de unos US$ 4,000 millones por tormentas e inundaciones… y beneficios de unos US$ 19,000 millones por el invierno suave en el norte.",
                    "Changnon, S. (1999), Impacts of 1997-98 El Niño-Generated Weather in the United States, Bulletin of the American Meteorological Society 80(9)",
                    "https://doi.org/10.1175/1520-0477(1999)080<1819:IOENOG>2.0.CO;2", "verificado",
                    "Caso honesto de contraste: El Niño no perjudica a todos por igual; para EE. UU. el saldo neto de 1997-98 fue positivo."),
         ejemplos_extra=[],
         fuente_principal=F["cpc"], estado="verificado"),
]

GLOBAL = [
    ej("El Niño 1982-83", "1982-1983", "US$ 4.1 billones (millones de millones) de ingreso global perdido en los años posteriores al evento.",
       F["cm2023"]["nombre"], F["cm2023"]["url"], "verificado"),
    ej("El Niño 1997-98", "1997-1998", "US$ 5.7 billones (millones de millones) de ingreso global perdido en los años posteriores al evento.",
       F["cm2023"]["nombre"], F["cm2023"]["url"], "verificado",
       "Estimación econométrica (efecto persistente sobre el crecimiento), no suma de daños directos."),
    ej("El Niño 1997-98", "1997-1998", "Daños directos de US$ 32-96 mil millones y unas 22,000 muertes en el mundo.",
       "OMM / NOAA; Buizer, Foster y Lund (2000)", "https://wmo.int/", "referencial",
       "Cifras tomadas del deck previo del autor (charla-elnino-api-2026); la fuente original no se reabrió en esta sesión."),
]


def construir_zonas_mundo():
    zonas = []
    for z in ZONAS_MUNDO:
        z = dict(z)
        lons = [p[0] for p in z["poligono"]]
        lats = [p[1] for p in z["poligono"]]
        z["caja"] = [min(lons), min(lats), max(lons), max(lats)]
        z["centro"] = centro_poligono(z["poligono"])
        orden = ["id", "nombre", "ambito", "paises", "tipo", "tipos", "temporada", "senal", "descripcion",
                 "centro", "caja", "poligono", "ejemplo", "ejemplos_extra", "fuente_principal", "estado"]
        zonas.append({k: z[k] for k in orden})
    ids = [z["id"] for z in zonas]
    assert len(ids) == len(set(ids)), "ids repetidos"
    for z in zonas:
        assert z["tipo"] in ("lluvia_extrema", "sequia", "calor", "incendios", "pesca"), z["id"]
        assert z["estado"] == z["ejemplo"]["estado"], z["id"]
    return {
        "meta": {
            "generado_utc": HOY,
            "descripcion": "Regiones con impacto documentado de El Niño (teleconexiones). La geometría es "
                           "aproximada e ilustrativa: polígonos dibujados a mano sobre los mapas de NOAA CPC e IRI, "
                           "no son límites oficiales ni áreas de pronóstico.",
            "coordenadas": "[lon, lat] en grados decimales; caja = [lon_min, lat_min, lon_max, lat_max]",
            "tipos": {"lluvia_extrema": "Lluvias extremas e inundaciones", "sequia": "Sequía",
                      "calor": "Calor extremo (terrestre o marino)", "incendios": "Incendios forestales",
                      "pesca": "Colapso pesquero"},
            "senal": {"robusta": "La anomalía aparece en la mayoría de los eventos fuertes.",
                      "moderada": "Aparece solo en parte de los eventos; depende de otros factores.",
                      "nota": "Clasificación cualitativa propia a partir de los mapas NOAA CPC / IRI; referencial."},
            "estados": {"verificado": "Cifra localizada en la fuente original o en dos fuentes independientes coincidentes.",
                        "referencial": "Fuente secundaria única, cifras que varían entre fuentes o atribución a El Niño discutida.",
                        "sin_dato": "No se encontró cifra verificable (valor null)."},
            "advertencia": "Un ejemplo histórico muestra lo que ya ocurrió, no un pronóstico: cada El Niño es distinto "
                           "y los impactos dependen también de la exposición y la preparación de cada lugar.",
            "fuentes_generales": [F["cpc"], F["iri"],
                                  {"nombre": "Ropelewski, C. y Halpert, M. (1987), Global and regional scale precipitation "
                                             "patterns associated with the El Niño/Southern Oscillation, Monthly Weather Review 115",
                                   "url": "https://doi.org/10.1175/1520-0493(1987)115<1606:GARSPP>2.0.CO;2"}],
            "zonas": len(zonas),
        },
        "global": GLOBAL,
        "zonas": zonas,
    }


# --------------------------------------------------------------------------- 3. zonas del Perú
# Censo 2017 (INEI, Censos Nacionales 2017: XII de Población): población censada.
# NOMBDEP -> (ubigeo, nombre, población censada 2017)
DEPS = {
    "AMAZONAS": ("01", "Amazonas", 379384), "ANCASH": ("02", "Áncash", 1083519),
    "APURIMAC": ("03", "Apurímac", 405759), "AREQUIPA": ("04", "Arequipa", 1382730),
    "AYACUCHO": ("05", "Ayacucho", 616176), "CAJAMARCA": ("06", "Cajamarca", 1341012),
    "CALLAO": ("07", "Callao", 994494), "CUSCO": ("08", "Cusco", 1205527),
    "HUANCAVELICA": ("09", "Huancavelica", 347639), "HUANUCO": ("10", "Huánuco", 721047),
    "ICA": ("11", "Ica", 850765), "JUNIN": ("12", "Junín", 1246038),
    "LA LIBERTAD": ("13", "La Libertad", 1778080), "LAMBAYEQUE": ("14", "Lambayeque", 1197260),
    "LIMA": ("15", "Lima", 9485405), "LORETO": ("16", "Loreto", 883510),
    "MADRE DE DIOS": ("17", "Madre de Dios", 141070), "MOQUEGUA": ("18", "Moquegua", 174863),
    "PASCO": ("19", "Pasco", 254065), "PIURA": ("20", "Piura", 1856809),
    "PUNO": ("21", "Puno", 1172697), "SAN MARTIN": ("22", "San Martín", 813381),
    "TACNA": ("23", "Tacna", 329332), "TUMBES": ("24", "Tumbes", 224863),
    "UCAYALI": ("25", "Ucayali", 496459),
}
POB_NACIONAL_2017 = 29381884  # población censada, INEI

# Tipología de impacto. Síntesis cualitativa (estado "referencial") a partir de:
#  - Lavado y Espinoza (2014): más lluvia en la costa norte y menos en los Andes
#    (sobre todo sur/Titicaca) durante El Niño fuerte.
#  - INDECI-CEPIG (2015): escenario FEN extraordinario; déficit de lluvias en el sur andino.
#  - INDECI (2018): daños reales del Niño Costero 2017 por departamento.
T_LLUVIA = ("lluvia_inundacion", ["lluvia_inundacion", "huaicos"], "costa_norte",
            "Lluvias torrenciales, desbordes de ríos e inundación de ciudades y valles; activación de quebradas secas.")
T_HUAICO = ("huaicos", ["huaicos", "lluvia_inundacion"], "costa_central_vertiente_occidental",
            "Huaicos y desbordes en las quebradas de la vertiente occidental; lluvias inusuales en la costa.")
T_SEQUIA = ("sequia_heladas", ["sequia_heladas"], "sierra_sur",
            "Déficit de lluvias en plena campaña agrícola, con riesgo de sequía y heladas en las zonas altas.")
T_SEQ_HUAICO = ("sequia_heladas", ["sequia_heladas", "huaicos"], "sierra_sur",
                "Déficit de lluvias en las zonas altas con un Niño del Pacífico central; huaicos en la vertiente "
                "occidental cuando el calentamiento es costero (como en 2017).")
T_DEBIL = ("senal_debil", ["senal_debil"], "sierra_central",
           "Señal débil o variable: posible déficit de lluvias; los daños dependen de cada evento.")
T_SELVA = ("senal_debil", ["senal_debil", "lluvia_inundacion"], "selva",
           "Señal débil o variable; las crecidas amazónicas no dependen de forma clara de El Niño, pero han "
           "coincidido con algunos eventos.")
TIPOLOGIA = {
    "TUMBES": T_LLUVIA, "PIURA": T_LLUVIA, "LAMBAYEQUE": T_LLUVIA, "LA LIBERTAD": T_LLUVIA,
    "CAJAMARCA": ("huaicos", ["huaicos", "lluvia_inundacion"], "sierra_norte",
                  "Lluvias intensas en la vertiente occidental: activación de quebradas, huaicos y deslizamientos."),
    "ANCASH": T_HUAICO, "LIMA": T_HUAICO, "CALLAO": T_HUAICO, "ICA": T_HUAICO,
    "AREQUIPA": T_SEQ_HUAICO, "AYACUCHO": T_SEQ_HUAICO, "HUANCAVELICA": T_SEQ_HUAICO,
    "MOQUEGUA": T_SEQ_HUAICO, "TACNA": T_SEQ_HUAICO,
    "PUNO": T_SEQUIA, "CUSCO": T_SEQUIA, "APURIMAC": T_SEQUIA,
    "JUNIN": T_DEBIL, "PASCO": T_DEBIL, "HUANUCO": T_DEBIL,
    "LORETO": T_SELVA, "UCAYALI": T_SELVA, "MADRE DE DIOS": T_SELVA,
    "SAN MARTIN": T_SELVA, "AMAZONAS": T_SELVA,
}

# Niño Costero 2017 — INDECI, Compendio Estadístico 2017, págs. 13-14 (SINPAD/COEN,
# al 4-jul-2017, 95.5 % procesado). Columnas: damnificadas, afectadas, fallecidas,
# heridas, desaparecidas, viviendas destruidas e inhabitables, viviendas afectadas.
# Las celdas en blanco del original se registran como 0.
D2017 = {
    "ANCASH": (34313, 116848, 27, 126, 1, 5186, 27210),
    "AREQUIPA": (2110, 48914, 17, 40, 5, 451, 11687),
    "AYACUCHO": (1264, 6890, 9, 6, 0, 254, 1734),
    "CAJAMARCA": (1655, 11468, 8, 6, 2, 427, 2416),
    "HUANCAVELICA": (6227, 30770, 6, 4, 0, 1242, 5868),
    "ICA": (4611, 106703, 0, 60, 0, 1149, 23783),
    "JUNIN": (1153, 897, 3, 25, 0, 294, 256),
    "LA LIBERTAD": (79623, 386521, 24, 70, 4, 19151, 104174),
    "LAMBAYEQUE": (44619, 138336, 9, 5, 2, 10051, 30285),
    "LIMA": (18775, 40176, 16, 76, 1, 3850, 9934),
    "LORETO": (67, 117506, 1, 1, 0, 22, 28487),
    "PIURA": (89709, 375265, 18, 40, 3, 21412, 83957),
    "TUMBES": (1327, 73757, 0, 0, 0, 313, 20390),
}
T2017 = (285453, 1454051, 138, 459, 18, 63802, 350181)   # fila TOTAL del original
# Declaratorias de emergencia 2017 (misma fuente, pág. 16): provincias, distritos.
EMERG2017 = {
    "ANCASH": (20, 166), "AREQUIPA": (8, 49), "AYACUCHO": (11, 58), "CAJAMARCA": (13, 127),
    "CALLAO": (1, 3), "HUANCAVELICA": (7, 57), "ICA": (5, 27), "JUNIN": (1, 1),
    "LA LIBERTAD": (12, 83), "LAMBAYEQUE": (3, 38), "LIMA": (10, 145), "LORETO": (7, 47),
    "PIURA": (8, 65), "TUMBES": (3, 13),
}

F_IGP = {"nombre": "Machuca, R., Takahashi, K. y Martínez, A. (2014), Impactos económicos de El Niño costero en el "
                   "sector vivienda a causa de inundaciones en la costa norte del Perú, Boletín Técnico IGP vol. 1 n.° 12 (tabla 2)",
         "url": "https://repositorio.igp.gob.pe/bitstreams/4fcc0bb0-6d1b-4c60-bd71-dd22a0dfca2a/download"}
F_PRENSA98 = {"nombre": "Perú21 (2015), reproducido por ProActivo, con cifras atribuidas a INDECI",
              "url": "https://proactivo.com.pe/las-zonas-afectadas-por-el-nino-de-1998-seran-igual-de-vulnerables-en-el-2015/"}


def v(valor, estado, fuente=None, nota=None):
    d = {"valor": valor, "estado": estado}
    if fuente:
        d["fuente"] = fuente["nombre"]
        d["url"] = fuente["url"]
    if nota:
        d["nota"] = nota
    return d


SIN = {"valor": None, "estado": "sin_dato"}
# El Niño 1997-98 por departamento: solo existen cifras publicadas para unos pocos.
D1998 = {
    "TUMBES": {"damnificados": v(20128, "verificado", F["cepig2015"], "Más del 11 % de la población del departamento."),
               "viviendas_impactadas_inundacion": v(3527, "verificado", F_IGP, "24 % de las viviendas vulnerables.")},
    "PIURA": {"damnificados": v(120000, "referencial", F_PRENSA98,
                                "Cifra redondeada de prensa («120 mil»); INDECI-CEPIG (2015) indica que superó el 14 % de la población."),
              "viviendas_impactadas_inundacion": v(62010, "verificado", F_IGP, "30 % de las viviendas vulnerables.")},
    "LAMBAYEQUE": {"damnificados": v(71756, "referencial", F_PRENSA98),
                   "viviendas_impactadas_inundacion": v(16993, "verificado", F_IGP, "12 % de las viviendas vulnerables.")},
    "LA LIBERTAD": {"damnificados": v(72306, "referencial", F_PRENSA98),
                    "viviendas_impactadas_inundacion": v(7690, "verificado", F_IGP, "4 % de las viviendas vulnerables.")},
    "ICA": {"damnificados": v(57000, "referencial", F_PRENSA98, "Cifra redondeada de prensa («57 mil»)."),
            "viviendas_impactadas_inundacion": SIN},
    "LORETO": {"damnificados": v(None, "sin_dato", F["cepig2015"],
                                 "Sin cifra publicada; INDECI-CEPIG (2015) indica que más del 25 % de su población "
                                 "fue registrada como damnificada (junto con Piura, el mayor número del país)."),
               "viviendas_impactadas_inundacion": SIN},
}


def leer_poblacion_wiki():
    """Cruce opcional con Wikipedia (Anexo: Departamentos del Perú por población):
    valida el censo 2017 y aporta el censo 2025 como dato referencial.
    Devuelve {ubigeo: censo_2025}. Las filas se emparejan por el valor del censo 2017
    (la tabla de Wikipedia numera aparte Lima Metropolitana y Lima Provincias)."""
    if not WIKI_POB.exists():
        return {}
    t = json.loads(WIKI_POB.read_text(encoding="utf-8")).get("parse", {}).get("wikitext", {}).get("*", "")
    filas = {}
    for bloque in t.split("\n|-"):
        m = re.search(r"\[\[[^\]|]*\|([^\]]+)\]\]", bloque)
        celdas = re.findall(r'align="right"\s*\|\s*([^\n]+)', bloque)
        nums = [re.sub(r"\{\{formatnum:([\d.]+)\}\}", r"\1", c).replace("&nbsp;", "").replace(" ", "").strip()
                for c in celdas]
        if m and len(nums) >= 3 and nums[1].isdigit() and nums[2].isdigit():
            filas[m.group(1).strip()] = (int(nums[1]), int(nums[2]))
    por_2017 = {a: b for a, b in filas.values()}
    out = {}
    for clave, (ubigeo, _, pob) in DEPS.items():
        if clave == "LIMA":
            # Lima departamento = provincia de Lima + Lima Provincias. Solo se acepta si
            # la fila de Lima Provincias coincide con el censo 2017 (910,431).
            lm, lp = filas.get("Lima Metropolitana"), filas.get("Lima Provincias")
            if lm and lp and lp[0] == 910431:
                out[ubigeo] = lm[1] + lp[1]
        elif pob in por_2017:
            out[ubigeo] = por_2017[pob]
    return out


def construir_zonas_peru():
    geo = json.loads(DEPARTAMENTOS.read_text(encoding="utf-8"))
    q = json.loads(QUEBRADAS.read_text(encoding="utf-8"))

    # --- controles de integridad de las tablas curadas
    assert sum(p for _, _, p in DEPS.values()) == POB_NACIONAL_2017, "censo 2017 no suma el total nacional"
    sumas = [sum(f[i] for f in D2017.values()) for i in range(7)]
    difs = {n: (s, t) for n, s, t in zip(
        ["damnificados", "afectados", "fallecidos", "heridos", "desaparecidos", "viv_destruidas", "viv_afectadas"],
        sumas, T2017) if s != t}
    print("  2017: suma de filas vs fila TOTAL del original —", "coinciden" if not difs else f"difieren: {difs}")

    wiki = leer_poblacion_wiki()
    if wiki:
        falta = [k for k, (u, _, _) in DEPS.items() if u not in wiki]
        print(f"  censo 2017 vs Wikipedia: coinciden {len(wiki)} de 25" + (f"; sin cruce: {falta}" if falta else ""))

    # --- exposición actual: aviso SENAMHI de activación de quebradas
    c = {n: i for i, n in enumerate(q["campos"])}
    expo = {}
    for fila in q["filas"]:
        d = expo.setdefault(fila[c["departamento"]], {})
        n = d.setdefault(str(fila[c["nivel"]]), {"ccpp": 0, "poblacion": 0, "viviendas": 0})
        n["ccpp"] += 1
        n["poblacion"] += fila[c["poblacion"]] or 0
        n["viviendas"] += fila[c["viviendas"]] or 0
    for r in q["resumen"]["departamentos"]:        # cruce con el resumen del propio archivo
        e = expo[r["departamento"]]
        assert sum(x["ccpp"] for x in e.values()) == r["ccpp"], r
        assert sum(x["poblacion"] for x in e.values()) == r["poblacion"], r
        assert sum(x["viviendas"] for x in e.values()) == r["viviendas"], r
    niveles = sorted(q["niveles"].keys())

    deps = []
    for f in geo["features"]:
        clave = f["properties"]["NOMBDEP"]
        ubigeo, nombre, pob = DEPS[clave]
        anillos = [a for a in (anillo(r, dec=2, tol=0.004) for r in exteriores(f["geometry"])) if a]
        anillos.sort(key=len, reverse=True)
        mayor = max(anillos, key=lambda r: area_centroide(r)[0])
        cx, cy = area_centroide(mayor)[1]
        principal, impactos, zona, desc = TIPOLOGIA[clave]

        if clave in D2017:
            dm, af, fa, he, de, vd, va = D2017[clave]
            d17 = {"damnificados": dm, "afectados": af, "fallecidos": fa, "heridos": he, "desaparecidos": de,
                   "viviendas_destruidas_inhabitables": vd, "viviendas_afectadas": va,
                   "pct_poblacion_damnificada_afectada": round(100 * (dm + af) / pob, 1),
                   "estado": "verificado"}
        else:
            d17 = {"damnificados": None, "afectados": None, "fallecidos": None, "heridos": None, "desaparecidos": None,
                   "viviendas_destruidas_inhabitables": None, "viviendas_afectadas": None,
                   "pct_poblacion_damnificada_afectada": None, "estado": "sin_dato"}
        em = EMERG2017.get(clave)
        d17["emergencia_provincias"] = em[0] if em else 0
        d17["emergencia_distritos"] = em[1] if em else 0

        d98 = D1998.get(clave, {"damnificados": SIN, "viviendas_impactadas_inundacion": SIN})

        e = expo.get(clave, {})
        por_nivel = {n: e.get(n, {"ccpp": 0, "poblacion": 0, "viviendas": 0}) for n in niveles}
        tot = {k: sum(x[k] for x in por_nivel.values()) for k in ("ccpp", "poblacion", "viviendas")}
        nivel_max = max((int(n) for n, x in por_nivel.items() if x["ccpp"]), default=None)

        w = wiki.get(ubigeo)
        deps.append({
            "ubigeo": ubigeo, "id": clave, "nombre": nombre, "zona": zona,
            "centro": [round(cx, 2), round(cy, 2)],
            "impacto_principal": principal, "impactos": impactos, "impacto_descripcion": desc,
            "impacto_estado": "referencial",
            "poblacion": {"valor": pob, "anio": 2017, "tipo": "censo (población censada)", "estado": "verificado"},
            "poblacion_2025": ({"valor": w, "tipo": "censo 2025 según Wikipedia", "estado": "referencial"}
                               if w else {"valor": None, "estado": "sin_dato"}),
            "danos_2017": d17,
            "danos_1997_98": d98,
            "exposicion_quebradas": {"ccpp": tot["ccpp"], "poblacion": tot["poblacion"], "viviendas": tot["viviendas"],
                                     "nivel_max": nivel_max, "por_nivel": por_nivel,
                                     "pct_poblacion_2017": round(100 * tot["poblacion"] / pob, 1),
                                     "estado": "verificado"},
            "poligonos": anillos,
        })
    deps.sort(key=lambda d: d["ubigeo"])
    assert len(deps) == 25

    return {
        "meta": {
            "generado_utc": HOY,
            "coordenadas": "[lon, lat] en grados decimales (WGS84), 2 decimales",
            "impactos": {
                "lluvia_inundacion": "Lluvias extremas e inundaciones",
                "huaicos": "Huaicos y activación de quebradas",
                "sequia_heladas": "Sequía y heladas",
                "senal_debil": "Señal débil o variable",
            },
            "impacto_nota": "La tipología por departamento es una síntesis cualitativa (referencial): un departamento "
                            "tiene costa, sierra y selva, y cada El Niño es distinto (Pacífico central vs. costero).",
            "impacto_fuentes": [
                {"nombre": "Lavado-Casimiro, W. y Espinoza, J.C. (2014), Impactos de El Niño y La Niña en las lluvias "
                           "del Perú (1965-2007), Revista Brasileira de Meteorologia 29(2)",
                 "url": "https://doi.org/10.1590/S0102-77862014000200003"},
                F["cepig2015"], F["indeci2017"],
            ],
            "poblacion_fuente": {"nombre": "INEI, Censos Nacionales 2017: XII de Población, VII de Vivienda y III de "
                                           "Comunidades Indígenas (población censada; total nacional 29,381,884)",
                                 "url": "https://www.inei.gob.pe/media/MenuRecursivo/publicaciones_digitales/Est/Lib1539/"},
            "poblacion_2025_fuente": {"nombre": "Wikipedia, Anexo: Departamentos del Perú por población (columna Censo 2025)",
                                      "url": "https://es.wikipedia.org/wiki/Anexo:Departamentos_del_Per%C3%BA_por_poblaci%C3%B3n",
                                      "nota": "Referencial: no se contrastó con la publicación del INEI. Lima = Lima Metropolitana + "
                                              "Lima Provincias de esa tabla."},
            "danos_2017": {
                "evento": "Niño Costero 2017 (diciembre 2016 – mayo 2017)",
                "fuente": F["indeci2017"],
                "corte": "2017-07-04", "procesamiento_pct": 95.5,
                "total_nacional": dict(zip(["damnificados", "afectados", "fallecidos", "heridos", "desaparecidos",
                                            "viviendas_destruidas_inhabitables", "viviendas_afectadas"], T2017)),
                "notas": [
                    "INDECI solo tabula 13 departamentos; el resto figura como sin_dato (no equivale a cero daños).",
                    "Informe preliminar: el propio texto del INDECI habla de 1,782,316 personas entre damnificadas y "
                    "afectadas, mientras la tabla suma 1,739,504.",
                    "Las celdas en blanco del original se registran como 0.",
                    "Loreto figura en la tabla por las crecidas amazónicas de la misma temporada.",
                    "pct_poblacion_damnificada_afectada es un cálculo propio sobre la población censada 2017.",
                ],
            },
            "danos_1997_98": {
                "evento": "El Niño extraordinario 1997-98",
                "total_nacional": {
                    "damnificados": v(531104, "verificado", F["cepig2015"], "Diciembre de 1997 a junio de 1998; 653 emergencias atendidas."),
                    "danos_usd_millones": v(3500, "verificado", F["cepig2015"], "Estimación CAF; más del 4.5 % del PBI de 1997."),
                },
                "notas": [
                    "No se halló una tabla oficial completa por departamento: solo hay cifras sueltas.",
                    "viviendas_impactadas_inundacion = viviendas destruidas o afectadas por inundaciones en la temporada "
                    "dic-1997 a abr-1998 (Machuca et al., 2014; solo Tumbes, Piura, Lambayeque y La Libertad).",
                    "INDECI advierte que muchos damnificados de 1997-98 pudieron no quedar registrados.",
                ],
            },
            "exposicion_quebradas": {
                "fuente": {"nombre": "SENAMHI, aviso de activación de quebradas", "url": "https://www.senamhi.gob.pe/"},
                "fecha_aviso": q["fecha_aviso"],
                "insumo": "observatorio-ambiental-peruano/public/data/nino/quebradas.json",
                "niveles": {n: q["niveles"][n]["descripcion"] for n in niveles},
                "total_nacional": {"ccpp": q["resumen"]["ccpp"], "poblacion": q["resumen"]["poblacion"],
                                   "viviendas": q["resumen"]["viviendas"]},
                "notas": [
                    "Población y viviendas de los centros poblados dentro de las zonas del aviso, sumadas por "
                    "departamento y nivel. Es exposición a un aviso puntual de corto plazo, no daño ni pronóstico de daño.",
                    "Un departamento con ccpp = 0 no tiene centros poblados en este aviso; no significa ausencia de riesgo.",
                    "pct_poblacion_2017 es un cálculo propio sobre la población censada 2017.",
                ],
            },
            "contornos": {"fuente": "peru-departamentos.geojson del Observatorio Ambiental Peruano (campo NOMBDEP)",
                          "nota": "Solo anillos exteriores, simplificados (tolerancia ≈ 0.004°) y redondeados a 2 decimales."},
            "estados": {"verificado": "Cifra localizada en la fuente original o en dos fuentes independientes coincidentes.",
                        "referencial": "Fuente secundaria única, cifra redondeada de prensa o síntesis cualitativa.",
                        "sin_dato": "No se encontró cifra verificable (valor null)."},
        },
        "departamentos": deps,
    }


# --------------------------------------------------------------------------- principal
def main():
    print("zonas.py")
    limites = {"mundo.json": 150, "zonas_peru.json": 120}
    kb = {
        "mundo.json": escribir("mundo.json", construir_mundo()),
        "zonas_mundo.json": escribir("zonas_mundo.json", construir_zonas_mundo()),
        "zonas_peru.json": escribir("zonas_peru.json", construir_zonas_peru()),
    }
    for n, lim in limites.items():
        if kb[n] > lim:
            sys.exit(f"ERROR: {n} pesa {kb[n]:.0f} KB (límite {lim} KB)")
    print("listo")


if __name__ == "__main__":
    main()
