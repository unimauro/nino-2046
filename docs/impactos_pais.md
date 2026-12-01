# Impactos de El Niño por país (costa pacífica de América)

Datos: `site/data/impactos_pais.json`. Revisión: 30-nov-2026.

## Para qué sirve

Es la entrada del escenario "un Niño fuerte cada 3-4 años". Para cada país da dos cosas:
cuánto costó cada Niño pasado y qué tan seguido un Niño muy fuerte tuvo impacto alto en ese país.

## Método

- Solo se ponen cifras leídas en una fuente, con su cuadro o página. Si la cifra salió de prensa, de un buscador o de un documento que cita a otro, el estado es `referencial`. Si no hay cifra, es `null` con estado `sin_dato`.
- No se redondea ni se convierte. Cada cifra en dólares indica de qué año son esos dólares (`anio_dolares`).
- Clasificación del impacto (`impacto`): **alto** = daños de ~2 % del PIB o más, o 100 muertos o más, o 500 mil afectados o más; **moderado** = impacto nacional documentado pero menor; **bajo** = impacto menor o año casi normal; **sin_dato** = no hay base para clasificar.
- Para calcular la probabilidad solo cuentan los Niños muy fuertes: 1982-83, 1997-98 y 2015-16.

## Resultado por país

| País | Costo de un Niño de impacto alto | Muy fuertes con impacto alto | Calidad |
|---|---|---|---|
| Perú | US$3.283 M (1982-83) y US$3.500 M (1997-98), los dos en US$ de 1998; entre ~4,5 % y ~7 % del PIB. 2017: US$3.124 M de 2017 (referencial; rango 3.000-9.000 M) | 2/3 (en 2015-16 el impacto fue bajo) | buena |
| Ecuador | US$1.051 M (1982-83, US$ de 1998) y US$2.882 M (1997-98, 14,58 % del PIB) | 2/3 (en 2015-16 el impacto fue bajo) | buena |
| Colombia | ningún Niño con impacto alto. 1997-98: US$564 M (<~1 % del PIB), por sequía andina y caribeña, no en la costa pacífica | 0/2 con dato | media |
| Chile | sin costo en US$. 1997: 87.000 damnificados | 0/3 | baja |
| Guatemala, El Salvador, Honduras, Nicaragua | 2015-16: pérdidas agrícolas de US$133 M (GTM) y US$28 M (SLV). En lo humanitario fue alto: 3,5 M de personas necesitaron asistencia | 0/2 en costo | baja |
| Panamá, Costa Rica, México | sin datos que se puedan usar | — | insuficiente |

**Países con datos suficientes para el escenario: solo Perú y Ecuador.** Colombia sirve como caso de impacto moderado por sequía, pero ese impacto no viene de la costa pacífica.

## Fuentes leídas (verificado)

1. CAF (2000). *Las lecciones de El Niño. Memorias del fenómeno El Niño 1997-1998. Perú*. Cuadro III.2.1-6, p. 54-55: total de 3.283 (1982-83) y 3.500 (1997-98) millones de US$ de 1998. En el texto: "más del 4,5% del PIB de 1997" para 1997-98 y "cerca del 7% del PIB" para 1982-83. https://scioteca.caf.com/bitstream/handle/123456789/676/
2. CAF (2000). *Las lecciones de El Niño. Ecuador*. Cap. III.2.1: US$2.882 M (846 M directos y 2.036 M indirectos). Cuadro II.2.2-1: 14,58 % del PIB. Cuadro III.2.1-4: 1.051 (1982-83) frente a 2.882 (1997-98), en millones de US$ de 1998. Copia en https://dipecholac.net/docs/files/995-publicacion-caf-ecuador-nino-97-98.pdf
3. Jovel, J. R. (CAF), "El impacto del fenómeno de El Niño de 1997-1998 en la Comunidad Andina", *EIRD Informa* n.º 1 (2001). Total andino de US$7.543 M: Perú 3.498, Ecuador 2.882, Colombia 564, Bolivia 527 y Venezuela 72. Ecuador 14,6 % del PIB, Bolivia 7 %, Perú 4,5 %. https://www.eird.org/esp/revista/No1_2001/pagina22.htm
4. OPS/OMS (2000). *Crónicas de desastres: Fenómeno El Niño 1997-1998*. Cap. 5, Cuadro 1: muertos de 1982-83 (Perú 380, Ecuador 220, Chile 2) y de 1997-98 al 30-abr-1998 (Perú 354, Ecuador 208, Colombia 3, Chile 2). Cap. 4, p. 28: 87.000 damnificados en Chile en may-jun 1997, según ONEMI. https://www.eird.org/estrategias/pdf/spa/doc12863/
5. CEPAL / Bitrán, D. (1998). *El fenómeno El Niño: su naturaleza y los riesgos asociados a su presencia recurrente*, LC/MEX/R.641. Cuadro: unos US$3.970 M de 1987 para Bolivia, Ecuador y Perú en 1982-83 (Perú 57 %, Bolivia 24 %, Ecuador 19 %), alrededor del 10 % del PIB de 1983. Sobre México dice que "no existe evidencia física" de que El Niño 1982-83 haya afectado sus cuencas.
6. UNGRD (2014). *Plan Nacional de Contingencia FEN 2014-2015*, cap. 2.1. Colombia 1997-98: US$563,5 M, "cerca del 1% del PIB nacional de 1998"; el 90 % fue indirecto. En la región Pacífica El Niño trae excedentes de lluvia.
7. SGR Ecuador (2024). SITREP de cierre de las lluvias con influencia ENOS, del 01-12-2023 al 08-05-2024: 15 fallecidos, 199.006 afectados y 3.786 damnificados.
8. ISET / Flood Resilience Alliance (2018). *Learning from El Niño Costero 2017*. Perú 2017: 162 muertos y más de 1,5 M de afectados. Tabla 1: pérdidas de "~3 to 9 billion (in 2017 USD)".

