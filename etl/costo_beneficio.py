"""¿Quedarse (y proteger) o reubicar? Costo-beneficio simple por tipo de caso.

Salida: site/data/costo_beneficio.json (documentado en docs/costo_beneficio.md).

Modelo (por hogar expuesto, soles, horizonte 30 años):
  daño esperado del año t = frecuencia (eventos/año) × daño por evento
  VP = suma de flujos × factor de descuento del MEF
       (8 % años 1-20 y 5,5 % años 21-30: Anexo 11, Directiva 001-2019-EF/63.01)

  a) Quedarse sin hacer nada : VP = Σ λ·D·FD_t
  b) Quedarse con protección : VP = C_p + Σ m·C_p·FD_t + Σ λ·D·FD_t·(1 si t<listo, (1-e) desde que la obra está lista)
  c) Reubicar planificado     : VP = C_r + Σ pérdida de ingreso·FD_t + Σ λ·D·FD_t·(1 si t<listo, r desde que se muda)

  λ = 1/9,6 (histórico 1950-2025) o 1/5,9 («Si no se hace nada», 400 futuros del simulador del sitio).
  Se calculan tres corridas: «bajo», «central» y «alto» (todos los parámetros en su valor bajo, central o alto).
  «Umbral»: frecuencia a partir de la cual reubicar sale más barato que la mejor de las otras dos opciones.

Correr: ~/.venvs/nino-2046/bin/python etl/costo_beneficio.py
"""
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "site" / "data" / "costo_beneficio.json"
H = 30  # años

