# Zonas afectadas por El Niño: datos, fuentes y límites

Tres archivos generados por `etl/zonas.py` (solo biblioteca estándar):

```
~/.venvs/nino-2046/bin/python etl/zonas.py
```

| Archivo | Contenido | Tamaño |
|---|---|---|
| `site/data/mundo.json` | Contornos de 176 países (Natural Earth 1:110m) | ≈125 KB |
| `site/data/zonas_mundo.json` | 22 regiones del mundo con impacto documentado | ≈31 KB |
| `site/data/zonas_peru.json` | 25 departamentos: impacto, población, daños, exposición, contornos | ≈89 KB |

Insumos descargados en `data/raw/zonas/` (≈21 MB, casi todo PDF de respaldo: conviene no subirlos a git;
el script solo necesita el GeoJSON de Natural Earth, que vuelve a descargar si falta, y el JSON de Wikipedia). Las cifras curadas (daños y ejemplos históricos)
están escritas en `etl/zonas.py`, cada una con su fuente.

## Qué significa `estado`

- **verificado**: la cifra se localizó en la fuente original (PDF o página oficial, artículo
  científico) o en dos fuentes independientes que coinciden.
- **referencial**: fuente secundaria única (prensa que cita a la entidad), cifra redondeada,
  cifras que varían entre fuentes, síntesis cualitativa, o atribución a El Niño discutida.
- **sin_dato**: no se encontró cifra verificable; el valor es `null`. No equivale a cero.

## 1. `mundo.json`

Fuente: Natural Earth, *Admin 0 – Countries*, 1:110m (dominio público), GeoJSON del repositorio
`nvkelso/natural-earth-vector`. Método: solo anillos exteriores, Douglas-Peucker con tolerancia
0.04°, 1 decimal, sin Antártida. 9,378 vértices.

```json
{
  "meta": {"fuente": "...", "url": "...", "coordenadas": "[lon, lat] ...", "notas": ["..."], "paises": 176, "vertices": 9378},
  "paises": [
    {"iso3": "PER", "nombre": "Perú", "poligonos": [[[-69.9,-4.3],[-70.8,-4.3], "...", [-69.9,-4.3]]]}
  ]
}
```

- `poligonos`: lista de anillos cerrados `[[lon,lat],...]`, del más largo al más corto.
- `iso3`: ISO 3166-1 alfa-3. Natural Earth no lo trae para cinco entidades; se usa `ADM0_A3`:
  `FRA`, `NOR` (válidos) y `CYN`, `SOL`, `KOS` (no son códigos ISO).
- Límites: sin huecos (Lesoto se dibuja encima de Sudáfrica), islas pequeñas ausentes,
  fronteras a escala mundial. Sirve para ubicar, no para medir.

## 2. `zonas_mundo.json`

```json
{
  "meta": {"descripcion": "...", "tipos": {"sequia": "Sequía", "...": "..."}, "senal": {"...": "..."},
           "estados": {"...": "..."}, "advertencia": "...", "fuentes_generales": [{"nombre": "...", "url": "..."}], "zonas": 22},
  "global": [
    {"evento": "El Niño 1997-98", "anio": "1997-1998", "dato": "US$ 5.7 billones ...", "fuente": "...", "url": "...", "estado": "verificado", "nota": "..."}
  ],
  "zonas": [
    {
      "id": "amazonia_norte",
      "nombre": "Amazonía norte y Guayanas",
      "ambito": "latam",
      "paises": ["BRA", "COL", "VEN", "GUY", "SUR", "PER"],
      "tipo": "sequia",
      "tipos": ["sequia", "incendios"],
      "temporada": "julio-marzo",
      "senal": "robusta",
      "descripcion": "Ríos en mínimos históricos, ...",
      "centro": [-60.2, 0.1],
      "caja": [-70, -6, -49, 6],
      "poligono": [[-70,-5],[-70,4],[-60,6],[-51,5],[-49,0],[-52,-4],[-60,-6]],
      "ejemplo": {"evento": "...", "anio": "2023", "dato": "El río Negro ... 12.70 m ...", "fuente": "...", "url": "...", "estado": "verificado", "nota": "..."},
      "ejemplos_extra": [],
      "fuente_principal": {"nombre": "NOAA Climate Prediction Center — ...", "url": "..."},
      "estado": "verificado"
    }
  ]
}
```

