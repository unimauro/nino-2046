# ¿Quedarse y proteger, o reubicar?

Análisis costo-beneficio simple para la pregunta: si los Niños fuertes se vuelven más frecuentes, ¿conviene quedarse (y proteger o reconstruir) o mudar a la gente de las zonas expuestas? Datos en `site/data/costo_beneficio.json`; cálculo en `etl/costo_beneficio.py`. Corte: 1-dic-2026.

Estados: **verificado** = leído en la fuente original · **referencial** = prensa, nota oficial o división propia de cifras publicadas · **supuesto propio** = valor elegido aquí, con rango · **sin_dato** = no se encontró.

## Respuesta corta

- **Reubicar casi nunca sale más barato que proteger.** En los cuatro casos con cifras (Lima no tiene VP), con la frecuencia de hoy (un Niño fuerte cada 9,6 años) y con la del escenario «Si no se hace nada» (cada 5,9 años), mudar a una familia cuesta de 2,5 a 11 veces más que proteger (valores centrales).
- **Reubicar solo gana en zonas «no mitigables»**: casas en el cauce mismo de una quebrada, donde la obra protege poco y cuesta mucho por casa. Ahí reubicar conviene si llega un Niño fuerte **cada 3,8 años o menos**, o si cada Niño causa más de **S/ 68 000 de daño por hogar** con la frecuencia de «Si no se hace nada» (S/ 109 000 con la frecuencia de hoy).
- **Lo que sí cambia con la frecuencia es proteger.** En quebradas y en el Bajo Piura, proteger no se paga sola con un Niño fuerte cada 9,6 años (beneficio/costo ≈ 0,75), pero sí con uno cada 5,9 años (≈ 1,2). En el caso central, proteger conviene si los Niños fuertes llegan cada 7 años o menos.
- **Las grandes obras urbanas (drenaje de Piura: S/ 7700 M) no se pagan solo con el daño a las casas y a lo público** (beneficio/costo de 0,27 a 0,43). Para justificarse hay que sumar lo que este modelo deja fuera: vidas, comercio y empleo parados, y Niños que llegan antes de terminar la reconstrucción. O bajar el costo por hogar.
- **En Puno y en Lima, reubicar no es una opción real.** En Puno, el 83 % de la población vive en distritos con riesgo muy alto de heladas: no hay a dónde mudarse dentro de la región, y dejar tierra y ganado es perder casi todo el sustento. En Lima el problema es el agua: asegurarla cuesta de S/ 1300 a S/ 4700 por persona; mudar a una persona, más de S/ 20 000 solo en vivienda.
- **Los números dicen que reubicar puede tener sentido en pocos sitios. Los casos peruanos dicen por qué fallan**: «Una Sola Fuerza» (Piura) se construyó en zona baja, lejos de las chacras, y se abandonó; las familias del Bajo Piura se quedaron en los albergues; en Mirave muchas volvieron al pueblo dañado (ver `docs/migracion.md`). Reubicar solo funciona si antes hay suelo seguro, empleo cerca y servicios, y si se impide volver a ocupar lo que se deja.

## Cómo se calcula

Por **hogar expuesto**, en soles, a **30 años**.

- Daño esperado del año = frecuencia de Niños fuertes × daño por evento.
- **Tasa social de descuento del MEF**: 8 % para los años 1 a 20 y 5,5 % para los años 21 a 30 (Anexo 11 de la Directiva 001-2019-EF/63.01; la tasa de 8 % viene de Seminario, 2017). `verificado` — [PDF del MEF](https://www.mef.gob.pe/contenidos/inv_publica/anexos/anexo11_directiva001_2019EF6301.pdf). Con esas tasas, S/ 1 al año durante 30 años vale hoy S/ 11,4.
- Tres opciones:
  - **a) Quedarse sin hacer nada**: pagar el daño de cada Niño.
  - **b) Quedarse y proteger**: pagar la obra al inicio + mantenimiento anual; hasta que la obra esté lista se paga el daño entero; después, solo la parte que la obra no evita.
  - **c) Reubicar planificado**: pagar casa, suelo seguro y servicios al inicio + la pérdida de ingreso de la familia por unos años; hasta mudarse se paga el daño entero; después queda un daño «residual» (familias que vuelven o sitio nuevo mal elegido).