# ---------------------------------------------------------------- fuentes
F = {
    "mef_tsd": {"nombre": "MEF, Anexo 11 de la Directiva 001-2019-EF/63.01 (parámetros de evaluación social): TSD 8 % (Seminario, 2017) para los años 1-20; 5,5 % para los años 21-49", "url": "https://www.mef.gob.pe/contenidos/inv_publica/anexos/anexo11_directiva001_2019EF6301.pdf", "estado": "verificado"},
    "sitio_frec": {"nombre": "Este sitio: Niño fuerte (pico ≥ +1,5 °C) cada 9,6 años en 1950-2025 (8 en 76,9 años; IC 95 % de 5 a 22 años); «Si no se hace nada»: cada 5,9 años (FAQ: 5,5 a 6,5) en los 400 futuros", "url": "docs/validacion.md y site/data/faq.json (id «dos caminos»)", "estado": "supuesto propio (modelo del sitio)"},
    "indeci_2017": {"nombre": "INDECI, Compendio Estadístico 2017: 63 802 viviendas destruidas o inhabitables y 350 181 afectadas", "url": "https://cdn.www.gob.pe/uploads/document/file/1048401/20180227171454120200726-15599-1ptpifw.pdf", "estado": "verificado"},
    "cenepred_2025": {"nombre": "CENEPRED, escenario lluvias verano 2025 (vía Correo): 1 390 557 personas en riesgo muy alto de inundación; 2 382 479 por huaicos; 1 114 862 viviendas", "url": "https://diariocorreo.pe/peru/mas-de-40000-centros-poblados-en-riesgo-por-lluvias-segun-cenepred-noticia/", "estado": "referencial"},
    "arcc_viv": {"nombre": "Andina: la ARCC asiste a 45 854 familias que perdieron su vivienda con S/ 1174 M (≈ S/ 25 600 por familia, división propia); PIRCC S/ 25 655 M", "url": "https://andina.pe/agencia/noticia-reconstruyendo-vidas-tras-nino-costero-726636.aspx", "estado": "referencial"},
    "techo_propio": {"nombre": "Bono Techo Propio, construcción en sitio propio 2026: hasta ≈ S/ 33 000 (prensa; el valor cambia por convocatoria y región)", "url": "https://libero.pe/bonos-y-subsidios/peru/2026/03/28/techo-propio-aprueban-bono-de-33-mi-soles-construir-tu-vivienda-propia-bonos-peruanos-2644684", "estado": "referencial"},
    "una_sola_fuerza": {"nombre": "«Una Sola Fuerza», Piura: S/ 16,1 M para 259 familias (≈ S/ 62 200 por familia, división propia); abandonada y con módulos inundados", "url": "https://elbuho.pe/2023/12/piura-ministerio-de-vivienda-abandona-proyecto-una-sola-fuerza-para-damnificados-del-nino-costero/", "estado": "referencial"},
    "bm_bogota": {"nombre": "Banco Mundial/GFDRR (Correa, ed., 2011), Preventive Resettlement..., cap. 5 (Nueva Esperanza, Bogotá): costo medio por hogar reasentado US$ 15 121 (casa + asistencia social, técnica y legal); programa total US$ 17 M (2004-2009)", "url": "https://documents1.worldbank.org/curated/en/674571468047054696/text/702830ESW0P1100ventive0resettlement.txt", "estado": "verificado"},
    "bae": {"nombre": "Bono de Arrendamiento para Emergencias: S/ 500 al mes hasta 24 meses (RM 202-2026-VIVIENDA, vía El Peruano)", "url": "https://elperuano.pe/noticia/296153-familias-damnificadas-por-lluvias-recibiran-bono-de-s500-al-mes-para-acceder-a-un-hogar-seguro", "estado": "referencial"},
    "chosica_150": {"nombre": "Canal N: partida de S/ 150 M para diques y descolmatación en 10 quebradas de Lurigancho-Chosica (fecha de la nota no visible)", "url": "https://canaln.pe/actualidad/chosica-geomalla-quebrada-carosio-requiere-reparacion-n494811", "estado": "referencial"},
    "rimac_2000": {"nombre": "El Peruano: proyecto integral del río Rímac (23 quebradas, 63,5 km) valorizado en más de S/ 2000 M, aún sin financiamiento asegurado", "url": "https://www.elperuano.pe/noticia/300468-presentan-proyectos-de-prevencion-de-desastres", "estado": "referencial"},
    "huaycoloro": {"nombre": "Gestión: solución de la quebrada Huaycoloro supera S/ 305 M; Contraloría alerta incertidumbre", "url": "https://gestion.pe/peru/contraloria-alerta-incertidumbre-en-culminacion-de-obra-para-evitar-inundaciones-en-quebrada-huaycoloro-noticia/", "estado": "referencial"},
    "piura_drenaje": {"nombre": "El Tiempo (4-jul-2026): ANIN estima el drenaje pluvial de Piura, Castilla, Veintiséis de Octubre y Catacaos en S/ 7700 M (730 cuencas ciegas)", "url": "https://eltiempo.pe/local/mas-de-700-cuencas-ciegas-amenazan-a-piuranos/", "estado": "referencial"},
    "piura_drenaje_pob": {"nombre": "Correo (22-feb-2026): el drenaje pluvial de Piura beneficiará a 682 839 habitantes; perfil con 33 % de avance", "url": "https://diariocorreo.pe/edicion/piura/avanzan-estudios-del-proyecto-de-drenaje-pluvial-en-piura-castilla-veintiseis-de-octubre-y-catacaos-noticia/", "estado": "referencial"},
    "piura_defensas": {"nombre": "Correo: la ARCC financió cerca de S/ 400 M en obras de prevención en el río Piura y drenaje (más de 21 km de defensas y diques)", "url": "https://diariocorreo.pe/edicion/piura/piura-la-arcc-financio-obras-de-prevencion-por-cerca-de-s-400-millones-en-rio-y-drenaje-pluvial-noticia/", "estado": "referencial"},
    "piura_integral": {"nombre": "Andina: la solución integral del río Piura superaría los S/ 4000 M (presentaciones al Congreso hablan de ≈ S/ 4986 M)", "url": "https://andina.pe/ingles/noticia-reconstruccion-primera-actividad-solucion-integral-del-rio-piura-sera-salida-al-mar-886315.aspx", "estado": "referencial"},
    "piura_reconst": {"nombre": "Correo: en la región Piura se transfirieron S/ 7219 M para la reconstrucción y se gastaron S/ 4187 M en cinco años", "url": "https://diariocorreo.pe/edicion/piura/retraso-reconstruccion-1092-obras-pendientes-piura-noticia/", "estado": "referencial"},
    "piura_2017_viv": {"nombre": "Mongabay (2023): en 2017 la región Piura tuvo más de 20 400 damnificados, 2300 viviendas inhabitables y 2400 colapsadas", "url": "https://es.mongabay.com/2023/03/desbordes-inundaciones-por-lluvias-en-piura-peru/", "estado": "referencial"},
    "trujillo_quebradas": {"nombre": "Correo (8-jul-2025): obra de las quebradas San Idelfonso y San Carlos por más de S/ 1300 M; cerca de 70 000 personas en la zona de intervención directa y más de 800 000 en Trujillo metropolitano", "url": "https://diariocorreo.pe/edicion/la-libertad/proyecto-quebradas-san-idelfonso-y-san-carlos-protegera-a-mas-de-800-mil-trujillanos-frente-a-lluvias-peru-noticia/", "estado": "referencial"},
    "trujillo_drenaje": {"nombre": "ARCC (ene-2022, presentación al Congreso): drenaje pluvial de Trujillo S/ 260,6 M + S/ 9,7 M", "url": "https://www.congreso.gob.pe/Docs/comisiones2021/pro-inversion/files/presentaciones/drenaje_pluvial.pdf", "estado": "referencial"},
    "san_ildefonso_parcial": {"nombre": "Andina: obras en quebradas de Trujillo con riesgos por falta de seguro y presupuesto; ANIN reconoce que mitigarán solo en parte", "url": "https://andina.pe/agencia/noticia-trujillo-obras-quebradas-presentan-riesgos-falta-seguro-y-presupuesto-1052908.aspx", "estado": "referencial"},
    "dano_publico": {"nombre": "Cálculo propio: daño fuera de la vivienda (pistas, puentes, colegios, agua, salud) repartido entre las 1 114 862 viviendas en riesgo de CENEPRED. Bajo ≈ mitad del central; central = US$ 3124 M (Macroconsult, a mar-2017) × 3,25 / 1 114 862 ≈ S/ 9100; alto = PIRCC S/ 25 655 M / 1 114 862 ≈ S/ 23 000 (incluye prevención y sobrecostos)", "url": "https://rpp.pe/economia/economia/el-nino-costero-danos-ya-suman-s--noticia-1039319", "estado": "referencial"},
    "macroconsult_2017": {"nombre": "RPP (24-mar-2017): Macroconsult estima daños del Niño costero en US$ 3124 M a esa fecha; Lima US$ 574 M", "url": "https://rpp.pe/economia/economia/el-nino-costero-danos-ya-suman-s--noticia-1039319", "estado": "referencial"},
    "mi_abrigo": {"nombre": "Andina: Mi Abrigo en Puno, ≈ S/ 11 M para 755 viviendas (≈ S/ 14 600 por vivienda, división propia)", "url": "https://andina.pe/agencia/noticia-puno-acondicionara-755-viviendas-termicas-para-enfrentar-las-heladas-746698.aspx", "estado": "referencial"},
    "wasiymi": {"nombre": "Andina (dic-2025): 38 viviendas rurales Wasiymi en Cabanillas y Mañazo por más de S/ 2 M (≈ S/ 53 000 por vivienda, división propia)", "url": "https://andina.pe/agencia/noticia-puno-mvcs-entrega-38-viviendas-rurales-wasiymi-cabanillas-y-manazo-1056635.aspx", "estado": "referencial"},
    "sac": {"nombre": "Seguro Agrícola Catastrófico: hasta S/ 1000 por ha (MIDAGRI; ver docs/plan_ayuda.md)", "url": "docs/plan_ayuda.md", "estado": "referencial"},
    "ingreso_inei": {"nombre": "Prensa citando al INEI: ingreso real per cápita S/ 1196 al mes en 2024; línea de pobreza S/ 454 por persona (S/ 1816 para un hogar de 4)", "url": "https://canaln.pe/actualidad/pobreza-monetaria-bajo-276-2024-segun-inei-n483303", "estado": "referencial"},
    "nibs": {"nombre": "NIBS (2019), Natural Hazard Mitigation Saves: subvenciones federales de mitigación ahorran ≈ US$ 6 por cada US$ 1", "url": "https://nibs.org/projects/natural-hazard-mitigation-saves-2019-report", "estado": "verificado"},
    "lifelines": {"nombre": "Banco Mundial (2019), Lifelines: en países de ingreso bajo y medio, infraestructura más resistente rinde ≈ US$ 4 por cada US$ 1 con cambio climático (≈ 2 sin él)", "url": "https://www.worldbank.org/en/news/press-release/2019/06/19/42-trillion-can-be-saved-by-investing-in-more-resilient-infrastructure-new-world-bank-report-finds", "estado": "referencial"},
    "sedapal": {"nombre": "Gestión (14-ago-2023): Sedapal estima S/ 51 222 M para agua al 100 % al 2040", "url": "https://gestion.pe/economia/sedapal-gobiernos-previos-prometieron-100-de-cobertura-pero-eso-es-imposible-noticia/", "estado": "referencial"},
    "cabecera": {"nombre": "Gestión (30-ago-2026): Obras de Cabecera, fase 1 US$ 779,5 M; adjudicación prevista 1.er trimestre 2027", "url": "https://gestion.pe/economia/megaproyecto-para-traer-mas-agua-para-lima-recien-se-adjudicaria-en-el-verano-2027-sus-fases-y-presupuesto-noticia/", "estado": "referencial"},
    "desaladora": {"nombre": "Andina (25-ago-2025): desaladora Lima Norte, US$ 204,77 M para más de 570 000 vecinos", "url": "https://andina.pe/agencia/noticia-lima-norte-tendra-primera-planta-convierte-agua-del-mar-potable-1042275.aspx", "estado": "referencial"},
    "riesgo_distritos": {"nombre": "Este sitio: site/data/riesgo_distritos.json (CENEPRED 2026 + INEI 2020)", "url": "site/data/riesgo_distritos.json", "estado": "verificado"},
    "migracion": {"nombre": "Este sitio: casos de reubicación (Una Sola Fuerza, Bajo Piura, Catacaos, Mirave) y Ley 29869", "url": "docs/migracion.md", "estado": "referencial"},
}

