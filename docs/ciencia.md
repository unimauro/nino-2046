# Revisión científica: ¿qué dice la literatura sobre el futuro de El Niño?

Proyecto nino-2046 · revisión del 30-nov-2026 · alcance: escenarios futuros de `site/js/app.js` (objeto `ESC`), sección `#metodo` de `site/index.html`, `etl/calibrar.py`.

## 0. Veredicto en cinco líneas

1. **El "×2" no puede atribuirse a Cai et al. (2014) tal como está.** Ese trabajo duplica los Niños con *lluvia* extrema en el Pacífico oriental (Niño 3 > 5 mm/día), no los Niños con pico de *temperatura* ≥ 2.0 °C en Niño 3.4, que es lo que cuenta la página. Son métricas distintas y la de lluvia sube aunque la temperatura no cambie.
2. **El escenario "intermedio ×1.5" es, en realidad, el que mejor coincide con la literatura de emisiones altas medida en temperatura.** Cai et al. (2021): los Niños extremos del Pacífico oriental pasan de 5.6 a 8.9 por siglo (×1.6) en 23 modelos CMIP6 seleccionados, SSP5-8.5.
3. **El "×2" exige +17 % de variabilidad (desviación estándar), por encima del promedio de los modelos (+10 a 15 %).** Es una cota alta, no la proyección central.
4. **El IPCC AR6 no respalda ningún multiplicador de frecuencia por temperatura.** Dice que no hay consenso sobre la amplitud (confianza media) y que el aumento de la variabilidad de las *lluvias* es muy probable. Hay trabajos serios que proyectan *menos* variabilidad (Wengel 2021, Callahan 2021).
5. **Los nombres de escenario no deberían llevar "emisiones".** El modelo no tiene emisiones ni fechas: aplica el cambio completo desde 2027, cuando la literatura compara siglo XX contra siglo XXI. Para el horizonte 2046 el efecto está sobrestimado.

## 1. Qué hacen exactamente nuestros escenarios

Calculado con `etl/calibrar.py` y los parámetros de `site/data/modelo.json` (60 000 años simulados por escenario, semilla 5; es una corrida mía de comprobación, no la del sitio):

| Escenario | Escala de ruido `k` | Desv. estándar Niño 3.4 | Varianza | ≥ 1.5 °C: cada | ≥ 2.0 °C: cada | Factor ≥ 1.5 | Factor ≥ 2.0 |
|---|---|---|---|---|---|---|---|
| Clima histórico | 1.000 | 0.769 °C | ×1.00 | 10.1 años | 24.9 años | 1.00 | 1.00 |
| Intermedio | 1.131 | 0.838 °C (+9 %) | ×1.19 | 8.0 años | 16.6 años | 1.27 | 1.50 |
| Emisiones altas | 1.264 | 0.903 °C (+17 %) | ×1.38 | 6.7 años | 12.5 años | 1.50 | 1.99 |
| Prueba de estrés | 1.400 | 0.964 °C (+25 %) | ×1.57 | 5.9 años | 10.0 años | 1.71 | 2.49 |

Lectura: lo que la página llama "×1.5" y "×2" equivale a suponer que el Pacífico central es 9 % y 17 % más variable. Esa es la cifra comparable con la literatura, no el multiplicador.

## 2. Tabla de fuentes

Columna "Verificación": **P** = leído en la fuente primaria o en copia abierta del texto aceptado; **R** = resumen oficial (abstract vía Europe PMC / OpenAlex / Semantic Scholar); **S** = solo de segunda mano (otra publicación revisada por pares que lo cita, o resultado de búsqueda); **NV** = no verificado. nature.com y ipcc.ch (HTML) rechazaron la lectura automática; se usaron los PDF y repositorios abiertos cuando existían.

### 2.1 Cambio futuro de frecuencia e intensidad