- `tipo` (uno, para el color): `lluvia_extrema`, `sequia`, `calor`, `incendios`, `pesca`. `tipos` lista todos.
- `ambito`: `latam` (11 zonas) o `mundo` (11 zonas).
- `poligono`: abierto (sin repetir el primer punto), `[lon,lat]`. `caja` = `[lon_min, lat_min, lon_max, lat_max]`.
- `estado` de la zona = estado de su `ejemplo` principal. `nota` es opcional.
- `senal`: `robusta` / `moderada`, clasificación cualitativa propia (referencial).
- `global`: tres cifras mundiales (Callahan y Mankin 2023; OMM/NOAA).

Fuentes de la geografía y la temporada: mapas *Warm Episode Relationships* de NOAA CPC, IRI
(*ENSO Essentials*) y Ropelewski y Halpert (1987). Cada ejemplo histórico cita su propia fuente.

Límites:

- **Los polígonos están dibujados a mano** sobre esos mapas. Son ilustrativos: no son límites
  oficiales ni áreas de pronóstico, y algunos se solapan (Gran Barrera / Australia oriental).
- Un ejemplo es lo que ocurrió en un evento, no lo que ocurrirá. Varias cifras mezclan El Niño
  con otras causas (Poopó: desvío de agua; Indonesia: quemas provocadas; Caribe: calentamiento global).
- 4 zonas son `referencial`: altiplano, Colombia-Venezuela, México y Chile central.
- Las cifras CAF de Bolivia, Colombia y Venezuela y el rango de daños mundiales de 1997-98 vienen
  del deck previo del autor (`charla-elnino-api-2026`); no se reabrió la fuente original, por eso
  quedan como `referencial`.
- EE. UU. 1997-98 se incluye a propósito con su saldo neto positivo (Changnon 1999): El Niño no
  perjudica a todos por igual.
- Enlaces comprobados el 30-nov-2026. Rechazan clientes automáticos (403/302) aunque existen:
  science.org, sciencedirect.com, undp.org, cpc.ncep.noaa.gov, enfen.imarpe.gob.pe y scioteca.caf.com
  (este último apunta a la portada del repositorio, no al libro).

## 3. `zonas_peru.json`

```json
{
  "meta": {"impactos": {"...": "..."}, "impacto_nota": "...", "impacto_fuentes": [], "poblacion_fuente": {},
           "poblacion_2025_fuente": {}, "danos_2017": {"fuente": {}, "corte": "2017-07-04", "procesamiento_pct": 95.5, "total_nacional": {}, "notas": []},
           "danos_1997_98": {"total_nacional": {}, "notas": []},
           "exposicion_quebradas": {"fuente": {}, "fecha_aviso": "2026-11-21", "niveles": {"2": "...", "3": "...", "4": "..."}, "total_nacional": {}, "notas": []},
           "contornos": {}, "estados": {}},
  "departamentos": [
    {
      "ubigeo": "24", "id": "TUMBES", "nombre": "Tumbes", "zona": "costa_norte",
      "centro": [-80.54, -3.86],
      "impacto_principal": "lluvia_inundacion",
      "impactos": ["lluvia_inundacion", "huaicos"],
      "impacto_descripcion": "Lluvias torrenciales, desbordes de ríos ...",
      "impacto_estado": "referencial",
      "poblacion": {"valor": 224863, "anio": 2017, "tipo": "censo (población censada)", "estado": "verificado"},
      "poblacion_2025": {"valor": 256691, "tipo": "censo 2025 según Wikipedia", "estado": "referencial"},
      "danos_2017": {"damnificados": 1327, "afectados": 73757, "fallecidos": 0, "heridos": 0, "desaparecidos": 0,
                     "viviendas_destruidas_inhabitables": 313, "viviendas_afectadas": 20390,
                     "pct_poblacion_damnificada_afectada": 33.4, "estado": "verificado",
                     "emergencia_provincias": 3, "emergencia_distritos": 13},
      "danos_1997_98": {"damnificados": {"valor": 20128, "estado": "verificado", "fuente": "...", "url": "...", "nota": "..."},
                        "viviendas_impactadas_inundacion": {"valor": 3527, "estado": "verificado", "fuente": "...", "url": "...", "nota": "..."}},
      "exposicion_quebradas": {"ccpp": 33, "poblacion": 4078, "viviendas": 1512, "nivel_max": 4,
                               "por_nivel": {"2": {"ccpp": 4, "poblacion": 11, "viviendas": 8}, "3": {"ccpp": 16, "poblacion": 1844, "viviendas": 712}, "4": {"ccpp": 13, "poblacion": 2223, "viviendas": 792}},
                               "pct_poblacion_2017": 1.8, "estado": "verificado"},
      "poligonos": [[[-80.49,-4.08],[-80.52,-4.11], "...", [-80.49,-4.08]]]
    }
  ]
}
```