TC = 3.75  # soles por US$ (supuesto propio, para convertir el costo de Bogotá; no ajusta inflación 2009-2026)

# ---------------------------------------------------------------- descuento MEF
def fd(t):
    """Factor de descuento del año t (Anexo 11 MEF: 8 % hasta el año 20, 5,5 % desde el 21)."""
    if t <= 20:
        return 1 / 1.08 ** t
    return 1 / 1.08 ** 20 / 1.055 ** (t - 20)


FD = [fd(t) for t in range(1, H + 1)]
A = sum(FD)

FREC = {
    "historica": {"cada": 9.6, "rango_cada": [5, 22], "nota": "Niño fuerte (≥ +1,5 °C en el índice del sitio), 1950-2025; IC 95 % de 5 a 22 años", "fuente": "sitio_frec"},
    "si_no_se_hace_nada": {"cada": 5.9, "rango_cada": [5.5, 6.5], "nota": "Escenario «Si no se hace nada», 400 futuros del simulador del sitio", "fuente": "sitio_frec"},
}

# ---------------------------------------------------------------- parámetros por caso
# Cada parámetro: [bajo, central, alto], fuente/estado y nota. Montos en soles por hogar.
# «bajo» y «alto» son valores bajos/altos de cada número, no escenarios a favor de una opción.
def P(b, c, a, estado, fuente=None, nota=""):
    return {"bajo": b, "central": c, "alto": a, "estado": estado, "fuente": fuente, "nota": nota}