| # | Cita | DOI / URL | Afirmación (escenario, métrica) | Confianza / consenso | Verif. |
|---|---|---|---|---|---|
| 1 | Cai, W. et al. (2014). Increasing frequency of extreme El Niño events due to greenhouse warming. *Nat. Clim. Change* 4, 111-116. | 10.1038/nclimate2100 | "a doubling in the occurrence of such extreme episodes". Cai et al. 2021 lo reformula: "a doubling in frequency of El Niño events with extreme rainfall impacts from about one event per 20 years in the century before 1990 to one event per 10 years in the century after". **Métrica: lluvia**; el IPCC la describe como "eastern equatorial Pacific rainfall exceeding the 5 mm day–1 rainfall threshold". | Estudio individual con modelos seleccionados. El IPCC lo recoge como "likely ... will increase in intensity" y advierte sesgo de modelos (Stevenson et al. 2021). | R + S. **NV en la fuente primaria**: escenario RCP8.5, periodos 1891-1990 / 1991-2090, promedio DJF en Niño 3 y número de modelos (los recuerdo así, pero no pude abrir el artículo). |
| 2 | Wang, G. et al. (2017). Continued increase of extreme El Niño frequency long after 1.5 °C warming stabilization. *Nat. Clim. Change* 7, 568-572. | 10.1038/nclimate3351 · copia: repository.library.noaa.gov/view/noaa/61711 | Misma métrica de lluvia. "from 4.5 events per 100 years (or one event per 22 years) in the preindustrial period to 10.4 events per 100 years ... at a 1.5 °C warming"; siglo XX: 6.3 por siglo; a 2 °C: "12.9 events per 100 years, or one event per 8 years". 13 modelos CMIP5, RCP2.6 y RCP4.5. | "none of the models producing a reduction" (13 modelos seleccionados). | P (manuscrito aceptado; el título del manuscrito difiere del publicado). |
| 3 | Cai, W. et al. (2018). Increased variability of eastern Pacific El Niño under greenhouse warming. *Nature* 564, 201-206. | 10.1038/s41586-018-0776-9 | "a robust increase in future EP-ENSO SST variability among CMIP5 climate models that simulate the two distinct ENSO regimes"; "implies an increase in the number of 'strong' EP-El Niño events". **Métrica: temperatura**, índice E en el centro de anomalía propio de cada modelo. Cai 2021 lo cuantifica: varianza EP "approximately 15%", "88% of models". | Robusto solo en el subconjunto de modelos que distinguen los dos regímenes. | R + P (vía Cai 2021). |
| 4 | Cai, W. et al. (2021). Changing El Niño–Southern Oscillation in a warming climate. *Nat. Rev. Earth Environ.* 2, 628-644. | 10.1038/s43017-021-00199-z · copia: archimer.ifremer.fr/doc/00718/83010/ | CMIP6, SSP5-8.5, 1900-1999 frente a 2000-2099: "all 23 models (100%)" aumentan la varianza EP; sin seleccionar modelos, "28 and 27 out of 34 models ... an increase of about 10-15%" en Niño 3 y Niño 4. Niños EP extremos (índice E > 1.5 d.e.): "from 5.6 ... events per century in the present-day to 8.9". | "stronger inter-model consensus in the latest generation of climate models", pero "time of emergence for ENSO SST variability is later than that for ENSO rainfall variability". | P (texto aceptado). No queda claro si el "10-15 %" es de desviación estándar o de varianza. |
| 5 | Cai, W. et al. (2022). Increased ENSO sea surface temperature variability under four IPCC emission scenarios. *Nat. Clim. Change* 12, 228-231. | 10.1038/s41558-022-01282-z | "a robust increase in century-long ENSO SST variability under four IPCC plausible emission scenarios" (siglo XX frente a XXI). Maher et al. 2023 lo cita así: "34 of 43 models show an increase in ENSO SST variability in SSP585 (27 of 39 in SSP126)". | Acuerdo entre modelos de 74-88 % según índice y escenario (dato de búsqueda). | R + S. **NV**: el % de aumento por escenario (una búsqueda devolvió "11.7 %" sin escenario). |
| 6 | IPCC (2021). AR6 WG1, cap. 4, Resumen ejecutivo y §4.5.3.2. | ipcc.ch/report/ar6/wg1/downloads/report/IPCC_AR6_WGI_Chapter04.pdf | "There is no model consensus for a systematic change in intensity of ENSO sea surface temperature variability over the 21st century in any of the SSP scenarios assessed (medium confidence). However, it is very likely that ENSO rainfall variability, used for defining extreme El Niños and La Niñas, will increase significantly, regardless of amplitude changes in ENSO SST variability, by the second half of the 21st century in scenarios SSP2-4.5, SSP3-7.0, and SSP5-8.5." También: "It is likely that extreme El Niño events, accompanied by the eastern equatorial Pacific rainfall exceeding the 5 mm day–1 rainfall threshold, will increase in intensity"; "no robust consensus on changes in ENSO diversity". | Confianza media (amplitud); muy probable (lluvia); probable (teleconexión del Pacífico Norte se desplaza al este). | P (PDF del capítulo). **NV**: Resumen Técnico, cap. 2 y cap. 3 (atribución del cambio observado). |
| 7 | IPCC (2021). AR6 WG1, Resumen para responsables de políticas, B.3.2. | ipcc.ch/report/ar6/wg1/downloads/report/IPCC_AR6_WGI_SPM.pdf | "It is very likely that rainfall variability related to the El Niño–Southern Oscillation is projected to be amplified by the second half of the 21st century in the SSP2-4.5, SSP3-7.0 and SSP5-8.5 scenarios." | Muy probable. | P (leído por el subagente de impactos). |
| 8 | Lopez, H. et al. (2022). *Nat. Commun.* 13, 1915. | 10.1038/s41467-022-29519-7 | "an increase of 17% in El Niño likelihood" (CMIP6) y 20 % (CESM-LENS); RCP8.5/SSP5-8.5, 1951-2000 frente a 2051-2100. Cuenta **todos** los Niños (> 0.5 °C), no los fuertes. | Multi-modelo. | P (PMC). |
| 9 | Geng, T. et al. (2022). *Nat. Commun.* 13, 6616. | 10.1038/s41467-022-33930-5 | "increased EP-ENSO SST variability emerging by around 2030 ± 6, more than a decade earlier than that of CP-ENSO". | Modelos seleccionados. | R. |
| 10 | Geng, T. et al. (2023). *Nature* 619, 774-781. | 10.1038/s41586-023-06236-9 | La Niña consecutiva aumenta "19 ± 11% in a low-emission scenario to 33 ± 13% in a high-emission scenario". Y reconoce: "there is no inter-model consensus on the amplitude change of strong El Niño". | 20 de 37 modelos CMIP6. | P (PMC). |
| 11 | Maher, N. et al. (2023). *Earth Syst. Dynam.* 14, 413-431. | 10.5194/esd-14-413-2023 | "Future changes in the El Niño–Southern Oscillation (ENSO) are uncertain". 14 grandes ensambles; la respuesta cambia en el tiempo y entre modelos. No cuenta eventos fuertes. | Matiza el consenso de Cai. | P. |
| 12 | Wengel, C. et al. (2021). Future high-resolution El Niño/Southern Oscillation dynamics. *Nat. Clim. Change* 11, 758-765. | 10.1038/s41558-021-01132-4 | "ENSO SST variability decreases substantially under strong (4 × CO2) forcing" (cita de Maher 2023). Modelo de alta resolución, mejor estado medio. | Un solo modelo; **contradice** el aumento. | S. Resumen no accesible. |
| 13 | Callahan, C. W. et al. (2021). Robust decrease in El Niño/Southern Oscillation amplitude under long-term warming. *Nat. Clim. Change* 11, 752-757. | 10.1038/s41558-021-01099-2 | "a consistent decrease in SST variability across models when the response has stabilized" (cita de Maher 2023). Simulaciones milenarias: el aumento sería transitorio. | Multi-modelo, equilibrio; **matiza**. | S. |
| 14 | Grothe, P. R. et al. (2020). *Geophys. Res. Lett.* 47, e2019GL083906. | 10.1029/2019GL083906 | Corales, 7 000 años: "ENSO variability over the last five decades is ~25% stronger than during the preindustrial". | Un compuesto de corales. | R. |
| 15 | Cobb, K. M. et al. (2013). *Science* 339, 67-70. | 10.1126/science.1228246 | "Twentieth-century ENSO variance is significantly higher than average fossil coral ENSO variance but is not unprecedented"; los cambios forzados "may be difficult to detect against a background of large internal variability". | Paleoclima; llamado a la cautela. | R. |
| 16 | Stuecker, M. F. et al. (2025). *Nat. Commun.* 16. | 10.1038/s41467-025-64619-0 | Paso a oscilaciones más regulares y fuertes en 30-40 años en un modelo de alta resolución. | Un modelo. | S (nota de prensa). No leído. |
| 17 | Cai et al. (2023) *Nat. Rev. Earth Environ.* 4, 407-418; Cai et al. (2015) *Nat. Clim. Change* 5, 132-137; Heede y Fedorov (2023) *Clim. Dyn.* | 10.1038/s43017-023-00427-8 · 10.1038/nclimate2492 · 10.1007/s00382-022-06475-x | — | — | **NV**. No se pudo leer ninguno; no citarlos en la página. |