- `impacto_principal`: `lluvia_inundacion`, `huaicos`, `sequia_heladas`, `senal_debil`.
- `zona`: `costa_norte`, `costa_central_vertiente_occidental`, `sierra_norte`, `sierra_central`, `sierra_sur`, `selva`.
- `danos_2017`: si el departamento no está en la tabla del INDECI, todos los campos son `null`
  y `estado` = `sin_dato`. `emergencia_*` vale 0 si no hubo declaratoria.
- `danos_1997_98`: cada campo es `{valor, estado, fuente?, url?, nota?}`.
- `exposicion_quebradas.nivel_max`: `null` si el departamento no aparece en el aviso.
- `poligonos`: anillos cerrados, 2 decimales (Puno tiene dos).

### Fuentes

| Dato | Fuente | Estado |
|---|---|---|
| Población 2017 | INEI, Censos Nacionales 2017 (población censada). Las 25 cifras suman el total nacional 29,381,884 y coinciden con la tabla de Wikipedia | verificado |
| Población 2025 | Wikipedia, *Anexo: Departamentos del Perú por población* (columna Censo 2025); no contrastada con INEI. Lima = Lima Metropolitana + Lima Provincias | referencial |
| Daños 2017 | INDECI, *Compendio Estadístico 2017 – Gestión Reactiva*, cap. I, págs. 13-16 (SINPAD/COEN al 4-jul-2017, 95.5 % procesado). La suma de filas coincide con la fila TOTAL en las 7 columnas | verificado |
| Daños 1997-98, total | INDECI-CEPIG (2015): 531,104 damnificados (dic-jun); US$ 3,500 millones (CAF) | verificado |
| Damnificados 1997-98: Tumbes | INDECI-CEPIG (2015) | verificado |
| Damnificados 1997-98: Piura, Lambayeque, La Libertad, Ica | Perú21 (2015) citando a INDECI; Piura e Ica redondeadas | referencial |
| Viviendas impactadas 1997-98 (4 dptos. del norte) | Machuca, Takahashi y Martínez (2014), Boletín Técnico IGP 1(12), tabla 2 | verificado |
| Exposición | Aviso SENAMHI de activación de quebradas del 2026-11-21, vía `observatorio-ambiental-peruano/public/data/nino/quebradas.json`; las sumas coinciden con el resumen del archivo | verificado |
| Tipología de impacto | Síntesis propia: Lavado y Espinoza (2014), INDECI-CEPIG (2015), daños INDECI 2017 | referencial |
| Contornos | `peru-departamentos.geojson` del Observatorio Ambiental Peruano (campo `NOMBDEP`) | — |

### Límites

- **2017 es un informe preliminar** con 13 departamentos. El propio INDECI se contradice: el texto
  habla de 1,782,316 personas entre damnificadas y afectadas y la tabla suma 1,739,504. Se usa la tabla.
  Las celdas en blanco del original se registraron como 0.
- **1997-98 no tiene tabla oficial por departamento** disponible en línea: 19 departamentos quedan
  `sin_dato`. Para Loreto solo hay un porcentaje (más del 25 % de su población damnificada), sin cifra.
  Otra compilación (SENAMHI 2022) da cifras de damnificados distintas para 2017, lo que confirma que
  estos conteos dependen del corte.
- **La tipología es por departamento entero**, que mezcla costa, sierra y selva, y depende del tipo de
  evento: en 2017 (Niño costero) Arequipa, Ayacucho y Huancavelica sufrieron huaicos aunque en un Niño
  del Pacífico central se espera déficit de lluvias. Por eso `impactos` lista ambos.
- **La exposición a quebradas es un aviso de corto plazo** (21-nov-2026) sobre 7 departamentos. No es
  daño ni pronóstico de daño, y `ccpp` = 0 no significa ausencia de riesgo. El 67 % de la población
  expuesta está en Cajamarca.
- Los porcentajes (`pct_*`) son cálculos propios sobre la población censada 2017.