ING = P(1816, 2000, 2500, "supuesto propio", "ingreso_inei", "Ingreso mensual del hogar expuesto: entre la línea de pobreza de un hogar de 4 (S/ 1816) y la mitad del promedio nacional por hogar (4 × S/ 1196)")

CASOS = [
    {
        "id": "quebradas",
        "nombre": "Asentamientos en quebradas activas y cauces",
        "ejemplos": "Piura, Lambayeque, La Libertad (El Porvenir, La Esperanza, Alto Trujillo) y Lima (Chosica, Carapongo, Huachipa)",
        "distritos": [["LIMA", "LURIGANCHO"], ["LIMA", "CHACLACAYO"], ["LIMA", "ATE"], ["LA LIBERTAD", "EL PORVENIR"], ["LA LIBERTAD", "LA ESPERANZA"], ["LA LIBERTAD", "ALTO TRUJILLO"]],
        "reubicar_viable": True,
        "p": {
            "danio_publico": P(4500, 9100, 23000, "referencial", "dano_publico", "Daño a infraestructura pública por hogar expuesto y por evento grande (2017 como referencia; cifras de 2017 y viviendas en riesgo de 2025)"),
            "p_destruida": P(0.10, 0.25, 0.50, "supuesto propio", "indeci_2017", "Probabilidad de que la casa se destruya o quede inhabitable en un Niño fuerte. Promedio nacional 2017: 63 802 / 1 114 862 viviendas en riesgo ≈ 5,7 % (cálculo propio con INDECI y CENEPRED); en el cauce mismo es mucho mayor"),
            "p_afectada": P(0.40, 0.50, 0.50, "supuesto propio", "indeci_2017", "Promedio nacional 2017: 350 181 / 1 114 862 ≈ 31 %"),
            "casa": P(25600, 40000, 62200, "referencial", "arcc_viv", "Reponer la casa: S/ 25 600 (ARCC 2018, por familia), S/ 33 000 (Techo Propio 2026), S/ 62 200 (Una Sola Fuerza)"),
            "bienes": P(5000, 10000, 20000, "supuesto propio", None, "Muebles, enseres, herramientas"),
            "alquiler": P(12000, 12000, 12000, "referencial", "bae", "Bono de arrendamiento: S/ 500 × 24 meses"),
            "meses_sin_ingreso": P(0.5, 1, 2, "supuesto propio", None, "Meses de ingreso perdidos por evento (hogar destruido)"),
            "reparacion": P(0.10, 0.15, 0.20, "supuesto propio", None, "Reparación de una casa afectada, como fracción del valor de la casa"),
            "c_proteccion": P(10000, 20000, 50000, "supuesto propio", "chosica_150", "S/ 150 M para 10 quebradas = S/ 15 M por quebrada; dividido entre 1500, 750 o 300 viviendas expuestas por quebrada (número de viviendas: sin dato). Rímac integral > S/ 2000 M y Huaycoloro > S/ 305 M confirman el orden de magnitud"),
            "mantenimiento": P(0.01, 0.02, 0.03, "supuesto propio", None, "Mantenimiento anual (descolmatar diques) como fracción de la inversión"),
            "eficacia": P(0.50, 0.70, 0.85, "supuesto propio", "san_ildefonso_parcial", "Fracción del daño que evita la obra; ANIN admite que San Idelfonso mitiga solo en parte"),
            "anio_proteccion": P(1, 4, 8, "supuesto propio", "huaycoloro", "Año desde el que la obra protege; las obras de 2017 llevan años de atraso"),
            "c_reubicacion": P(56700, 80000, 120000, "supuesto propio", "bm_bogota", "Casa + suelo seguro con agua, desagüe y vías + acompañamiento. Bajo = Bogotá US$ 15 121 × 3,75; Una Sola Fuerza (S/ 62 200) no incluía servicios completos ni suelo seguro"),
            "perdida_ingreso": P(0.10, 0.20, 0.35, "supuesto propio", "migracion", "Fracción del ingreso que se pierde tras mudarse (empleo lejos, redes rotas)"),
            "anios_perdida": P(2, 4, 6, "supuesto propio", "migracion", "Años que dura esa pérdida"),
            "anio_reubicacion": P(2, 3, 6, "supuesto propio", "migracion", "Año desde el que la familia ya vive en el sitio nuevo (Mirave: más de 3 años solo para aprobar)"),
            "residual": P(0.05, 0.15, 0.40, "supuesto propio", "migracion", "Daño que queda: familias que vuelven al lote (Mirave) o sitio nuevo mal elegido (Una Sola Fuerza se inundó)"),
        },
    },
    {
        "id": "bajo_piura",
        "nombre": "Bajo Piura y Catacaos (inundación del río Piura)",
        "ejemplos": "Catacaos, Cura Mori, El Tallán, La Arena, La Unión, Bernal, Vice, Cristo Nos Valga",
        "distritos": [["PIURA", d] for d in ["CATACAOS", "CURA MORI", "EL TALLAN", "LA ARENA", "LA UNION"]] + [["PIURA", d] for d in ["BERNAL", "VICE", "CRISTO NOS VALGA", "BELLAVISTA DE LA UNION", "RINCONADA LLICUAR"]],
        "reubicar_viable": True,
        "p": {
            "danio_publico": P(4500, 9100, 23000, "referencial", "dano_publico", "Daño a infraestructura pública por hogar expuesto y por evento grande (2017 como referencia; cifras de 2017 y viviendas en riesgo de 2025)"),
            "p_destruida": P(0.05, 0.15, 0.35, "supuesto propio", "piura_2017_viv", "Región Piura 2017: 2300 inhabitables + 2400 colapsadas; en Catacaos se rehicieron 1737 casas en el mismo lote"),
            "p_afectada": P(0.30, 0.50, 0.60, "supuesto propio", "indeci_2017", ""),
            "casa": P(25600, 33000, 62200, "referencial", "techo_propio", "Casa en sitio propio (Techo Propio) a módulo de Una Sola Fuerza"),
            "bienes": P(5000, 10000, 20000, "supuesto propio", None, "Enseres + animales menores + semillas"),
            "alquiler": P(12000, 12000, 12000, "referencial", "bae", ""),
            "meses_sin_ingreso": P(2, 4, 6, "supuesto propio", "sac", "Campaña agrícola perdida; el SAC paga hasta S/ 1000 por ha y no cubre todo"),
            "reparacion": P(0.10, 0.15, 0.20, "supuesto propio", None, ""),
            "c_proteccion": P(5600, 15000, 24000, "supuesto propio", "piura_integral", "Bajo: S/ 400 M de defensas (ARCC) / ≈ 71 000 hogares del Bajo Piura. Alto: S/ 4986 M (río integral) / ≈ 208 000 hogares de Piura metropolitana + Bajo Piura"),
            "mantenimiento": P(0.01, 0.02, 0.03, "supuesto propio", None, ""),
            "eficacia": P(0.60, 0.75, 0.90, "supuesto propio", None, "Diques + cauce + salida al mar; un caudal mayor al de diseño los supera"),
            "anio_proteccion": P(2, 5, 10, "supuesto propio", "piura_integral", "La solución integral sigue en estudios desde 2018"),
            "c_reubicacion": P(56700, 80000, 120000, "supuesto propio", "bm_bogota", ""),
            "perdida_ingreso": P(0.20, 0.30, 0.50, "supuesto propio", "una_sola_fuerza", "Lejos de chacras y animales: la razón por la que las familias no se mudaron"),
            "anios_perdida": P(3, 5, 8, "supuesto propio", "migracion", ""),
            "anio_reubicacion": P(2, 4, 7, "supuesto propio", "una_sola_fuerza", "Una Sola Fuerza: prometida en 60 días, abandonada a los 6 años"),
            "residual": P(0.10, 0.25, 0.50, "supuesto propio", "migracion", "Familias que vuelven a la chacra y al lote"),
        },
    },
    {
        "id": "ciudades",
        "nombre": "Ciudades costeras grandes (defensa + drenaje)",
        "ejemplos": "Piura-Castilla-Veintiséis de Octubre, Trujillo, Chiclayo",
        "distritos": [["PIURA", "PIURA"], ["PIURA", "CASTILLA"], ["PIURA", "VEINTISEIS DE OCTUBRE"], ["LA LIBERTAD", "TRUJILLO"], ["LA LIBERTAD", "VICTOR LARCO HERRERA"], ["LAMBAYEQUE", "CHICLAYO"], ["LAMBAYEQUE", "JOSE LEONARDO ORTIZ"], ["LAMBAYEQUE", "LA VICTORIA"]],
        "reubicar_viable": False,
        "p": {
            "danio_publico": P(4500, 9100, 23000, "referencial", "dano_publico", "Daño a infraestructura pública por hogar expuesto y por evento grande (2017 como referencia; cifras de 2017 y viviendas en riesgo de 2025)"),
            "p_destruida": P(0.01, 0.03, 0.06, "supuesto propio", "indeci_2017", "En la ciudad la mayoría de casas se inunda pero no colapsa; promedio nacional 2017 ≈ 5,7 % de las viviendas en riesgo"),
            "p_afectada": P(0.20, 0.35, 0.50, "supuesto propio", "indeci_2017", ""),
            "casa": P(40000, 60000, 90000, "supuesto propio", None, "Vivienda urbana de material noble"),
            "bienes": P(5000, 10000, 20000, "supuesto propio", None, ""),
            "alquiler": P(12000, 12000, 12000, "referencial", "bae", ""),
            "meses_sin_ingreso": P(0.5, 1, 2, "supuesto propio", None, "Ciudad paralizada, colegios y negocios cerrados"),
            "reparacion": P(0.05, 0.10, 0.15, "supuesto propio", None, ""),
            "c_proteccion": P(7900, 25000, 45000, "referencial", "piura_drenaje", "Bajo: Trujillo (S/ 1300 M quebradas + S/ 270 M drenaje) / 800 000 habitantes × 4 (si se divide solo entre los 70 000 de intervención directa sale ≈ S/ 74 000 por hogar). Alto: drenaje de Piura S/ 7700 M / 682 839 habitantes × 4 (sin contar el río). Central: supuesto intermedio"),
            "mantenimiento": P(0.01, 0.02, 0.03, "supuesto propio", None, ""),
            "eficacia": P(0.60, 0.75, 0.90, "supuesto propio", None, ""),
            "anio_proteccion": P(3, 6, 10, "supuesto propio", "piura_drenaje_pob", "El drenaje de Piura sigue en perfil (33 %)"),
            "c_reubicacion": P(56700, 80000, 120000, "supuesto propio", "bm_bogota", "Solo vivienda y suelo: no cuenta rehacer hospitales, universidades, puerto ni empresas"),
            "perdida_ingreso": P(0.10, 0.20, 0.35, "supuesto propio", None, "Pérdida de la economía urbana (empleo y clientes)"),
            "anios_perdida": P(3, 5, 10, "supuesto propio", None, ""),
            "anio_reubicacion": P(5, 10, 20, "supuesto propio", None, "Mudar cientos de miles de personas tomaría décadas"),
            "residual": P(0.05, 0.10, 0.20, "supuesto propio", None, ""),
        },
    },
    {
        "id": "altoandino",
        "nombre": "Comunidades altoandinas con sequía y heladas",
        "ejemplos": "Puno (Collao, Chucuito, Lampa, Carabaya)",
        "distritos": "PUNO (todo el departamento)",
        "reubicar_viable": False,
        "p": {
            "danio_publico": P(0, 0, 0, "sin_dato", None, "Daño público por sequía en Puno: sin dato"),
            "p_destruida": P(0.0, 0.0, 0.0, "supuesto propio", None, "La sequía no tumba casas: el daño es cosecha, ganado y salud"),
            "p_afectada": P(0.0, 0.0, 0.0, "supuesto propio", None, ""),
            "casa": P(0, 0, 0, "sin_dato", None, ""),
            "bienes": P(0, 0, 0, "sin_dato", None, ""),
            "alquiler": P(0, 0, 0, "sin_dato", None, ""),
            "meses_sin_ingreso": P(1, 2, 4, "supuesto propio", "sac", "Pérdida de cosecha y animales en un año seco ligado a El Niño, en meses de ingreso. Pérdida oficial por familia: sin dato"),
            "reparacion": P(0, 0, 0, "sin_dato", None, ""),
            "c_proteccion": P(3000, 8000, 15000, "supuesto propio", "mi_abrigo", "Cosecha de agua, cobertizo y forraje por familia (costo unitario: sin dato). Vivienda térmica Mi Abrigo ≈ S/ 14 600 y Wasiymi ≈ S/ 53 000 protegen de heladas, que llegan todos los años, no solo con El Niño"),
            "mantenimiento": P(0.02, 0.03, 0.05, "supuesto propio", None, ""),
            "eficacia": P(0.30, 0.50, 0.70, "supuesto propio", None, ""),
            "anio_proteccion": P(1, 2, 3, "supuesto propio", None, "Obras chicas, se hacen en una temporada"),
            "c_reubicacion": P(56700, 80000, 120000, "supuesto propio", "bm_bogota", ""),
            "perdida_ingreso": P(0.30, 0.50, 0.70, "supuesto propio", None, "Dejar tierra y ganado: se pierde casi todo el sustento"),
            "anios_perdida": P(5, 8, 12, "supuesto propio", None, ""),
            "anio_reubicacion": P(2, 4, 6, "supuesto propio", None, ""),
            "residual": P(0.0, 0.0, 0.0, "supuesto propio", None, "En el sitio nuevo no hay sequía agrícola porque ya no hay chacra"),
        },
    },
]