### 2.2 Niño costero y Perú

| # | Cita | DOI / URL | Afirmación | Verif. |
|---|---|---|---|---|
| 18 | Peng, Q. et al. (2019). Coupled ocean-atmosphere dynamics of the 2017 extreme coastal El Niño. *Nat. Commun.* 10. | 10.1038/s41467-018-08258-8 | "In a warming climate, the frequency of extreme coastal El Niño increases in most CMIP5 models and the MME mean (Supplementary Figure 2a)". Evento = Niño 1+2 sobre el umbral convectivo con Niño 3.4 negativo. Sin cifra en el texto. Predecible con cerca de un mes. | P |
| 19 | Loyola, Martínez-Villalobos y Dewitte (2025), preprint en revisión. | 10.21203/rs.3.rs-7774655/v1 | CESM2, 100 miembros, SSP3-7.0: "warm coastal events are expected to become 40% less frequent but are associated with a precipitation increase of approximately 2 mm/day". | P (preprint, **sin revisión por pares**) |
| 20 | Kiefer, Karamperidou y DiNezio (2020), resumen EGU2020-6179. | meetingorganizer.copernicus.org/EGU2020/EGU2020-6179.html | CESM: el forzamiento por gases "leads to an increase in the frequency of coastal El Niño events". No se halló artículo. | P (resumen de congreso) |
| 21 | Peng, Q. et al. (2024). *Sci. Adv.* (evento 2023, ciclón Yaku). | 10.1126/sciadv.adk8646 | "the two most extreme coastal El Niño events since 1925 both occurred after 2017"; "rare but predictable at 1 month lead". | P |
| 22 | Takahashi y Martínez (2019). *Clim. Dyn.* | 10.1007/s00382-017-3702-1 | 1925 fue "the third strongest in the twentieth century according to its impacts in the far-eastern Pacific"; inicio por vientos del norte, no por ondas Kelvin. | R |
| 23 | Garreaud (2018). *Int. J. Climatol.* | 10.1002/joc.5426 | 2017 "was largely unpredicted, even a few weeks before its onset". | R |
| 24 | Echevin et al. (2018). *Front. Mar. Sci.* 5. | 10.3389/fmars.2018.00367 | "two extreme El Niños occurred off Peru in 1891 and 1925"; mecanismos "still not well known due to their scarcity". | P |
| 25 | Martínez-Villalobos et al. (2024). *npj Clim. Atmos. Sci.* | nature.com/articles/s41612-024-00675-5 | Eventos comparables "in 1891, 1925, and 2023"; ligados a los modos meridionales del Pacífico. | P |
| 26 | Takahashi (2022). *Boletín científico El Niño* (IGP) 9(7). | repositorio.igp.gob.pe | El Niño costero "se conoce relativamente poco"; los modelos "proyectan que la frecuencia de El Niño extremo y las lluvias asociadas aumentarán con el cambio climático (Cai et al., 2015, 2018)" (eventos globales, no costeros). | P |
| 27 | Reupo, Takahashi y Mosquera (2024), IGP: índice costero relativo. | repositorio.igp.gob.pe | "el calentamiento progresivo se podría interpretar erróneamente como un aumento en la frecuencia de El Niño". | P |
| 28 | ENFEN, Nota Técnica 01-2024 y Comunicado Oficial 01-2026. | senamhi.gob.pe/load/file/02204SENA-207.pdf | Categorías ICEN por percentiles 1950-2023 (P75, P90, P95, P99); cálida débil "mayor que +0.5 y menor o igual que +1.3". | P parcial. **NV**: cortes de moderada, fuerte y extraordinaria de 2024; tabla completa de 2012 (0.4 / 1.0 / 1.7 / 3.0). |
| 29 | NOAA NWS, Public Information Statement 26-05 (13-ene-2026). | weather.gov/media/notification/pdf_2026/pns26-05_Relative_ONI.pdf | "the shift to a Relative Oceanic Niño Index for the official monitoring and prediction of the El Niño-Southern Oscillation (ENSO) phenomenon, effective February 1, 2026". | P |
| 30 | IPCC AR6 WG1 cap. 3; Planton et al. (2021) *BAMS*; Tang et al. (2021). | 10.1175/BAMS-D-19-0337.1 | Sesgo de lengua fría: "In most models this region is too cold and extends too far westward". | P |

