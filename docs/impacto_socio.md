# Impacto socioeconómico de El Niño en el Perú

Datos: `site/data/impacto_socio.json` (generado el 30-11-2026). Cubre cuatro dimensiones: productivo, educación, empleo e ingreso.

## Estados de cada cifra

- **verificado**: la cifra se leyó en la fuente primaria citada (PDF o API oficial).
- **referencial**: la cifra se vio citada por un tercero o en un resumen. La fuente primaria no se pudo leer; por ejemplo, el BCRP bloquea la descarga automática de sus PDF.
- **sin_dato**: no se encontró la cifra en una fuente primaria. El valor queda en `null`.

No se redondeó ninguna cifra. Hay un solo cálculo propio (PBI 1998 frente al contrafactual de CAF) y está marcado como tal.

## Fuentes primarias leídas

| Fuente | Qué aporta |
|---|---|
| CAF (2000), *El Fenómeno El Niño 1997-1998: Memoria, retos y soluciones*, Vol. V Perú | Daños de 1997-98 y comparación con 1982-83, desembarques, escuelas, hectáreas y contrafactual del PBI |
| BCRP, API de series estadísticas (PM04860AA, PM04863AA, PM04865AA, PM04968AA, PM04971AA, PM04976AA, PM04979AA, PM04980AA, PM05007AA, PM05008AA, PM05016AA, PM05040AA, PM05100AA) | PBI, PBI per cápita y PBI sectorial 1981-2024; cultivos y anchoveta desde 2015 |
| INEI, Informe Técnico Producción Nacional, diciembre 2023 | PBI 2023, pesca, agro, mango, arroz y plátano |
| INEI, Evolución de la pobreza monetaria 2007-2017 | Pobreza 2017 por región natural |
| INEI, nota de prensa del 9-may-2024 | Pobreza 2023 |
| Plan Integral de Reconstrucción con Cambios (versión 18-08-2017) | 1,444 locales escolares dañados, inversión |
| Venkateswaran et al. (2023), PLOS ONE | Cifra de 3,703 colegios (cita a INDECI) |
| Cashin, Mohaddes y Raissi (2015), IMF WP/15/89 | Respuesta del PBI peruano a un choque de El Niño |
| Liu et al. (2023), Nat. Commun. 14:5887 | Pérdidas globales no lineales |
| Nota de prensa de Dartmouth sobre Callahan y Mankin (2023) | Persistencia del efecto; Perú más de 10 % por debajo en 2003 |

## Hallazgos por dimensión

### Productivo
- **Pesca**: es el canal más claro en los Niños oceánicos. La anchoveta desembarcada bajó de 1,720 a 118 mil TMB (1982 a 1983) y de 5,923 a 1,205 mil TMB (1997 a 1998). En 2023 la extracción de anchoveta cayó 50.98 % y el PBI pesquero 19.75 % (INEI). El PBI pesca cayó 29.73 % en 1983 y 9.39 % en 1998 (serie BCRP).
- **El Niño costero 2017 fue distinto**: la pesca creció 4.67 % y el agro nacional 2.95 %. El daño se concentró en lluvias e infraestructura del norte. El limón cayó 37.94 % y, según PLOS ONE, el PBI agropecuario de Piura cayó 20.2 %.
- **Daños totales**: 1982-83 sumó US$3,283 millones (dólares de 1998), "cerca del 7%" del PBI. 1997-98 sumó US$3,500 millones, "más del 4,5%" del PBI de 1997. Los dos montos son similares, aunque la composición cambió: menos daño agropecuario y más daño en educación, vivienda y transporte.
- **Vacío**: no se encontró en fuente primaria la cifra de hectáreas perdidas en 2017 (MIDAGRI).

