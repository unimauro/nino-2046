# Revisión de diseño y usabilidad · nino-2046

Revisión del 30-nov-2026 sobre la página publicada (https://unimauro.github.io/nino-2046/), CSS `estilo.css?v=11`.

**Cómo se revisó.** Capturas con Chrome headless a 500 px (el ancho mínimo de headless; un celular típico tiene 360 a 412 px, así que en un teléfono real todo lo que se ve apretado aquí se ve más apretado) y a 1280 px, con `--force-prefers-reduced-motion`. Contrastes calculados con la fórmula WCAG 2.1. Daltonismo simulado con las matrices de Machado (2009, severidad total) y distancia ΔE en CIELAB: menos de 20 se confunde con facilidad y menos de 12 es prácticamente igual. Los recortes están en `docs/diseno/`.

**Medida del problema.** La página mide **15 750 px a 500 px de ancho, unas 20 pantallas de celular**. Tiene 13 secciones, 11 lienzos interactivos y 14 párrafos de nota en gris pequeño. El dato que justifica la advertencia (2026 es el récord de 156 años) aparece recién a unos 1 000 px, después del menú.

---

## 1. Los 10 problemas más importantes

### P1. La primera pantalla no dice nada de 2026
Recorte: `docs/diseno/01-primera-pantalla.png`

En un celular, la primera pantalla tiene un título en forma de pregunta ("¿Cada cuánto vuelve El Niño?"), una bajada metafórica ("es un pulso irregular del Pacífico") y un gráfico de 156 años sin escala vertical. Las palabras "récord", "2026", "Piura" y "+3.1 °C" no están. Quien solo vea esa pantalla, o la vista previa de WhatsApp, no se entera de la advertencia.

**Corrección**
- `index.html` l. 17-19:
  - `.sobre`: `Alerta · El Niño 2026-27 · Perú`
  - `h1`: `El Niño de 2026 es el más intenso en 156 años de registro`
  - `.bajada`: `El Pacífico central está +3.1 °C sobre lo normal y el mar frente a Piura, +5.0 °C (datos provisionales). Un Niño fuerte vuelve en promedio cada 8 a 10 años, pero no es un reloj: entre uno y otro han pasado de 3 a 15 años.`
  - Las cifras tienen que salir del mismo código que llena `#ahora-txt` (app.js l. 452). No hay que escribirlas a mano.
- Mover `#ahora-stats`, solo las dos primeras tarjetas, al hero, **encima** del gráfico. Las tarjetas "Pico según el modelo" y "Terminaría hacia" van a la sección Hoy, porque son extrapolaciones del modelo y no deben tener el mismo peso que lo medido.
- La pregunta "¿Cada cuánto vuelve?" baja a ser el `h2` de la sección `#respuesta`.

### P2. En el gráfico principal, un futuro simulado pesa tanto como los datos
Recorte: `docs/diseno/02-hero-futuro-simulado.png`

A la derecha de "hoy", el sorteo por defecto (semilla 20261130) dibuja Niños "muy fuertes" con año: 2034, 2041, 2048, 2060, 2066, 2074, 2092. Usan el mismo tamaño de letra que 1983 y 1998 y solo se distinguen por un gris más claro. En ese sorteo, **2041 y 2092 quedan casi a la altura de 2026**, aunque la propia tabla de `#futuros` dice que solo el 12 % de los futuros supera a 2026 antes de 2050. Un periodista que haga captura de pantalla se lleva "habrá un Niño muy fuerte en 2041". Eso es justo la exageración que el autor quiere evitar.

Además, el eje vertical no tiene números (solo la línea "fuerte: +1.5 °C", que los puntos tapan), el "2026 ↑" está en 10 px y el último año del eje sale cortado ("210").

**Corrección** (app.js, función `heroe`)
- Al abrir, mostrar solo lo observado: tramo `1950,2027`. El futuro aparece con un botón `Ver un futuro simulado`, que reemplaza a "Otro futuro" mientras no se haya pedido.
- Cuando el futuro sí se muestre:
  - l. 179, área simulada: `area(..., 0.45)` → relleno `#93a7b8` con alfa `0.22` en lugar del rojo y el azul.
  - l. 186, sin años para los simulados: `if (!hueco && (n === 3 || …))`.
  - Rótulo fijo en la banda simulada: `simulación, no pronóstico`, 11 px, `#93a7b8`.
- Anotar el 2026: punto de radio 7, etiqueta `2026: +3.1 °C · récord` de 13 px en negrita `#fff`, con una línea guía.
- Eje vertical con marcas `0`, `+1.5`, `+3` en 11 px `#93a7b8`, a la izquierda, y `ml = 28`.
- Eje horizontal: `mr = 14`, para que "2100" no se corte.

### P3. Tres cifras distintas para la temperatura de "hoy"
Recortes: `03-hoy-tarjetas-nota.png`, `05-calor-2026-mapa.png`, `07-ysi-defecto-marzo.png`

| Lugar | Pacífico central | Costa del Perú |
|---|---|---|
| Hoy (`#ahora`) | +3.1 (promedio de los 2 últimos meses, HadISST + CPC) | +5.0 |
| Mapa del calor, oct 2026 | +3.2 (ERSST) | +5.0 |
| ¿Y si…? ("Costa hoy (oct, +5.3)") y su nota | +3.25 | +5.3 (OISST, octubre) |

Las tres son correctas, pero vienen de bases y periodos distintos, y la página no lo dice al lado de cada número. Para un periodista esto parece un error, y le quita credibilidad a todo lo demás.

**Corrección**
- Cada número de "hoy" lleva su periodo en el rótulo: `+3.1 °C · prom. set-oct 2026`, `+5.3 °C · octubre 2026`.
- En `#ysi`, el botón `Costa hoy (oct, +5.3)` pasa a `Costa, octubre 2026 (+5.3)`.
- Debajo de las tarjetas de Hoy va una sola línea: `Las cifras varían en décimas según la base de datos (HadISST, ERSST, OISST); usamos el promedio de dos meses para no exagerar un mes aislado.`
- Además hay un error en `ysi.js`: con "Costa hoy" (20.9 + 5.3 = 26.2 °C) se supera el umbral de 26 °C, así que nunca se ve el veredicto "bajo", cuyo texto dice "así está hoy la costa", y en su lugar sale el veredicto "conocido", que habla de los desastres de marzo. Hay que corregir el umbral, o el texto, para que el caso de hoy muestre el veredicto que le corresponde.

### P4. Los colores significan cosas distintas en cada gráfico
Recortes: `05-calor-2026-mapa.png`, `09-recuperar-etiquetas-cortadas.png`, `10-mapa-mundo-defecto.png`

- **Naranja** (`--n1`) es "Niño moderado". Pero también es +2 °C en el mapa del calor, la línea del Pacífico central en la mini serie, "antes de 2050" en Recuperación y "sequía" en el mapa de zonas.
- **Rosa** (`--n3`) es "muy fuerte". Pero también es +5 °C en el mapa, la línea de la costa, "calor extremo" en zonas y el marcador "nunca medido" de ¿Y si…?.
- **Rojo** (`--n2`) es "fuerte". Pero también son las barras de espera en "No es un reloj" y "antes de 2100" en Recuperación.
- **Morado** (`#a855f7`, `#2a0f3a`) aparece en ¿Y si…? con un quinto significado.

El lector aprende en el hero que rosa = muy fuerte y lo vuelve a aplicar donde no corresponde.

**Corrección.** `--n0…--n3` quedan reservados solo para la categoría de intensidad. Todo lo demás va en tinta o gris, con etiquetas directas sobre el gráfico:
- **Mini serie del calor** (calor.js l. 170): Costa del Perú `#e8eef4` 2.5 px sólida, Pacífico central `#93a7b8` 1.5 px discontinua `[4,3]`, nombre al final de cada línea.
- **Recuperación** (`c-rec`): una sola barra por escenario, "antes de 2050", en `#e8eef4` al 85 %. El "antes de 2100" va como número a la derecha en `#93a7b8`.
- **"No es un reloj"** (`c-hist`): barras `#93a7b8` al 70 %; esperas reales en `#fbbf24`.
- **¿Y si…?**: quitar `.ver.fuera` morado. Todo estado no medido va en panel normal con la insignia `HIPÓTESIS` (ver P10 y la sección 3).

### P5. Contraste y tamaño de letra
Recortes: `12-costos-imagen-topex.png`, `07-ysi-defecto-marzo.png`

| Color | Uso | sobre #06121d | sobre #0c1e2e | Veredicto |
|---|---|---|---|---|
| `--tinta` #e8eef4 | texto | 16.2 | 14.5 | AAA |
| `--tenue` #93a7b8 | intro, notas | 7.6 | 6.8 | AAA/AA |
| #64788a | créditos de fotos (0.72rem), números del eje de ¿Y si…? (10 px) | 4.1 | **3.7** | **No cumple AA** (es texto pequeño) |
| `--n2` #ef4444 | rótulo "fuerte: +1.5 °C" (canvas, alfa `cc`, 10 px) | 5.0 | 4.5 → **≈3.6 con alfa** | **No cumple** |
| `--n1` #fb923c | puntos, bordes | 8.3 | 7.5 | OK |
| `--n3` #f0abfc | puntos, cifras | 10.7 | 9.6 | OK |
| `--frio` #38bdf8 | | 8.8 | 7.9 | OK |
| `--acento` #fbbf24 | enlaces, botones | 11.3 | 10.1 | OK; botón: texto #1a1200 sobre #fbbf24 = 11.1 |
| `--borde` #1c3549 | borde de chips, conmutadores, tarjetas | 1.5 | **1.3** | **No cumple 3:1 para controles** (WCAG 1.4.11): un chip sin seleccionar casi no se ve como botón |

Tamaños: varios textos del canvas tienen 10 px ("2026 ↑", etiquetas de los ejes, el ▼ de meses históricos). También son muy pequeños `.insig` (0.66rem ≈ 10.5 px), `.tarjeta .k` (0.74rem en mayúsculas) y `.leyenda` (0.78rem). En la mayoría de los celulares la pantalla no se amplía en un canvas.

**Corrección (CSS)**
```css
:root { --borde-ctrl: #4a6d88; }            /* 3.1:1 sobre panel, 3.5:1 sobre fondo */
.chips button, .conmutador, .zoom-ctrl button, .estres input { border-color: var(--borde-ctrl); }
.costos small { color: var(--tenue); font-size: 0.78rem; }
.insig { font-size: 0.72rem; }
.tarjeta .k { font-size: 0.78rem; }
.leyenda, .leyenda-grad .marcas { font-size: 0.82rem; }
#ysi-mes button { padding: 9px 12px; }   /* objetivo táctil ≥ 40 px */
```
En el canvas: tamaño mínimo 11 px, y 12 px para todo texto que hay que leer. En ysi.js l. 76, `#64788a` → `#93a7b8`. En app.js l. 160, `"#ef4444cc"` → `"#f87171"` (6.1:1).

### P6. Daltonismo: el mapa de zonas confunde lluvia con pesca
Recorte: `10-mapa-mundo-defecto.png`

ΔE simulado (normal / deuteranopía / protanopía):
- **lluvia #38bdf8 vs colapso pesquero #a78bfa: 53 / 10 / 22.** Con deuteranopía (alrededor del 5 % de los hombres) son el mismo color.
- calor #f472b6 vs lluvia #38bdf8: 78 / 37 / **20**.
- incendios #ef4444 vs huaicos #fb7185: **28 / 26 / 24**, aunque no aparecen en la misma vista.
- Categorías del hero, moderado #fb923c vs fuerte #ef4444: 41 / **21** / 37. Es aceptable porque el tamaño del punto también cambia con la categoría. Con puntos de 6 a 10 px igual queda justo.
- Mini serie, naranja #fb923c vs rosa #f472b6: tritanopía **12**.

**Corrección**
- mapa.js l. 6: `pesca: "#e8eef4"` con trazo discontinuo (`ctx.setLineDash([3,2])` en el borde del marcador). ΔE contra lluvia con deuteranopía: 46.
- En la leyenda, cada tipo lleva también un símbolo de texto: `▲ lluvia`, `◆ sequía`, `● calor`, `✶ incendios`, `◌ pesca`.
- Hero: mantener la diferencia de tamaño entre categorías y subirla un poco, `n + 3` en lugar de `n + 2`.
- Mini serie: se resuelve con P4 (tinta y gris).

### P7. Demasiadas secciones, demasiado texto gris y la conclusión antes de la evidencia
Recortes: `04-conclusion-tres-bloques.png`, `08-futuros-lluvia-puntos.png`

- **La conclusión** llega en la segunda pantalla, antes de cualquier evidencia, con tres bloques de unas 60 palabras en gris. Se lee como una opinión sin respaldo.
- Hay **cuatro secciones** que usan la misma simulación con cuatro gráficos distintos: Décadas, No es un reloj, 400 futuros y Recuperación. Cada una tiene sus propios chips de escenario: "Menos variable", "Promedio", "Como las últimas…". El texto del chip queda cortado ("Como las últim") y nada indica que se puede deslizar.
- El gráfico de 400 futuros (`08`) tiene unos 1 200 puntos en 500 × 560 px. Ahí no se puede leer ninguna cifra. Las cifras están en las tarjetas de abajo.
- Hay 14 bloques `.nota` de 0.86rem, varios de más de 80 palabras. La de `#ahora` (`03`) tiene 75 palabras en una sola frase, con paréntesis anidados.

**Corrección**: el orden de la sección 2. Las notas de método van a `<details>`. Cada `.nota` que quede visible tiene como máximo 2 líneas en el celular (≈ 30 palabras).

### P8. "Dónde golpea" abre en el mapa mundial y lista los departamentos en orden alfabético
Recortes: `10-mapa-mundo-defecto.png`, `11-mapa-peru-piura.png`

El público es peruano, pero el mapa abre en "Mundo". Ahí el Perú son dos marcadores encimados y la etiqueta "Costa norte del Perú y costa de Ecuador" choca con el marcador 1. En la vista Perú, la lista de departamentos empieza por Amazonas y Áncash, y Piura, el caso central, está escondido. Además, las etiquetas Lambayeque y Cajamarca se pisan.

**Corrección**
- mapa.js: vista inicial `peru`, con `dep=PIURA` seleccionado.
- El conmutador queda en este orden: `Perú · Latinoamérica · Mundo`.
- `#zona-lista` se ordena de mayor a menor número de damnificados más afectados en 2017. Cada chip muestra la cifra: `Piura · 465 mil`.
- En el mapa se rotulan solo los 5 primeros. Los demás aparecen al tocarlos.

### P9. Recuperación: etiquetas cortadas e información duplicada
Recorte: `09-recuperar-etiquetas-cortadas.png`

A 500 px, los nombres de escenario se cortan a la izquierda ("últimas décadas (+9 %)", "i sigue subiendo (+17 %)"). En un teléfono de 390 px se cortarán más. Las 10 barras repiten lo mismo que las 4 tarjetas de abajo. La tarjeta "Tiempo sin emergencia · años para adaptar con calma" es un adorno: "con calma" no es un dato.

**Corrección**
- En el celular, el nombre del escenario va encima de su barra y no a la izquierda (`if (w < 600) etiqueta en y - 6, x = ml`). En escritorio, `ml = ctx.measureText(nombreMasLargo).width + 16`.
- Se queda una barra por escenario (ver P4).
- Se quitan las tarjetas "Golpe sobre golpe antes de 2100" y "Tiempo sin emergencia". El rótulo de "Tiempo reconstruyendo" pasa a `de los años entre 2027 y 2100 con una reconstrucción en curso`.

### P10. Imágenes y textos que adornan sin informar
Recorte: `12-costos-imagen-topex.png`

- La imagen TOPEX de "Lo que ya costó" es la más llamativa de la página y es un arcoíris sin leyenda. No se sabe qué representan sus colores, y su escala no tiene nada que ver con la del mapa del calor. **Reemplazarla** por un fotograma del propio `#calor` (dic 1997, misma escala), o quitarla y dejar solo las dos fotos de Piura 2017, que sí informan.
- "¿Y si llega a +8 o +10 °C?" es un título que plantea un escenario que, según la propia página, ningún escenario publicado proyecta (ver sección 3).
- El botón "● Grabar video" aparece dos veces y compite con "Reproducir" con el mismo tamaño. Pasarlo a una fila final "Compartir" (ver sección 4), o dejarlo solo como enlace de texto bajo cada animación.

---

## 2. Orden narrativo propuesto

Regla: cada pantalla del celular responde una sola pregunta, y lo medido va antes que lo simulado.

### Pantalla 1: la advertencia (todo dentro de 390 × 760 px)
1. `ALERTA · EL NIÑO 2026-27 · PERÚ`, y a la derecha `datos al <fecha>`.
2. h1: **El Niño de 2026 es el más intenso en 156 años de registro**, en 2 o 3 líneas, `clamp(1.9rem, 7.5vw, 3.6rem)`.
3. Dos cifras grandes lado a lado:
   - `+3.1 °C · Pacífico central · récord desde 1870`
   - `+5.0 °C · mar frente a Piura · récord desde 1982`
   - Ambas con la insignia `provisional`.
4. Una línea: `¿Cada cuánto? Un Niño fuerte, cada 8 a 10 años en promedio; el siguiente puede llegar en 3 o en 15.`
5. Gráfico de 1950 a 2026, solo lo observado, 180 px de alto, con el 2026 anotado (P2).
6. Botón `Compartir por WhatsApp` (`https://wa.me/?text=` con título y URL) y enlace `Seguimiento oficial: ENFEN`.

El menú sticky va **después** de esta pantalla y con 5 entradas: Hoy · A quién golpea · Cómo ocurre · Cada cuánto · ¿Más seguido?

### Cuerpo (5 secciones)
| # | Sección nueva | Se funde con | Contenido que queda |
|---|---|---|---|
| 1 | **Qué falta saber para 2027** | `#ahora` + la nota clave de `#ysi` | La pregunta que decide el daño: *¿pasará el mar frente a Piura los 28.5 °C (récord de mar 1998) en febrero o marzo?* Va con la barra de ¿Y si…? fija en tres casos (sección 3). Las tarjetas "Pico según el modelo" y "Terminaría hacia" llevan la insignia `extrapolación`. Enlace a ENFEN/NOAA. |
| 2 | **A quién golpea** | `#zonas` (Perú por defecto) + `#costo` | Mapa del Perú, ficha de Piura y las cifras de 2017 (285 mil damnificados, 493 puentes, S/ 25 655 millones). Lo de 1983 y 1998 va como dos líneas de texto. Mundo y Latinoamérica quedan como pestañas secundarias. |
| 3 | **Cómo ocurre** | `#como` + `#calor` | Primero el esquema de 5 pasos y debajo "Así se ve con datos reales", con 2026 por defecto y 1997-98 para comparar. El párrafo sobre Niño 3.4 y Niño 1+2 se queda, porque se necesita para entender los dos números del inicio. |
| 4 | **Cada cuánto vuelve** | `#respuesta` + `#reloj` | Las 4 tarjetas (cualquier, moderado, fuerte, muy fuerte) y el histograma de esperas en gris. Frase central: "el promedio engaña: de 3 a 15 años". |
| 5 | **¿Vendrán más seguido?** | `#aumenta` + `#conclusion` + `#recuperar` | La línea de variabilidad de 30 años, los tres bloques de la conclusión recortados a 25 palabras cada uno y **después** de la evidencia, y el control de años de reconstrucción con una barra por escenario. |

### Anexo plegable (`<details class="anexo">`, cerrado por defecto)
- **Explorar los futuros simulados:** Décadas, 400 futuros con su tabla y el panel de escenarios. Los chips de escenario se definen una sola vez, aquí.
- **Calculadora "¿Y si…?" completa:** los 12 meses, el deslizador hasta +10 y la tabla del Pacífico central.
- **Método, límites y fuentes:** todo `#metodo`.
- **Las notas largas** de las secciones de arriba.

```html
<details class="anexo" id="anexo"><summary>Para quien quiera más: simulaciones, calculadora y método</summary> … </details>
```
```css
.anexo > summary { cursor: pointer; padding: 14px 16px; border: 1px solid var(--borde-ctrl); border-radius: 10px; font-weight: 600; }
```
Los lienzos del anexo se inicializan al abrirlo (evento `toggle`), lo que además ahorra JS en la carga inicial. Los enlaces `?esc=` y `#futuros` tienen que abrir el `<details>` automáticamente.

Resultado esperado: alrededor de 8 pantallas de celular, en lugar de unas 20.

---

## 3. Mapa del calor (`#calor`) y "¿Y si…?" (`#ysi`)

### 3.1 Mapa del calor
Recortes: `05-calor-2026-mapa.png`, `06-calor-1997-defecto.png`

**Qué no se entiende**
1. **Abre en 1997-98 y se reproduce solo.** El evento de la advertencia, 2026, es el último chip, y en el celular queda cortado ("2026 (en cu") y fuera de la pantalla.
2. **El Perú, que es el protagonista, mide unos 15 px.** El mapa tiene `clamp(210px, 40vw, 470px)`, es decir 210 px de alto para unos 160° de longitud. "Piura ●" se monta sobre la caja 1+2. La nota "la rejilla y la escala horizontal se estiran en pantallas angostas" reconoce la distorsión pero no la corrige.
3. **La leyenda de color está separada del mapa** por la mini serie, y la intro explica los colores en prosa ("Naranja, rojo y rosa…").
4. **Hay dos escalas de color.** El modo "Temperatura" cambia a otra paleta, de azul a rojo vino, con otra línea de referencia de 28 °C. Es una segunda lectura completa metida en un conmutador.
5. **La mini serie usa naranja y rosa** (P4), y no hay con qué comparar. La pregunta natural es "¿2026 va por encima o por debajo de 1997 en el mismo mes?", y el gráfico no la contesta.
6. **Para un video, 18 meses a 900 ms cada uno no tienen pausa en el pico.** El momento clave pasa en menos de un segundo.

**Mejoras**
- Abrir en **2026, en el último mes**, sin reproducción automática. Orden de los chips: `2026 (en curso) · 1997-98 · 1982-83 · 2015-16 · 2023-24`. En calor.js l. 205: `est.ev = iq >= 0 ? iq : anom.eventos.findIndex(e => e.id === "2026"); est.t = nMeses() - 1;`. Reordenar en el JSON o en el `map` del chip.
- Altura en el celular: `.alto-calor { height: clamp(260px, 64vw, 470px); }`. Por debajo de 600 px, recortar el dominio a 150°E–75°W (`L0`/`L1` en `proyeccion()`), así el Perú ocupa el doble. Quitar la nota del "se estira".
- Leyenda **pegada debajo del mapa**, con texto en los extremos: `← más frío` · `normal` · `más caliente →`. La intro pasa a una línea: `Cada cuadro es un mes. Mira cómo el calor cruza de Asia al Perú.`
- El modo "Temperatura" pasa al anexo. Si se queda, su paleta no puede usar los tonos de las categorías.
- Mini serie: costa en `#e8eef4`, Pacífico central en `#93a7b8` discontinuo, y **1997-98 de la costa como línea fantasma** (`#e8eef4` al 30 %, alineada por mes del ciclo), con el rótulo `1997-98` al final. Esa sola línea responde si 2026 va peor que el récord, mejor que cualquier párrafo.
- Al reproducir, retener **1.5 s el mes pico** con el rótulo `Pico: <mes año> · costa +X °C`. Al grabar el video, agregar al final un cuadro de 2 s con la fuente y la URL.
- "Piura ●": alinearlo a la izquierda del punto (`alin: "right"`, `x - 8`) y bajarlo 10 px para que no toque la caja 1+2.

### 3.2 ¿Y si…?
Recorte: `07-ysi-defecto-marzo.png`

**Qué no se entiende**
1. **El título "¿Y si llega a +8 o +10 °C?" plantea un escenario que la propia página dice que no existe.** La aclaración está al final, en gris: "Ningún escenario publicado proyecta anomalías de +8 o +10 °C… hace falta triplicar la energía del Pacífico". Ese título va contra la regla de no exagerar.
2. **El estado inicial es una hipótesis presentada como hallazgo.** Abre en costa, marzo, +5.3, es decir 31.9 °C, con el recuadro morado "Muy por encima de todo lo medido… territorio desconocido". Es el elemento más llamativo de la sección, y describe algo que no ha pasado.
3. **Hay cuatro formas de fijar el mismo estado:** 5 casos rápidos, conmutador de región, 12 meses y un deslizador. Para un ciudadano son demasiadas decisiones.
4. **En el lienzo**, el rótulo "31.9 °C" se encima a la marca "32°" del eje. Los triángulos de "meses históricos" no dicen a qué año corresponde cada uno. Con 190 px de alto, "~26 °C", "normal en mar" y "nunca medido →" se apiñan.
5. **La conclusión más útil de toda la página está en una nota gris al pie:** *"la pregunta clave para 2027 no es si la anomalía sigue en +5, sino si el mar frente a Piura pasa de 28.5 °C en febrero o marzo"*.

**Mejoras**
- Título nuevo: **`La cifra que hay que vigilar: el mar frente a Piura en marzo`**. Bajada: `Lo que trae lluvias no es la anomalía sino la temperatura real del mar. Hoy está a 26.1 °C; en 1998 y 2017 pasó de 28 °C en marzo.`
- La versión de la página principal se reduce a **tres casos fijos** en un conmutador (sin deslizador ni meses):
  1. `Hoy · oct 2026 · 26.1 °C` (medido)
  2. `Récord · mar 1998 · 28.5 °C` (medido)
  3. `Si la anomalía de hoy (+5.3) siguiera en marzo · 31.9 °C` con la insignia `HIPÓTESIS`
- Estado inicial: el caso 1. En ysi.js l. 10: `const est = { reg: "n12", mes: 9, anom: 5.3 };` y corregir el umbral del veredicto (P3).
- Veredictos: sin fondo morado. `.ver.fuera { background: var(--panel); border-color: var(--n3); }` y anteponer `<span class="insig referencial">Hipótesis</span>` a todo caso no medido. El texto "territorio desconocido" pasa a `No hay medición con la que compararlo.`
- Lienzo: `.alto-ysi { height: 230px; }`. Las marcas del eje se ocultan si quedan a menos de 30 px del valor elegido. Cada triángulo histórico lleva su año abreviado en 11 px (`98`, `17`, `23`, `83`) y se alternan arriba y abajo para que no choquen.
- La calculadora completa (12 meses, deslizador hasta +10, Pacífico central y la tabla "Energía triplicada (irreal)") va al anexo con el título honesto `Calculadora: anomalía → temperatura real`.
- La frase "la pregunta clave para 2027…" sube a la sección 1 ("Qué falta saber para 2027"), en texto normal y en `--tinta`.

---

## 4. Tarjeta para compartir (og:image, 1200 × 630)

Hoy la página **no tiene `og:image`**, así que WhatsApp muestra solo el título, que además es una pregunta. Esto es lo más barato de corregir y lo que más alcance da.

### Composición
WhatsApp y otras apps a veces recortan la imagen al cuadrado central, así que lo esencial va entre x = 285 y x = 915.

```
┌──────────────────────────────────────────────────────────────┐ fondo #06121d
│  EL NIÑO 2026-27 · PERÚ                      (y=70, centrado) │ 26 px, #fbbf24, mayúsculas, tracking .18em
│                                                              │
│                    +3.1 °C                   (y=215)         │ serif 150 px, #f0abfc (= "muy fuerte")
│     el Niño más intenso en 156 años de registro (y=290)      │ serif 40 px, #e8eef4
│     mar frente a Piura: +5.0 °C · datos provisionales (y=335)│ sans 26 px, #93a7b8
│                                                              │
│  ▁ ▁ ▂ ▁ ▃ ▁ ▅ ▂ ▁ ▆ ▁ ▁ ▃ ▆ ▂ ▃ ▇ ▂ ▁ ▄ ▁ ▆ ▃   █  (y=400–540)│ picos 1950→2026, ancho completo
│              1983   1998    2016  2026                       │ 18 px #93a7b8; "2026" 22 px negrita #f0abfc
│──────────────────────────────────────────────────────────────│ línea #1c3549
│  Índice Niño 3.4 recalculado · HadISST/NOAA   unimauro.github.io/nino-2046 │ 20 px #93a7b8 (y=595)
└──────────────────────────────────────────────────────────────┘
```

- **Barras:** un pico por episodio desde 1950, ancho 14 px, separadas según el año. Todas en `#93a7b8` al 55 %, salvo **2026, en `#f0abfc` al 100 %**. Línea discontinua `#ef4444` al 50 % en +1.5 °C, sin rótulo. Solo se rotulan los años 1983, 1998, 2016 y 2026.
- **Sin futuro simulado en la tarjeta:** solo lo medido.
- **Texto exacto:**
  - `EL NIÑO 2026-27 · PERÚ`
  - `+3.1 °C`
  - `el Niño más intenso en 156 años de registro`
  - `mar frente a Piura: +5.0 °C · datos provisionales`
  - `Índice Niño 3.4 recalculado · HadISST/NOAA` · `unimauro.github.io/nino-2046`
- **Fuentes:** la serif del sitio (Iowan/Palatino). En Pillow, usar una serif libre equivalente (por ejemplo Source Serif 4) y una sans (Inter o la del sistema).
- **Generación:** script `etl/og.py` con Pillow, que lee `site/data/observado.json`, para que el número se actualice con los datos. La salida va a `site/img/og.png`, de menos de 300 KB.

### Metadatos (index.html, `<head>`)
```html
<title>El Niño 2026, el más intenso en 156 años · Perú</title>
<meta property="og:title" content="El Niño de 2026 es el más intenso en 156 años de registro">
<meta property="og:description" content="Pacífico central +3.1 °C, mar frente a Piura +5.0 °C (provisional). Cada cuánto vuelve, cómo ocurre y a quién golpea.">
<meta property="og:image" content="https://unimauro.github.io/nino-2046/img/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="+3.1 °C: el Niño 2026 es el más intenso en 156 años de registro. Barras de los picos de El Niño desde 1950, con 2026 destacado.">
<meta property="og:url" content="https://unimauro.github.io/nino-2046/">
<meta name="twitter:card" content="summary_large_image">
```
La URL de `og:image` tiene que ser absoluta. WhatsApp guarda la vista previa en caché: después de publicar, compartir una vez con `?v=2` para que la regenere.

---

## Recortes de referencia (`docs/diseno/`)
| Archivo | Muestra |
|---|---|
| 01-primera-pantalla.png | primera pantalla en el celular, sin 2026 ni cifras |
| 02-hero-futuro-simulado.png | futuro simulado con años rotulados; 2041 y 2092 casi a la altura de 2026 |
| 03-hoy-tarjetas-nota.png | tarjetas de Hoy y la nota de 75 palabras |
| 04-conclusion-tres-bloques.png | conclusión con mucho texto antes de la evidencia |
| 05-calor-2026-mapa.png | mapa de 2026: Perú diminuto, Piura sobre 1+2, líneas naranja y rosa |
| 06-calor-1997-defecto.png | estado inicial 1997-98 y el chip 2026 cortado |
| 07-ysi-defecto-marzo.png | ¿Y si…? abre en la hipótesis de 31.9 °C, con el rótulo encima del eje |
| 08-futuros-lluvia-puntos.png | 400 futuros: unos 1 200 puntos que no se pueden leer |
| 09-recuperar-etiquetas-cortadas.png | nombres de escenario cortados a la izquierda |
| 10-mapa-mundo-defecto.png | mapa de zonas en Mundo y la leyenda lluvia/pesca |
| 11-mapa-peru-piura.png | vista Perú: etiquetas que se pisan y lista alfabética |
| 12-costos-imagen-topex.png | imagen arcoíris sin leyenda |
