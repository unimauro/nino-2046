# Riesgo por distrito ante El Niño 2026-27

Script: `etl/riesgo_distritos.py`. Se ejecuta con `~/.venvs/nino-2046/bin/python -I etl/riesgo_distritos.py` (necesita shapely, openpyxl y pdfplumber).
Salidas: `site/data/distritos_geo.json` (1,33 MB) y `site/data/riesgo_distritos.json` (2,4 MB).
Descargas crudas: `data/raw/distritos/`. Fecha de descarga: 1 de diciembre de 2026.

## Fuentes usadas

| id | Qué es | Fecha | URL |
|---|---|---|---|
| `cenepred_fen_lluvias_2026` | CENEPRED: escenarios de riesgo por inundaciones y movimientos en masa ante lluvias intensas asociadas al FEN. Actualizado con el IT N° 69-2026/SENAMHI | 26-jun-2026 | https://sigrid.cenepred.gob.pe/sigridv3/documento/22169 (tablas: `storage/escenario_climatico_llu/13_excel.zip`, 27,7 MB, en .gitignore) |
| `cenepred_lluvias_efm2027` | CENEPRED: escenario de riesgo por lluvias para enero–marzo de 2027 (actualización de octubre) | oct-2026 | https://sigrid.cenepred.gob.pe/sigridv3/documento/23278 (`storage/escenario_trimestral/103_tabla.zip`) |
| `cenepred_deficit_hidrico_2026_27` | CENEPRED: escenario de riesgo por déficit hídrico para el periodo de lluvias 2026-27 (actualización de setiembre) | 25-set-2026 | https://sigrid.cenepred.gob.pe/sigridv3/documento/22787 (`storage/escenario_climatico_llu/16_excel.zip`) |
| `cenepred_sequias_fen_2026` | CENEPRED: sequías asociadas al FEN (IT N° 79-2026/SENAMHI) | 30-jul-2026 | https://sigrid.cenepred.gob.pe/sigridv3/documento/22312 (`storage/escenario_sequia/8_excel.zip`) |
| `cenepred_heladas_friaje_2024` | CENEPRED: heladas y friajes, Plan Multisectorial 2025-2027 (riesgo de la población, anexos 1 y 4) | 17-jun-2024 | https://sigrid.cenepred.gob.pe/sigridv3/documento/17665 (`storage/escenario_climatico_bt/15_excel.zip`) |
| `inei_mapa_pobreza_2018` | INEI: Mapa de pobreza monetaria provincial y distrital 2018, Anexo N° 1 (pp. 55-95). Trae el IC 95 % y la población proyectada a 2020 | feb-2020 | https://www.inei.gob.pe/media/MenuRecursivo/publicaciones_digitales/Est/Lib1718/Libro.pdf (43,7 MB, en .gitignore). Lo extraído queda en `inei_pobreza_2018_anexo1.json` |
| geometría | Límites distritales INEI 2025, capa `Distritos_INEI_2025_IDE_2024` (1 891 distritos) | 2025 | https://geosmarthosting.undp.org/arcgis/rest/services/Hosted/Distritos_INEI_2025_IDE_2024/FeatureServer/0 |
| geometría (respaldo) | juaneladio/peru-geojson, INEI 2016, licencia MPL-2.0 | 2016 | https://github.com/juaneladio/peru-geojson |

El catálogo de escenarios de SIGRID se consultó desde los endpoints JSON que usa la propia página (`/sigridv3/escenario-climatico-llu/data`, `/escenario-sequia/data`, `/escenario-climatico-bt/data` y `/escenario-trimestral/data-inundacion`). Ningún sitio devolvió 403 ni captcha.

## Reglas aplicadas

- **lluvias_fen.nivel**: es el mayor de los dos niveles del estudio FEN (inundación y movimientos en masa). Los dos valores van por separado en `detalle`, junto con los del escenario trimestral de enero–marzo de 2027, que es más reciente y no siempre coincide.
- **sequia.nivel**: viene del estudio de déficit hídrico 2026-27 (setiembre). El estudio de sequías asociadas al FEN usa otra metodología y va en `detalle`.
- **heladas_friaje.nivel**: es el mayor entre heladas y friaje. El estudio de heladas cubre 1 262 distritos de sierra y el de friaje, 305 de selva. Los distritos que no están en ninguno quedan como "sin dato" y su detalle dice "no evaluado". **No equivale a riesgo bajo.**
- Los niveles se copian tal como vienen en la fuente. Solo se normaliza la escritura (por ejemplo, "Alta" pasa a "alto"). No se imputa ningún valor.
- **Población**: se usa la proyección INEI a 2020 (estado `verificado`). En 29 distritos el PDF no se pudo leer o el distrito no está en la tabla; ahí se usa el Censo 2017 que trae la tabla de CENEPRED (`referencial`). El campo `poblacion_censo_2017` también es `referencial`.
- **Pobreza**: se toma el punto medio del IC 95 % y se guarda también el intervalo (`ic95`). 22 distritos quedan como `sin_dato`: fueron creados después de 2018 o el PDF no se pudo leer.

## Resultados (1 893 distritos en riesgo; 1 891 polígonos; 1 891 cruzan por ubigeo)

| Peligro | Muy alto | Alto | Medio | Bajo | Sin dato |
|---|---|---|---|---|---|
| Lluvias FEN | 388 | 804 | 622 | 77 | 2 |
| Sequía (déficit hídrico) | 397 | 666 | 521 | 309 | 0 |
| Heladas/friaje | 338 | 692 | 389 | 111 | 363 |

Hay 2 distritos con riesgo pero sin polígono: Sangani (120307) y Santa Rosa de Loreto (160405). Ninguno de los dos aparece en el estudio FEN de lluvias.

## Lo que falló o queda pendiente

- **Escenarios 2023-24 de SIGRID** (documentos 16419, 16533, 16534, 16598 y 17021, guardados como `sigrid_*.pdf`): el anexo distrital va como imagen o en archivos aparte, así que no se usaron. Los escenarios 2026 los reemplazan.
- **«Plan Multisectorial ante el FEN 2026»**: no encontré un plan publicado con una lista de distritos priorizados. Lo más cercano son las declaratorias de emergencia DS 097-2026-PCM (796 distritos, según la prensa) y DS 124-2026-PCM. Sus anexos están en El Peruano y no se procesaron. Pendiente: agregar la marca `en_emergencia`.
- **Censo 2017 directo del INEI**: no se descargó (REDATAM). El dato del Censo 2017 viene de la tabla de CENEPRED.
- **Licencia de la geometría 2025**: el servicio del PNUD no declara licencia. Si hace falta una licencia explícita, el script puede usar el respaldo MPL-2.0 (basta con borrar `undp_distritos_inei2025_*.geojson`). Ese respaldo tiene 1 826 polígonos de 2016 y le faltan, entre otros, Santa Anita y Veintiséis de Octubre.
- **Simplificación**: tolerancia de 0,004° (~440 m), solo anillos exteriores. Puede haber pequeños huecos o solapes entre distritos vecinos.

## Advertencias para el sitio

- Son **escenarios** de riesgo (peligro × vulnerabilidad), no pronósticos de daño.
- Que distritos de Lima Metropolitana salgan con riesgo "muy alto" de inundación es lo que dice la tabla de CENEPRED. Refleja población expuesta y vulnerabilidad, no necesariamente lluvia intensa.
- El estudio de heladas/friaje es de 2024 y no es específico de El Niño.