NIVELES = ("bajo", "central", "alto")

# Variante: zona de riesgo «no mitigable» (Ley 29869): la obra cuesta mucho por casa y protege poco.
NO_MITIGABLE = {
    "base": "quebradas",
    "nombre": "Quebrada activa «no mitigable» (pocas casas en el mismo cauce)",
    "cambios": {
        "p_destruida": P(0.40, 0.50, 0.70, "supuesto propio", None, "Casas en el cauce mismo"),
        "c_proteccion": P(40000, 60000, 100000, "supuesto propio", None, "Pocas casas para repartir el costo de la obra"),
        "eficacia": P(0.10, 0.20, 0.30, "supuesto propio", None, "La obra apenas reduce el daño (eso define «no mitigable»)"),
    },
}


def valores(caso, nivel):
    return {k: v[nivel] for k, v in caso["p"].items()} | {"ingreso": ING[nivel]}


def danio_evento(v):
    ing = v["ingreso"]
    destruida = v["casa"] + v["bienes"] + v["alquiler"] + v["meses_sin_ingreso"] * ing
    afectada = v["reparacion"] * v["casa"] + 0.5 * ing
    d = v["p_destruida"] * destruida + v["p_afectada"] * afectada
    if v["p_destruida"] == 0 and v["p_afectada"] == 0:  # sequía: solo ingreso perdido
        d = v["meses_sin_ingreso"] * ing
    return d + v.get("danio_publico", 0)