## Fuentes citadas, pero sin leer el original (referencial)

- Martínez, Hernández y Costa (2017). *Investigaciones Geográficas* 68: 65-78 (CIIFEN), sobre El Niño 2015-16. Este artículo sí se leyó, pero sus cifras vienen de terceros: APESEG (Perú, US$1.100 M), FAO, WFP, SGR y ONEMI.
- Macroconsult (2017), citado por El Comercio: Perú 2017, US$3.124 M (≈1,6 % del PBI).
- BCRP, Reporte de Inflación de setiembre 2025, Recuadro 2: el Niño costero 2023 restó ~1,1 puntos al PBI. El sitio bloqueó la descarga.
- DNP Colombia, citado por la prensa: 2015-16 costó ~COP 3,1 billones (≈0,6 % del PIB).
- SGR Ecuador (2023), Plan de acción: para 1997-98 da 244 muertos, 20.738 damnificados y "17 % del PIB". Ese porcentaje no coincide con el 14,58 % del cuadro de CAF.

## Vacíos y advertencias

- **El 2015-16 bajó la probabilidad.** Fue un Niño muy fuerte en el Pacífico central, pero en Perú y Ecuador el impacto fue bajo. Por eso la tasa de impacto alto es 2/3 y no 3/3.
- **Perú 2017 y 2023 fueron Niños costeros, no Niños globales muy fuertes.** El 2017 tuvo un costo comparable al de 1998, pero no entra en el cálculo de la probabilidad para Niños muy fuertes. Si el escenario incluye Niños costeros, hace falta una tasa aparte.
- **Los dólares no son homogéneos.** Antes de multiplicar hay que deflactar con el CPI-U de EE. UU.
- **Hay definiciones distintas de daño.** CAF y CEPAL suman daños directos e indirectos. Macroconsult e ISET usan otros métodos, así que esas cifras no son comparables una a una.
- **Muertos:** las cifras de OPS se cortan el 30-abr-1998. French y Mechler dan otras (Perú: 512 en 1982-83 y 366 en 1997-98). Están en `muertos_alternativo`.
- **Damnificados del Perú 1997-98 (531.104) y 2017 (285.453 / 1.454.051):** son datos que dio el equipo (INDECI). No se volvieron a verificar aquí.
- **Sin cifras utilizables:** Centroamérica 1982-83 y 1997-98 (existe un estudio de CEPAL de 1998 sobre Costa Rica que no se pudo ubicar), Panamá (las cifras del Canal en 2023-24 se contradicen), México (Pauline y los incendios de 1998 no tienen atribución cuantificada a El Niño) y Chile (no hay daños en US$).
- **Chile 2015 (31 muertos):** corresponde a los aluviones de Atacama de marzo de 2015. Atribuirlos a El Niño 2015-16 es discutible.

## Pendientes

1. Ubicar CEPAL (1984) E/CEPAL/G.1274, con las cifras originales de 1982-83 por país y su % del PIB.
2. Ubicar CAF (2000) vol. Colombia (scioteca handle 674); el sitio bloquea las descargas automáticas.
3. Conseguir el compendio de INDECI de 2017 y el recuadro del BCRP (RI set-2025) desde un navegador.
4. Buscar las evaluaciones de CEPAL México de 1998 sobre Centroamérica y Costa Rica.