### 2.3 Impactos y teleconexiones

| # | Cita | DOI / URL | Afirmación | Verif. |
|---|---|---|---|---|
| 31 | Cai, W. et al. (2020). Climate impacts of the El Niño–Southern Oscillation on South America. *Nat. Rev. Earth Environ.* 1, 215-231. | 10.1038/s43017-020-0040-3 | "drought in the Amazon and north-eastern SA, but flooding in the tropical west coast and south-eastern SA"; lluvias en la costa de Ecuador y Perú "mainly in the rainy months of February, March and April"; "there is considerable uncertainty in the projected change in ENSO impact on SA". | P |
| 32 | Taschetto et al. (2020). ENSO atmospheric teleconnections. AGU Monograph, cap. 14. | 10.1002/9781119548164.ch14 | Seco en "the Maritime Continent, Australia, northern South America, southern Asia, and southern Africa"; húmedo en "southwestern North America, western Antarctica, and eastern Africa". | R |
| 33 | Sulca et al. (2018). *Int. J. Climatol.* 38, 420-435. | 10.1002/joc.5185 | E positivo: lluvias en la costa de Ecuador y norte del Perú y "dry conditions in Altiplano, Amazon basin, and northeastern Brazil". C positivo: seco en los Andes tropicales. | R |
| 34 | Sanabria et al. (2018). *Int. J. Climatol.* 38, 1737-1747. | 10.1002/joc.5292 | Los Niños fuertes de 1972-73 y 2015-16 proyectan "about ten times less" sobre el modo de lluvia del norte que 1982-83 y 1997-98. | R |
| 35 | Rau et al. (2017). *Int. J. Climatol.* 37, 143-158. | 10.1002/joc.4693 | Más lluvia en el norte bajo en Niños extremos; menos en las cabeceras del Pacífico en Niños del Pacífico central. | R |
| 36 | McGregor et al. (2022). *Geophys. Res. Lett.* 49, e2021GL097511. | 10.1029/2021GL097511 | CMIP6, SSP5-8.5, 2081-2100: cambios en cerca del 50 % de las regiones teleconectadas; 19 de 20 regiones de lluvia se amplifican, incluido el norte de Sudamérica. | P (manuscrito) |
| 37 | Perry et al. (2017). *Geophys. Res. Lett.* 44. | 10.1002/2017GL074509 | "a consistent strengthening is not found across the individual models". | R |
| 38 | Yun et al. (2021) *Commun. Earth Environ.* 2, 43; Hu et al. (2021) *Nat. Geosci.* 14, 377-382; Power et al. (2013) *Nature* 502, 541-545. | 10.1038/s43247-021-00108-8 · 10.1038/nature12580 | La lluvia asociada a ENSO se intensifica "even if the ENSO's sea surface temperature remains unchanged" (Hu). | R |
| 39 | Johnson et al. (2022). *Front. Clim.* 4, 941055. | 10.3389/fclim.2022.941055 | El cambio emerge antes de 2100 sobre todo en trópicos; "earliest expected emergence generally occurs over tropical South America and Southeast Asia". | P |
| 40 | CAF (2000). *Las lecciones de El Niño 1997-98: Perú*. | dipecholac.net/docs/files/996-publicacion-caf-peru-nino-97-98.pdf | 1997-98: "3.500 millones de dólares", "más del 4,5% del PIB de 1997". 1982-83: US$ 3 283 millones (dólares de 1998), "cerca del 7% del PIB". | P |
| 41 | Callahan y Mankin (2023). *Science* 380, 1064-1069. | 10.1126/science.adf2983 | "$4.1 trillion and $5.7 trillion in global income losses to the 1982-83 and 1997-98 El Niño events"; US$ 84 billones (10¹²) proyectados al siglo XXI, "shaped by stochastic variation in the sequence of El Niño and La Niña events". | R |
| 42 | Liu et al. (2023). *Nat. Commun.* 14, 5887. | 10.1038/s41467-023-41551-9 (NV el DOI; leído en pmc.ncbi.nlm.nih.gov/articles/PMC10514271) | 1997-98: US$ 2.1 billones (frente a 5.7 de Callahan y Mankin). | R |