def vp(v, lam):
    d = danio_evento(v)
    nada = sum(lam * d * f for f in FD)
    cp = v["c_proteccion"]
    prot = cp + sum(v["mantenimiento"] * cp * f for f in FD)
    prot += sum(lam * d * f * (1 if t < v["anio_proteccion"] else 1 - v["eficacia"]) for t, f in enumerate(FD, 1))
    reub = v["c_reubicacion"]
    perdida_anual = v["perdida_ingreso"] * v["ingreso"] * 12
    reub += sum(perdida_anual * f for t, f in enumerate(FD, 1) if t <= v["anios_perdida"])
    reub += sum(lam * d * f * (1 if t < v["anio_reubicacion"] else v["residual"]) for t, f in enumerate(FD, 1))
    return {"nada": nada, "proteger": prot, "reubicar": reub, "danio_evento": d}


def umbral(v):
    """Frecuencia (eventos/año) a partir de la cual reubicar es lo más barato. Búsqueda por bisección."""
    def gana(lam):
        r = vp(v, lam)
        return r["reubicar"] < min(r["nada"], r["proteger"])
    lo, hi = 1e-4, 1.0
    if not gana(hi):
        return None
    for _ in range(60):
        mid = (lo + hi) / 2
        if gana(mid):
            hi = mid
        else:
            lo = mid
    return hi