- **Frecuencias**: un Niño fuerte cada **9,6 años** (1950-2025; IC 95 % de 5 a 22 años) y cada **5,9 años** en el escenario «Si no se hace nada» (400 futuros del simulador del sitio; la FAQ dice 5,5 a 6,5). Es un `supuesto propio` del modelo del sitio. Ojo: el índice es el del Pacífico central, y el Niño costero de 2017 golpeó al Perú sin ser «fuerte» en ese índice. Aun así, los Niños que hicieron daño grande en el Perú (1983, 1998, 2017, 2023) salen más o menos cada 10 años: la cifra histórica cuadra.
- Cada número tiene un valor **bajo, central y alto**. Se hacen tres corridas (todo bajo, todo central, todo alto). Los rangos de la tabla son el mínimo y el máximo de esas corridas.
- **Umbral**: la frecuencia, o el daño por evento, a partir de la cual reubicar sale más barato que la mejor de las otras dos opciones.

## Tabla resumen (VP a 30 años, soles por hogar; valor central y rango)

| Caso | Frecuencia | Daño por evento (central) | a) Nada | b) Proteger | c) Reubicar | Más barato (central) |
|---|---|---|---|---|---|---|
| 1. Quebradas activas y cauces | cada 9,6 años | 28 600 | 34 100 (12 200-94 600) | 40 200 (17 200-118 000) | 105 500 (62 100-226 200) | Nada |
| | cada 5,9 años | 28 600 | 55 400 (19 800-154 000) | 49 900 (21 100-149 800) | 111 600 (63 100-262 400) | **Proteger** |
| 1b. Quebrada «no mitigable» | cada 9,6 años | 44 600 | 53 100 (27 700-118 300) | 118 600 (69 500-233 200) | 110 900 (64 100-240 600) | Nada |
| | cada 5,9 años | 44 600 | 86 400 (45 100-192 400) | 146 800 (85 200-295 300) | 120 300 (66 300-285 800) | Nada (reubicar, si cada ≤ 3,8 años) |
| 2. Bajo Piura y Catacaos | cada 9,6 años | 21 500 | 25 600 (9 400-82 700) | 30 400 (10 400-81 200) | 119 500 (69 500-264 300) | Nada |
| | cada 5,9 años | 21 500 | 41 700 (15 200-134 600) | 37 900 (13 100-111 900) | 126 200 (70 600-300 700) | **Proteger** |
| 3. Ciudades grandes (Piura, Trujillo, Chiclayo) | cada 9,6 años | 14 100 | 16 800 (6 700-45 300) | 39 300 (12 100-87 200) | 109 100 (64 500-229 900) | Nada |
| | cada 5,9 años | 14 100 | 27 300 (11 000-73 600) | 44 700 (14 200-104 000) | 115 300 (65 900-254 700) | Nada |
| 4. Altoandino (Puno: sequía) | cada 9,6 años | 4 000 | 4 800 (2 200-11 900) | 13 300 (5 200-28 500) | 150 000 (83 000-282 400) | Nada |
| | cada 5,9 años | 4 000 | 7 800 (3 500-19 400) | 14 900 (6 100-31 500) | 150 700 (83 100-285 000) | Nada |
| 5. Lima y el agua | — | sin_dato | — | — | — | Asegurar agua (ver abajo) |

**Cuidado con leer «Nada» como «no hacer nada».** «Nada» significa que el Estado y las familias pagan cada Niño: reconstruir, alquilar, perder cosechas. Y deja fuera las **vidas** (2017: 162 muertos), que este modelo no valoriza. Contarlas inclina la balanza hacia proteger y, en las zonas no mitigables, hacia reubicar.

### Umbrales