## 3. Respuestas a las cinco preguntas

### 3.1 ¿Qué dice la literatura?

- **Lluvia extrema: aumenta.** Es el resultado más sólido (IPCC: muy probable). El "doble" de Cai 2014 y los "uno cada 8-10 años" de Wang 2017 pertenecen a esta métrica.
- **Temperatura en el Pacífico oriental (índice E): aumenta en los modelos que representan bien la no linealidad.** Varianza +15 %; eventos extremos ×1.6 con SSP5-8.5 (Cai 2018, 2021).
- **Temperatura en Niño 3.4 (lo que mide la página): mayoría de modelos al alza, sin consenso según el IPCC.** Del orden de +10 a 15 % entre siglos; 34 de 43 modelos con SSP5-8.5 y 27 de 39 con SSP1-2.6 (Cai 2022 vía Maher 2023). El aumento aparece también con emisiones bajas, así que no ordena bien los escenarios por emisiones.
- **Voces en contra:** menos variabilidad en un modelo de alta resolución (Wengel 2021) y en el equilibrio a largo plazo (Callahan 2021); "no inter-model consensus on the amplitude change of strong El Niño" (Geng 2023); grandes ensambles muestran respuestas que cambian de signo en el tiempo (Maher 2023).
- **Observado:** la variabilidad de las últimas cinco décadas es cerca de 25 % mayor que la preindustrial en corales (Grothe 2020), pero no sin precedentes (Cobb 2013).
- **No encontré** un trabajo que proyecte la frecuencia de eventos con pico ONI ≥ 1.5 o ≥ 2.0 °C. Nuestro multiplicador no tiene equivalente directo publicado.