### Educación
- **1997-98**: 2,873 centros escolares resultaron dañados, con daños por US$228 millones. Se levantaron 3,136 aulas provisionales en 1,312 centros para 200,475 alumnos.
- **2017, cifra verificada**: 1,444 locales escolares con daño moderado o grave en 13 regiones; 687 tienen daño grave-severo. Fuente: PIRCC con datos de MINEDU al 09/08/2017.
- **2017, cifra referencial**: 3,703 colegios dañados, de los cuales 141 colapsaron y 315 quedaron inhabitables. Viene de PLOS ONE 2023, que cita a INDECI. El compendio de INDECI no se pudo descargar. **No hay que confundir las dos cifras**: 3,703 cuenta todo daño; 1,444 cuenta solo los locales que necesitan reconstrucción o rehabilitación.
- **Albergues**: CAF documenta que usar las escuelas como albergue retrasa el inicio de clases.

### Empleo
- No hay cifras oficiales de empleos perdidos por El Niño. Este es el principal vacío de información.
- **1998**: CAF señala que el desempleo abierto "habría sido similar al de 1997", con una "leve caída del salario real".
- **2017**: El Comercio, con datos del MTPE, reporta caída del empleo formal en Piura, Sullana y Paita. La fuente no aísla el efecto de El Niño.

### PBI, ingreso y pobreza
- **1983**: el PBI cayó 10.41 % y el PBI per cápita 12.52 %, en coincidencia con la crisis de la deuda.
- **1998**: el PBI cayó 0.39 % en la serie BCRP. El contrafactual de CAF implica un PBI 2.83 % menor que sin El Niño (cálculo propio sobre el Cuadro III.2.2-2).
- **2017**: el PBI creció 2.52 % (4.0 % en 2016). La estimación de 1.2 pp menos de crecimiento es del MEF, según la prensa. El -1.5 pp que suele citarse sería la cifra combinada con la paralización de obras; por eso queda como referencial.
- **2023**: el BCRP estima que El Niño costero restó 1.1 pp al crecimiento. La cifra es referencial porque el PDF del BCRP está bloqueado para lectura automática.
- **Pobreza 2017**: 21.7 % (+1.0 pp); en la costa, +1.6 pp. **Pobreza 2023**: 29.0 % (+1.5 pp). En ninguno de los dos casos el INEI atribuye el aumento a El Niño.
- **Persistencia**: Callahan y Mankin (2023) estiman que en 2003 el PBI del Perú seguía más de 10 % por debajo del escenario sin el Niño 1997-98. La cifra es referencial: viene de la nota de prensa. Liu et al. (2023) hallan pérdidas globales que crecen durante 3 años y aumentan de forma no lineal con la intensidad, pero no dan cifras para el Perú.

## Elasticidades: qué es defendible

1. **No existe una elasticidad publicada del PBI peruano por °C de anomalía.** Cashin et al. (2015) estiman -0.33 % del PBI a los 4 trimestres, pero el resultado no es significativo: la ganancia agrícola compensa la pérdida pesquera. No sirve para proyectar.
2. **Para proyectar por escenario, lo defendible son rangos por análogo histórico**:
   - **Niño costero moderado o fuerte** (2017, 2023): alrededor de -1 pp de crecimiento en el año (1.1 a 1.2 pp, referencial). Daño concentrado en el norte.
   - **Niño extraordinario** (1982-83, 1997-98): daño de 4.5 a 7 % del PBI (CAF, verificado). Contrafactual de 1998: -2.8 % del PBI (verificado, cálculo propio).
   - **Cola larga**: más de 10 % del PBI acumulado varios años después (Callahan y Mankin; referencial, modelo global).
3. La relación con la intensidad **no es lineal**. 1997-98 fue más intenso que 1982-83 y causó daños similares en dólares, pero un menor % del PBI (CAF lo atribuye a la prevención y a la ausencia de sequía en el sur). Además, 2015-16 fue fuerte en el Pacífico central y casi no afectó la economía peruana. Lo que importa es la lluvia en la costa norte (Niño 1+2), no solo el índice ONI.

## Pendientes

- Leer los PDF del BCRP (RI set-2025 Recuadro 2, RI dic-2023 Recuadro 3, Memoria 2017) en un navegador para pasar las cifras de 1.1 pp y de 10 pp de pobreza a verificado.
- Leer el compendio de INDECI 2017 para verificar 3,703.
- Leer el texto completo de Callahan y Mankin (Science) para obtener el coeficiente por desviación estándar.
- MIDAGRI: hectáreas perdidas en 2017 y 2023.