| Caso | Proteger conviene si un Niño fuerte llega cada… | Reubicar conviene si llega cada… | …o si el daño por evento y hogar supera (frecuencia 9,6 / 5,9 años) | Beneficio/costo de proteger (9,6 / 5,9 años) |
|---|---|---|---|---|
| 1. Quebradas | ≤ 7,2 años (rango 5,3-6,3 en bajo/alto) | nunca en rango plausible | S/ 294 000 / 191 000 | 0,75 / 1,22 |
| 1b. No mitigable | casi nunca (≤ 1,1 años) | **≤ 3,8 años** (2,6-3,8) | **S/ 109 000 / 68 000** (bajo: 57 000 / 35 500) | 0,11 / 0,18 |
| 2. Bajo Piura | ≤ 7,1 años (7,9-10,1) | nunca en rango plausible | S/ 618 000 / 455 000 | 0,74 / 1,21 |
| 3. Ciudades | ≤ 2,6 años (3,7-2,9) | nunca | no se alcanza | 0,27 / 0,43 |
| 4. Altoandino | ≤ 2 años | nunca | S/ 368 000 / 226 000 | 0,20 / 0,33 |

«Nunca en rango plausible» = aun con un Niño fuerte cada año, proteger sigue costando menos que reubicar. El escenario «catastrófico» del sitio (Niño fuerte cada 3,8 años) cae justo en el umbral de las zonas no mitigables.