### 3.2 ¿Están bien atribuidos ×1.5 y ×2?

No. Tres problemas, de mayor a menor:

1. **Métrica.** Cai 2014 = lluvia en Niño 3. Página = temperatura en Niño 3.4.
2. **Orden invertido.** El escenario que coincide con emisiones altas en temperatura es el ×1.5 (desv. estándar +9 %; eventos ×1.5 frente al ×1.6 de Cai 2021). El ×2 queda por encima del promedio de modelos.
3. **Línea de base y calendario.** La literatura compara 1900-1999 con 2000-2099. Nosotros calibramos con 1950-2025, que ya contiene parte del aumento, y aplicamos el cambio completo desde 2027. Para 2046 esto sobrestima; el IPCC no espera cambio robusto de amplitud en el corto plazo y la emergencia en el Pacífico oriental se estima hacia 2030 ± 6 (Geng 2022).

**Texto propuesto (frases cortas, listo para pegar).**

Nombres de escenario:

- `hist`: **Clima histórico** (sin cambio).
- `inter`: **Más variable (+9 %)**
- `altas`: **Mucho más variable (+17 %)**
- `estres`: **Prueba de estrés (+25 %)**

Notas (`ESC[...].nota`):

- `inter`: "Supuesto: el Pacífico se vuelve 9 % más variable. Es del orden de lo que promedian los modelos climáticos para este siglo. Con eso, los Niños muy fuertes salen 1.5 veces más frecuentes."
- `altas`: "Supuesto: la variabilidad sube 17 %, más que el promedio de los modelos. Los Niños muy fuertes se duplican. Es una cota alta, no la proyección central."
- `estres`: sin cambios.

Viñeta de `#metodo` (reemplaza la actual "Los escenarios futuros son supuestos"):

> **Los escenarios futuros son supuestos, no proyecciones.** Subimos la variabilidad del modelo 9 % y 17 %. La mayoría de modelos climáticos proyecta un Pacífico entre 10 y 15 % más variable este siglo (Cai et al. 2021, 2022), pero el IPCC (AR6) concluye que no hay consenso y algunos estudios proyectan menos variabilidad (Wengel et al. 2021; Callahan et al. 2021). Lo que el IPCC sí considera muy probable es que las lluvias asociadas a El Niño sean más variables.

Viñeta nueva:

> **El "doble de Niños extremos" de otros estudios mide otra cosa.** Cai et al. (2014) cuentan Niños con lluvias extremas en el Pacífico oriental. Esta página cuenta Niños por temperatura en el Pacífico central. No son comparables.

Viñeta nueva:

> **El cambio se aplica de golpe desde 2027.** En los modelos climáticos llega de a pocos a lo largo del siglo. Para 2046, los escenarios exageran; léalos como "qué pasaría si".

Línea de fuentes: quitar "Cai et al. (2014)" como sustento del ×2 (puede quedar como referencia de la viñeta nueva); añadir Cai et al. (2021) *Nat. Rev. Earth Environ.* 2, Cai et al. (2022) *Nat. Clim. Change* 12, Wengel et al. (2021) y Callahan et al. (2021) *Nat. Clim. Change* 11.

Opcional, y lo recomiendo: un quinto escenario **"Menos variable (−9 %)"** (`k` ≈ 0.88). Es la forma más honesta de mostrar que el signo no está resuelto.

### 3.3 Niño costero: ¿hay proyección de frecuencia?