def umbral_danio(v, lam):
    """Daño por evento y por hogar (S/) a partir del cual reubicar es lo más barato, con la frecuencia dada."""
    d0 = danio_evento(v)
    def gana(k):
        w = dict(v)
        for x in ("p_destruida", "p_afectada", "danio_publico", "meses_sin_ingreso"):
            w[x] = v[x] * k
        r = vp(w, lam)
        return r["reubicar"] < min(r["nada"], r["proteger"])
    lo, hi = 0.0, 1000.0
    if d0 == 0 or not gana(hi):
        return None
    for _ in range(60):
        mid = (lo + hi) / 2
        if gana(mid):
            hi = mid
        else:
            lo = mid
    return hi * d0


def umbral_proteger(v):
    """Frecuencia a partir de la cual proteger cuesta menos que no hacer nada."""
    lo, hi = 1e-4, 1.0
    r = vp(v, hi)
    if r["proteger"] >= r["nada"]:
        return None
    for _ in range(60):
        mid = (lo + hi) / 2
        r = vp(v, mid)
        if r["proteger"] < r["nada"]:
            hi = mid
        else:
            lo = mid
    return hi


def poblacion(caso):
    dist = json.load(open(RAIZ / "site" / "data" / "riesgo_distritos.json"))["distritos"]
    if caso["distritos"] == "PUNO (todo el departamento)":
        sel = [x for x in dist if x["departamento"] == "PUNO"]
        muy = [x for x in sel if x["riesgo"]["heladas_friaje"]["nivel"] == "muy alto"]
        return {"habitantes_distritos": sum(x["poblacion"]["valor"] or 0 for x in sel), "n_distritos": len(sel),
                "habitantes_heladas_muy_alto": sum(x["poblacion"]["valor"] or 0 for x in muy),
                "habitantes_sequia_muy_alto": sum(x["poblacion"]["valor"] or 0 for x in sel if x["riesgo"]["sequia"]["nivel"] == "muy alto"),
                "nota": "Población total de los distritos (INEI 2020), no solo la expuesta.", "fuente": "riesgo_distritos"}
    sel = [x for x in dist if [x["departamento"], x["distrito"]] in caso["distritos"]]
    return {"habitantes_distritos": sum(x["poblacion"]["valor"] or 0 for x in sel), "n_distritos": len(sel),
            "niveles_lluvias": {x["distrito"].title(): x["riesgo"]["lluvias_fen"]["nivel"] for x in sel},
            "nota": "Población total de los distritos (INEI 2020). La parte que vive en el cauce o la quebrada: sin dato.", "fuente": "riesgo_distritos"}


def r0(x):
    return None if x is None else int(round(x, -2))