**Control con la literatura.** Los estudios internacionales dan ≈ 4 a 6 de beneficio por cada 1 invertido en prevención ([NIBS 2019](https://nibs.org/projects/natural-hazard-mitigation-saves-2019-report), `verificado`; [Banco Mundial, Lifelines 2019](https://www.worldbank.org/en/news/press-release/2019/06/19/42-trillion-can-be-saved-by-investing-in-more-resilient-infrastructure-new-world-bank-report-finds): ≈ 4 a 1 con cambio climático y ≈ 2 a 1 sin él, `referencial`). Aquí salen de 0,2 a 1,2 porque: (1) solo se cuenta el daño a la casa y a lo público, no vidas, empleo ni empresas; (2) la tasa del MEF (8 %) castiga mucho lo que se evita a futuro; (3) se supone que las obras tardan de 4 a 6 años en estar listas, como las de 2017. O sea, el modelo es **conservador con la prevención**. Si incluso así proteger se paga con la frecuencia de «Si no se hace nada», el mensaje es firme.

## Los cinco casos

### 1. Quebradas activas y cauces (Chosica, Carapongo, Huachipa; El Porvenir, La Esperanza y Alto Trujillo; quebradas de Piura y Lambayeque)

- Distritos de ejemplo: 1,52 M de habitantes (INEI 2020, desde `riesgo_distritos.json`); riesgo por lluvias «alto» en todos. **Cuántos viven en el cauce mismo: sin dato.**
- Daño por evento (central S/ 28 600): 25 % de probabilidad de perder la casa y 50 % de que se dañe (supuesto; el promedio nacional de 2017 fue 5,7 % y 31 %), casa S/ 40 000, enseres S/ 10 000, alquiler S/ 12 000 (bono de S/ 500 × 24 meses) y daño público S/ 9100.
- Proteger: S/ 20 000 por hogar (S/ 150 M para 10 quebradas de Chosica repartidos entre 750 casas por quebrada, supuesto); evita el 70 % del daño; lista al año 4.
- Reubicar: S/ 80 000 por hogar + 20 % del ingreso perdido durante 4 años; mudanza al año 3; queda 15 % del daño (familias que vuelven).
- **Lectura**: con más Niños, conviene proteger (diques, descolmatación, muros), no reubicar a todos. Reubicar solo a quienes viven en el cauce mismo (caso 1b).

### 1b. Quebrada «no mitigable»

- Mismo caso con casas en el cauce: 50 % de probabilidad de perderlo todo, una obra cara por casa (S/ 60 000) que evita solo el 20 % del daño.
- **Aquí reubicar le gana a proteger siempre, y le gana a no hacer nada si los Niños fuertes llegan cada 3,8 años o menos, o si cada Niño destruye más de S/ 68 000 por hogar** (con la frecuencia de «Si no se hace nada»).
- Es lo que prevé la Ley 29869: reasentar solo zonas de muy alto riesgo **no mitigable**. **No hay un conteo público de esas viviendas** (`sin_dato`, ver `docs/migracion.md`).

### 2. Bajo Piura y Catacaos (río Piura)

- Diez distritos, 231 000 habitantes; casi todos con riesgo por lluvias «muy alto» y pobreza de 21 % a 41 %.
- Lo que pasó: en Catacaos se rehicieron 1737 casas **en el mismo lote** (siguen expuestas); «Una Sola Fuerza» costó S/ 16,1 M para 259 familias (≈ S/ 62 200 cada una), se construyó en zona baja, se inundó en 2023 y se abandonó.
- Reubicar sale unas 3 a 4 veces más caro que proteger, sobre todo por la pérdida de ingreso: el sitio nuevo queda lejos de la chacra (supuesto: 30 % del ingreso durante 5 años).
- **Lectura**: con la frecuencia de «Si no se hace nada», terminar las defensas del río Piura es la opción más barata (beneficio/costo ≈ 1,2). Lo caro es la demora: la solución integral sigue en estudios desde 2018.

### 3. Ciudades costeras grandes (Piura, Trujillo, Chiclayo)

- Ocho distritos, 1,52 M de habitantes. Reubicar ciudades enteras no es viable: tomaría décadas y no cuenta hospitales, universidades ni empleo.
- Costo de proteger por hogar: de S/ 7900 (Trujillo: más de S/ 1300 M en las quebradas San Idelfonso y San Carlos + S/ 270 M de drenaje, para 800 000 habitantes) a S/ 45 000 (drenaje de Piura: S/ 7700 M para 682 839 habitantes, sin contar el río).
- **Lectura**: el drenaje de Piura, al precio de hoy, no se paga solo con el daño a las casas y a lo público. Hay que sumar lo que se pierde cuando la ciudad se para, bajar el costo por hogar o hacerlo por etapas (primero las cuencas ciegas que más se inundan).

### 4. Comunidades altoandinas (Puno)

- 110 distritos, 1,23 M de habitantes; 96 distritos (1,02 M de personas) con riesgo muy alto de heladas y 100 (854 000) con riesgo muy alto de sequía.
- El daño de un año seco ligado a El Niño se mide en cosecha y ganado (supuesto: 2 meses de ingreso, S/ 4000 por hogar). **Pérdida oficial por familia: sin dato.**
- Proteger en sitio: cosecha de agua, cobertizos y forraje (supuesto S/ 8000; costo unitario oficial: sin dato). Las viviendas térmicas (Mi Abrigo ≈ S/ 14 600; Wasiymi ≈ S/ 53 000) se justifican por las heladas de **todos los años**, no solo por El Niño; este modelo no las cuenta.
- **Lectura**: reubicar no reduce el peligro (toda la región está expuesta) y destruye el sustento. Lo que toca es proteger en sitio y asegurar (Seguro Agrícola Catastrófico).

### 5. Lima y el agua

Sin VP: el daño por año Niño del estrés hídrico **no tiene cifra publicada**. Ninguna fuente seria proyecta abandonar Lima (ver `docs/migracion.md`, sección 7).

| Opción | Costo | Fuente | Estado |
|---|---|---|---|
| Agua al 100 % al 2040 | ≈ S/ 4700 por persona (S/ 51 222 M / ≈ 11 M) | [Gestión, 14-ago-2023](https://gestion.pe/economia/sedapal-gobiernos-previos-prometieron-100-de-cobertura-pero-eso-es-imposible-noticia/) | referencial |
| Desaladora Lima Norte | ≈ S/ 1350 por persona (US$ 204,77 M / 570 000) | [Andina, 25-ago-2025](https://andina.pe/agencia/noticia-lima-norte-tendra-primera-planta-convierte-agua-del-mar-potable-1042275.aspx) | referencial |
| Obras de Cabecera, fase 1 | US$ 779,5 M (≈ S/ 2900 M) | [Gestión, 30-ago-2026](https://gestion.pe/economia/megaproyecto-para-traer-mas-agua-para-lima-recien-se-adjudicaria-en-el-verano-2027-sus-fases-y-presupuesto-noticia/) | referencial |
| Reubicar (solo vivienda y suelo) | ≈ S/ 20 000 por persona | supuesto central de este análisis | supuesto propio |

**Lectura**: en Lima el riesgo es la demora de las obras (Obras de Cabecera se diseñó hace 25 años y aún no se adjudica), no la falta de un lugar adonde ir.

## Supuestos principales

| Supuesto | Bajo / central / alto | Por qué |
|---|---|---|
| Horizonte | 30 años | Pedido del análisis |
| Tasa de descuento | 8 % (años 1-20), 5,5 % (21-30) | MEF, `verificado` |
| Personas por hogar | 4 | Supuesto; el caso de Bogotá usa 4 |
| Ingreso mensual del hogar expuesto | S/ 1816 / 2000 / 2500 | Entre la línea de pobreza de un hogar de 4 y la mitad del promedio nacional (INEI vía prensa, `referencial`) |
| Probabilidad de perder la casa en un Niño fuerte | 10-25-50 % (quebradas); 5-15-35 % (Bajo Piura); 1-3-6 % (ciudades) | Supuesto; promedio nacional 2017 = 5,7 % (63 802 / 1 114 862) |
| Daño público por hogar y evento | S/ 4500 / 9100 / 23 000 | División propia: daño 2017 (Macroconsult) o PIRCC entre las viviendas en riesgo de CENEPRED |
| Costo de reubicar por hogar | S/ 56 700 / 80 000 / 120 000 | Bogotá US$ 15 121 × 3,75 (`verificado`, sin ajustar inflación); Una Sola Fuerza S/ 62 200 sin suelo seguro ni servicios completos |
| Pérdida de ingreso tras mudarse | 10-20-35 % durante 2-4-6 años (Bajo Piura: 20-30-50 % durante 3-5-8; Puno: 30-50-70 % durante 5-8-12) | Supuesto; los casos peruanos fallaron por distancia a la chacra y al empleo |
| Eficacia de la protección | 50-70-85 % (quebradas); 60-75-90 % (río y ciudades); 30-50-70 % (Puno) | Supuesto; ANIN admite que San Idelfonso mitiga solo en parte |
| Años hasta que la obra protege | 1-4-8 (quebradas); 2-5-10 (río Piura); 3-6-10 (ciudades) | Supuesto; atrasos de la reconstrucción de 2017 |
| Daño residual tras reubicar | 5-15-40 % (quebradas); 10-25-50 % (Bajo Piura) | Supuesto; Mirave (retorno) y Una Sola Fuerza (sitio inundable) |
| Tipo de cambio | S/ 3,75 por US$ | Supuesto |

## Cifras con fuente

| Cifra | Valor | Fuente | Estado |
|---|---|---|---|
| Tasa social de descuento | 8 % (años 1-20); 5,5 % (21-49) | [MEF, Anexo 11](https://www.mef.gob.pe/contenidos/inv_publica/anexos/anexo11_directiva001_2019EF6301.pdf) | verificado |
| Viviendas destruidas o inhabitables / afectadas, 2017 | 63 802 / 350 181 | [INDECI, Compendio 2017](https://cdn.www.gob.pe/uploads/document/file/1048401/20180227171454120200726-15599-1ptpifw.pdf) | verificado |
| Viviendas en riesgo por lluvias | 1 114 862 | [CENEPRED vía Correo](https://diariocorreo.pe/peru/mas-de-40000-centros-poblados-en-riesgo-por-lluvias-segun-cenepred-noticia/) | referencial |
| Costo por hogar reasentado, Bogotá (2004-2009) | US$ 15 121 | [Banco Mundial/GFDRR 2011, cap. 5](https://documents1.worldbank.org/curated/en/674571468047054696/text/702830ESW0P1100ventive0resettlement.txt) | verificado |
| Prevención en EE. UU. | ≈ US$ 6 ahorrados por US$ 1 | [NIBS 2019](https://nibs.org/projects/natural-hazard-mitigation-saves-2019-report) | verificado |
| Infraestructura resistente (países de ingreso bajo y medio) | ≈ 4 a 1 (2 a 1 sin cambio climático) | [Banco Mundial 2019](https://www.worldbank.org/en/news/press-release/2019/06/19/42-trillion-can-be-saved-by-investing-in-more-resilient-infrastructure-new-world-bank-report-finds) | referencial |
| Daños del Niño costero 2017 (a mar-2017) | US$ 3124 M; Lima US$ 574 M | [RPP / Macroconsult](https://rpp.pe/economia/economia/el-nino-costero-danos-ya-suman-s--noticia-1039319) | referencial |
| Plan de Reconstrucción (PIRCC) | S/ 25 655 M | [Andina](https://andina.pe/agencia/noticia-reconstruyendo-vidas-tras-nino-costero-726636.aspx); ver `docs/peru_impacto.md` | referencial |
| Viviendas ARCC | S/ 1174 M para 45 854 familias (≈ S/ 25 600 cada una, división propia) | [Andina](https://andina.pe/agencia/noticia-reconstruyendo-vidas-tras-nino-costero-726636.aspx) | referencial |
| Bono Techo Propio, sitio propio 2026 | hasta ≈ S/ 33 000 | [Líbero, 28-mar-2026](https://libero.pe/bonos-y-subsidios/peru/2026/03/28/techo-propio-aprueban-bono-de-33-mi-soles-construir-tu-vivienda-propia-bonos-peruanos-2644684) | referencial |
| Bono de arrendamiento | S/ 500 al mes, hasta 24 meses | [El Peruano, 20-may-2026](https://elperuano.pe/noticia/296153-familias-damnificadas-por-lluvias-recibiran-bono-de-s500-al-mes-para-acceder-a-un-hogar-seguro) | referencial |
| «Una Sola Fuerza» | S/ 16,1 M para 259 familias; abandonada | [El Búho, dic-2023](https://elbuho.pe/2023/12/piura-ministerio-de-vivienda-abandona-proyecto-una-sola-fuerza-para-damnificados-del-nino-costero/) | referencial |
| 10 quebradas de Chosica | S/ 150 M (fecha de la nota no visible) | [Canal N](https://canaln.pe/actualidad/chosica-geomalla-quebrada-carosio-requiere-reparacion-n494811) | referencial |
| Proyecto integral del río Rímac | más de S/ 2000 M (23 quebradas, 63,5 km), sin financiamiento asegurado | [El Peruano, 17-jul-2026](https://www.elperuano.pe/noticia/300468-presentan-proyectos-de-prevencion-de-desastres) | referencial |
| Quebrada Huaycoloro | más de S/ 305 M | [Gestión](https://gestion.pe/peru/contraloria-alerta-incertidumbre-en-culminacion-de-obra-para-evitar-inundaciones-en-quebrada-huaycoloro-noticia/) | referencial |
| Drenaje pluvial de Piura (4 distritos) | S/ 7700 M | [El Tiempo, 4-jul-2026](https://eltiempo.pe/local/mas-de-700-cuencas-ciegas-amenazan-a-piuranos/) | referencial |
| Beneficiarios del drenaje de Piura | 682 839 habitantes | [Correo, 22-feb-2026](https://diariocorreo.pe/edicion/piura/avanzan-estudios-del-proyecto-de-drenaje-pluvial-en-piura-castilla-veintiseis-de-octubre-y-catacaos-noticia/) | referencial |
| Defensas en el río Piura (ARCC) | ≈ S/ 400 M, más de 21 km | [Correo](https://diariocorreo.pe/edicion/piura/piura-la-arcc-financio-obras-de-prevencion-por-cerca-de-s-400-millones-en-rio-y-drenaje-pluvial-noticia/) | referencial |
| Solución integral del río Piura | más de S/ 4000 M (≈ S/ 4986 M en presentaciones al Congreso) | [Andina](https://andina.pe/ingles/noticia-reconstruccion-primera-actividad-solucion-integral-del-rio-piura-sera-salida-al-mar-886315.aspx) | referencial |
| Reconstrucción en la región Piura | S/ 7219 M transferidos | [Correo](https://diariocorreo.pe/edicion/piura/retraso-reconstruccion-1092-obras-pendientes-piura-noticia/) | referencial |
| Quebradas San Idelfonso y San Carlos (Trujillo) | más de S/ 1300 M; ≈ 70 000 en intervención directa, 800 000 en Trujillo metropolitano | [Correo, 8-jul-2025](https://diariocorreo.pe/edicion/la-libertad/proyecto-quebradas-san-idelfonso-y-san-carlos-protegera-a-mas-de-800-mil-trujillanos-frente-a-lluvias-peru-noticia/) | referencial |
| Drenaje pluvial de Trujillo | S/ 260,6 M + S/ 9,7 M (ARCC, ene-2022) | [Congreso](https://www.congreso.gob.pe/Docs/comisiones2021/pro-inversion/files/presentaciones/drenaje_pluvial.pdf) | referencial (no releído; el PDF da 404 a descargas automáticas) |
| Mi Abrigo, Puno | ≈ S/ 11 M para 755 viviendas | [Andina](https://andina.pe/agencia/noticia-puno-acondicionara-755-viviendas-termicas-para-enfrentar-las-heladas-746698.aspx) | referencial |
| Wasiymi, Puno | más de S/ 2 M para 38 viviendas | [Andina, dic-2025](https://andina.pe/agencia/noticia-puno-mvcs-entrega-38-viviendas-rurales-wasiymi-cabanillas-y-manazo-1056635.aspx) | referencial |
| Ingreso per cápita 2024 / línea de pobreza | S/ 1196 / S/ 454 al mes | [Canal N citando al INEI](https://canaln.pe/actualidad/pobreza-monetaria-bajo-276-2024-segun-inei-n483303) | referencial |

## Sin dato

- Cuántas viviendas están en zonas declaradas **no mitigables** (la cifra que decide dónde reubicar).
- Cuántas casas viven en el cauce mismo de cada quebrada (para repartir el costo de cada obra).
- Costo oficial del suelo urbanizado para reasentar en Piura o Lima.
- Pérdida de ingreso medida en familias reubicadas en el Perú (se usa un supuesto).
- Pérdida por familia en Puno en un año seco ligado a El Niño.
- Daño del estrés hídrico en Lima por año Niño.
- Costo de impedir que se vuelva a ocupar la zona que se deja.

## Lo que el modelo deja fuera

- **Vidas** (2017: 162 muertos). Contarlas favorece proteger y, en zonas no mitigables, reubicar.
- **Comercio, empleo y empresas paradas**: se cuenta solo el daño de la casa y una parte del daño público.
- **Niños seguidos**: si el siguiente llega antes de terminar la reconstrucción, el daño crece.
- **Inflación**: los montos son de años distintos (2009 a 2026) y no se ajustaron.
- **Riesgo moral**: proteger puede atraer más gente a la zona protegida.

## Conclusión

Con números conservadores, **reubicar no es la respuesta general a más Niños fuertes**: cuesta de 2,5 a 11 veces más que proteger, porque además de la casa hay que pagar suelo seguro, servicios y el sustento que se pierde. Lo que sí cambia con un clima de Niños más seguidos es que **proteger pasa a pagarse sola** en quebradas y en el Bajo Piura, y que **en las zonas no mitigables reubicar empieza a ganar** si los Niños fuertes llegan cada 3 o 4 años.

Pero el número es la mitad de la respuesta. Los reasentamientos peruanos de 2017 no fallaron por falta de plata (Una Sola Fuerza tenía S/ 16,1 M), sino porque **no hubo suelo seguro, empleo cerca ni servicios antes de la mudanza**. Sin esas tres cosas, la familia vuelve al lote expuesto y el Estado paga dos veces. Por eso la secuencia es: identificar las zonas no mitigables, conseguir suelo seguro cerca del sustento, llevar agua y vías, mudar con la gente y cerrar la zona que se deja.