Sí, pero débil y con signo en disputa.

- Única revisada por pares: Peng et al. (2019), aumento en la mayoría de 22 modelos CMIP5, en una figura suplementaria, sin cifra.
- Un resumen de congreso (CESM) coincide; un preprint de 2025 (CESM2, 100 miembros) dice lo contrario: 40 % menos eventos cálidos costeros, con más lluvia por evento.
- No hallé proyección multi-modelo CMIP6 ni nada calibrado con el ICEN.
- Los modelos representan mal esa región (lengua fría demasiado extensa).
- Eventos costeros extremos documentados: 1891, 1925, 2017, 2023. Cuatro en unos 135 años, dos desde 2017. Con cuatro casos no se puede estimar una tendencia.

Consecuencias para la página:

- La frase "el riesgo para Piura es algo mayor que el que aquí se cuenta" es defendible y no debe cuantificarse.
- Propuesta de añadido: "No existe una proyección confiable de cuántos Niños costeros habrá. Los pocos estudios se contradicen. Lo más firme es que, con un mar más cálido, cada evento trae más lluvia."
- `etl/observado.py` usa umbrales 0.4 / 1.0 / 1.7 / 3.0 para Niño 1+2 y los llama "tipo ICEN". El ENFEN cambió las categorías en 2024 (percentiles 1950-2023; débil desde +0.5). Hay que decir "umbrales del ICEN de 2012" o actualizarlos. No pude leer la tabla completa de ninguna de las dos notas técnicas.

### 3.4 ¿Dónde se concentran los impactos y se intensifican?

Mundo (El Niño):

- Más seco: Indonesia y el Continente Marítimo, Australia, sur de Asia, sur de África, norte de Sudamérica.
- Más húmedo: suroeste de Norteamérica, este de África, costa tropical occidental de Sudamérica, sudeste de Sudamérica.

Latinoamérica (Cai 2020):

- Inundaciones: costa de Ecuador y norte del Perú (febrero-abril), sudeste de Sudamérica.
- Sequía: Amazonía, nordeste de Brasil, norte del continente.

Perú:

- Depende del tipo de evento. Los Niños extremos del Pacífico oriental (1982-83, 1997-98) inundan el norte y secan el Altiplano; los del Pacífico central secan los Andes; 2015-16 fue muy fuerte en Niño 3.4 y casi normal en la costa.
- 1997-98: unos US$ 3 500 millones, 4.5-5 % del PBI. 1982-83: similar en dólares de 1998, cerca de 7 % del PBI (CAF 2000). Circulan cifras de 11.6 % y 6.2 % que no son de CAF.
- 2017: las cifras varían entre US$ 3 100 millones (daños, a marzo de 2017) y US$ 7 700 millones (reconstrucción). No encontré cifra de daños en dólares para 2023. No verificadas las del BCRP (sitio bloqueado).

¿Se intensifican con el calentamiento?

- Sí para la lluvia en el Pacífico ecuatorial, aunque la temperatura de El Niño no cambie (IPCC muy probable; Hu 2021; Yun 2021).
- En tierra: cerca de la mitad de las regiones cambia de forma significativa con emisiones altas, casi todas hacia más intensidad, incluido el norte de Sudamérica (McGregor 2022). Algunas se debilitan.
- Para Sudamérica en particular: "considerable uncertainty" (Cai 2020). El IPCC habla de "limited intermodel agreement".

Advertencia pública que sí se sostiene: "Aunque El Niño no se vuelva más frecuente, es muy probable que sus lluvias sean más extremas." Decir "los impactos en el Perú se intensificarán" sería exagerar.

### 3.5 Ángulos de paper