def main():
    salida_casos = []
    base = next(c for c in CASOS if c["id"] == NO_MITIGABLE["base"])
    nm = {**base, "id": "no_mitigable", "nombre": NO_MITIGABLE["nombre"], "ejemplos": "Viviendas en el cauce de una quebrada que se activa (p. ej. partes de Chosica, Mirave)", "distritos": base["distritos"], "p": {**base["p"], **NO_MITIGABLE["cambios"]}}
    for c in CASOS + [nm]:
        res = {}
        for fk, fr in FREC.items():
            lam = 1 / fr["cada"]
            por_nivel = {n: vp(valores(c, n), lam) for n in NIVELES}
            filas = {}
            for op in ("nada", "proteger", "reubicar"):
                vals = [por_nivel[n][op] for n in NIVELES]
                filas[op] = {"central": r0(por_nivel["central"][op]), "rango": [r0(min(vals)), r0(max(vals))]}
            mejor = {n: min(("nada", "proteger", "reubicar"), key=lambda o: por_nivel[n][o]) for n in NIVELES}
            res[fk] = {"vp": filas, "mejor_opcion": mejor, "danio_por_evento": {n: r0(por_nivel[n]["danio_evento"]) for n in NIVELES}}
        um = {}
        for n in NIVELES:
            u = umbral(valores(c, n))
            up = umbral_proteger(valores(c, n))
            ud = {fk: r0(umbral_danio(valores(c, n), 1 / fr["cada"])) for fk, fr in FREC.items()}
            um[n] = {"reubicar_conviene_si_un_nino_fuerte_cada_menos_de_anios": None if u is None else round(1 / u, 1),
                     "reubicar_conviene_si_danio_por_evento_supera": ud,
                     "proteger_conviene_si_cada_menos_de_anios": None if up is None else round(1 / up, 1)}
        # relación beneficio/costo de proteger (frente a no hacer nada), central
        bc = {}
        for fk, fr in FREC.items():
            v = valores(c, "central")
            r = vp(v, 1 / fr["cada"])
            costo = v["c_proteccion"] * (1 + v["mantenimiento"] * A)
            evitado = r["nada"] - (r["proteger"] - costo)
            bc[fk] = round(evitado / costo, 2) if costo else None
        salida_casos.append({
            "id": c["id"], "nombre": c["nombre"], "ejemplos": c["ejemplos"], "reubicar_viable_en_la_practica": c["reubicar_viable"],
            "poblacion": poblacion(c), "resultados": res, "umbral": um, "beneficio_costo_proteger_central": bc,
            "parametros": {k: v for k, v in c["p"].items()},
        })

    lima = {
        "id": "lima_agua",
        "nombre": "Lima y el agua (estrés hídrico, no abandono)",
        "por_que_no_hay_vp": "El daño esperado del estrés hídrico por año Niño no tiene cifra publicada (sin_dato). Ninguna fuente seria proyecta abandonar Lima; se compara costo por persona de asegurar agua frente a mudar gente.",
        "cifras": [
            {"texto": "Agua al 100 % al 2040", "valor_soles_por_persona": round(51222e6 / 11e6), "calculo": "S/ 51 222 M / ≈ 11 M habitantes de Lima y Callao (población: supuesto propio redondeado)", "fuente": "sedapal", "estado": "referencial"},
            {"texto": "Desaladora Lima Norte", "valor_soles_por_persona": round(204.77e6 * TC / 570000), "calculo": f"US$ 204,77 M × {TC} / 570 000 vecinos", "fuente": "desaladora", "estado": "referencial"},
            {"texto": "Obras de Cabecera, fase 1", "valor_soles_total_millones": round(779.5 * TC), "calculo": f"US$ 779,5 M × {TC}", "fuente": "cabecera", "estado": "referencial"},
            {"texto": "Reubicar (solo vivienda y suelo)", "valor_soles_por_persona": round(80000 / 4), "calculo": "S/ 80 000 por hogar / 4 personas (supuesto central de este análisis), sin contar empleo ni ciudad nueva", "fuente": "bm_bogota", "estado": "supuesto propio"},
        ],
        "conclusion": "Asegurar agua cuesta del orden de S/ 1300 a 4700 por limeño; mudar a una persona, más de S/ 20 000 solo en vivienda. El problema de Lima es la demora de las obras (Obras de Cabecera: diseñada hace 25 años, aún sin adjudicar), no la falta de un lugar adonde ir.",
    }

    out = {
        "meta": {
            "titulo": "¿Quedarse y proteger o reubicar? Costo-beneficio por tipo de caso",
            "fecha": "2026-12-01",
            "script": "etl/costo_beneficio.py",
            "unidad": "soles por hogar expuesto, valor presente a 30 años (precios corrientes de cada fuente, sin ajustar inflación)",
            "horizonte_anios": H,
            "descuento": {"tasa_anios_1_20": 0.08, "tasa_anios_21_30": 0.055, "factor_anualidad_30": round(A, 3), "fuente": "mef_tsd"},
            "frecuencias": FREC,
            "tipo_cambio": {"valor": TC, "estado": "supuesto propio"},
            "estados": {"verificado": "Leído en la fuente original.", "referencial": "Prensa, nota oficial o división propia de cifras publicadas.", "supuesto propio": "Valor elegido para este análisis; se muestra su rango.", "sin_dato": "No se encontró cifra."},
            "omitido": [
                "Vidas: no se valorizan (2017: 162 muertos en todo el país). Incluirlas hace más atractivas la protección y la reubicación.",
                "Daño a carreteras, colegios, salud y empresas: se cuenta solo lo del hogar.",
                "Niños seguidos: si el siguiente llega antes de terminar de reconstruir, el daño crece; aquí cada evento es independiente.",
                "El índice del sitio es el Pacífico central; el Niño costero de 2017 golpeó sin ser «fuerte» en ese índice. La frecuencia es una aproximación.",
                "Costo de impedir que se vuelva a ocupar la zona que se deja (Ley 29869, arts. 19 y 21): sin dato.",
            ],
            "comparacion_literatura": "Proteger rinde ≈ 4 a 6 por 1 en estudios internacionales (Lifelines 2019; NIBS 2019). Sirve de control: si el modelo diera mucho más o mucho menos, algo estaría mal.",
        },
        "fuentes": F,
        "casos": salida_casos,
        "lima_agua": lima,
    }
    SALIDA.write_text(json.dumps(out, ensure_ascii=False, indent=1))
    # resumen en consola
    for c in salida_casos:
        print(f"\n== {c['nombre']}")
        for fk in FREC:
            r = c["resultados"][fk]
            print(f"  {fk:20s} daño/evento {r['danio_por_evento']}  " + "  ".join(f"{op}: {r['vp'][op]['central']:>8,} [{r['vp'][op]['rango'][0]:,}-{r['vp'][op]['rango'][1]:,}]" for op in ("nada", "proteger", "reubicar")) + f"  mejor {r['mejor_opcion']}")
        print("  umbral:", c["umbral"], " B/C proteger:", c["beneficio_costo_proteger_central"])
    print("\nfactor anualidad", round(A, 3))


if __name__ == "__main__":
    main()