| # | Ángulo | Dónde | Qué falta para pasar revisión |
|---|---|---|---|
| 1 | **Tiempos de espera entre Niños fuertes**: distribución del intervalo y probabilidad de "golpe sobre golpe" dentro de un horizonte de reconstrucción de N años, con oscilador de recarga calibrado. Es el aporte más original. | *Natural Hazards and Earth System Sciences* (nota breve), *Climate Risk Management*, *Weather and Climate Extremes*; antes, preprint en EarthArXiv. | Incertidumbre de parámetros (bootstrap o ajuste bayesiano, no un solo óptimo de Nelder-Mead); validación fuera de muestra (calibrar 1950-1990, probar 1991-2025); comparar con un proceso de renovación y con un AR simple; repetir con ERSSTv5 y COBE; mostrar que el modelo reproduce la distribución de intervalos y no solo las tasas. |
| 2 | **Cuánta variabilidad extra implica cada multiplicador de eventos**: traducir los cambios de desviación estándar de CMIP6 a frecuencia de eventos ONI ≥ 1.5 y ≥ 2.0 con un emulador. Llena el vacío señalado en 3.1. | *Geophysical Research Letters*, *Environmental Research: Climate*, *Journal of Climate* (nota). | Usar salidas CMIP6 reales por modelo y SSP; cambio gradual, no escalón; índice relativo; separar cambio de ruido y cambio de realimentación; discutir la no linealidad (parámetro `b`). |
| 3 | **Sensibilidad del catálogo histórico a la definición de anomalía**: climatología móvil de 31 años frente a ONI y RONI (oficial desde febrero de 2026), y cómo cambia el recuento de eventos fuertes desde 1870. | *International Journal of Climatology*, *Climate Dynamics*; en el Perú, *Boletín científico El Niño* del IGP. | Tratar el borde final (los últimos 15 años usan ventana fija, lo que infla las anomalías recientes); incertidumbre de HadISST antes de 1950; comparar con Reupo et al. 2024. |
| 4 | **Riesgo compuesto para la reconstrucción en el norte peruano**: unir los tiempos de espera con el tiempo real de reconstrucción (2017 → 2023 → 2026) y la exposición por departamento. | *International Journal of Disaster Risk Reduction*, *Natural Hazards*; versión de política en una revista peruana o documento de trabajo. | Datos de exposición y de avance de obras; un modelo de daño, aunque simple; tratamiento del Niño costero, que el modelo no simula; coautoría con IGP o SENAMHI ayudaría. |
| 5 | **Nota técnica de datos y comunicación**: el sitio como herramienta abierta y reproducible. | *Journal of Open Source Software*, *Geoscience Communication*. | Pruebas automáticas, licencia, DOI en Zenodo, documentación del modelo; para la segunda, alguna evaluación con usuarios. |

Lo que un revisor objetará de entrada: (a) escalar solo el ruido es una de varias formas de aumentar la variabilidad y no la que proponen los mecanismos publicados (más estratificación, más acoplamiento); (b) un modelo de Niño 3.4 no habla de la costa; (c) 76 años contienen 3 o 4 eventos muy fuertes, así que la tasa base "uno cada 25 años" tiene un intervalo de confianza muy ancho que la página no muestra.

## 4. Otras observaciones sobre la página

- **"Sin calentamiento".** La climatología móvil de 31 años no equivale al índice relativo que usa la NOAA desde febrero de 2026. Conviene decirlo en una frase. En los últimos 15 años la ventana no está centrada, y eso sube las anomalías recientes (2015, 2023, 2026).
- **"Muy fuerte, como 2026".** El catálogo da 2.19 °C para 2026 con el evento en curso. A octubre de 2026 la NOAA hablaba de "strong-to-very strong". No hallé el boletín de noviembre ni un comunicado ENFEN posterior a agosto. Sugiero "en curso" junto a la categoría.
- **Callahan y Mankin (2023).** Si se usan sus cifras, aclarar que otro estudio da menos de la mitad para 1997-98 (Liu et al. 2023).
- **"Algo mayor" para Piura.** Correcto mantenerlo cualitativo.

## 5. Lo que no pude verificar

- Texto primario de Cai et al. 2014: escenario, periodos, región y número de modelos. Verificado solo el "doubling", la métrica de lluvia (vía IPCC) y "uno cada 20 a uno cada 10 años" (vía Cai 2021).
- Porcentajes por escenario de Cai et al. 2022.
- Resúmenes de Wengel 2021 y Callahan 2021 (solo citas en Maher 2023).
- Cai et al. 2023, Cai et al. 2015, Heede y Fedorov 2023, Stuecker et al. 2025, Hu et al. 2019: no leídos.
- IPCC AR6: Resumen Técnico y capítulos 2 y 3 sobre si el cambio observado desde 1950 excede la variabilidad natural.
- Cortes numéricos completos del ICEN (2012 y 2024).
- Cifras del BCRP (2017, 2023), mapas de impacto de NOAA/IRI, Davey et al. 2014, Lavado-Casimiro y Espinoza 2014.
- Si el "10-15 %" de Cai 2021 es desviación estándar o varianza. Si fuera varianza, el promedio de modelos sería +5 a 7 % de desviación estándar y nuestro escenario de +9 % ya estaría algo por encima del centro.
