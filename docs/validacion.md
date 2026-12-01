> **Nota (1-dic-2026):** varios hallazgos de este documento ya se corrigieron. «Si la tendencia sigue» (hoy «Si no se hace nada») parte de +9 % y no de +25 %, y con 400 futuros da un Niño fuerte cada 5.9 años y uno muy fuerte cada 9.6 años, no 5.0/7.4. El resto se conserva como registro de la validación original.

# Validación adversarial del simulador

Proyecto nino-2046 · 30-nov-2026 · script: `etl/validacion.py` · datos: `site/data/modelo.json` y `observado.json` tal como están publicados hoy (serie hasta noviembre de 2026, futuros desde diciembre de 2026).

Reproducir (8 núcleos; todo junto unos 7 minutos, la mayor parte en la prueba 3):

```
~/.venvs/nino-2046/bin/python etl/validacion.py --json /tmp/validacion.json
~/.venvs/nino-2046/bin/python etl/validacion.py --pruebas 1,5,6      # solo algunas
```

Convenciones. "Fuerte+" = pico trimestral ≥ 1.5 °C en Niño 3.4; "muy fuerte" = ≥ 2.0 °C. "Rango" = posición de lo observado dentro de la distribución del modelo (0.5 = centro; < 0.025 o > 0.975 = incompatible al 95 %). "Ventana de 76 años" = un tramo simulado del mismo largo que 1950-2025. Todas las cifras de esta nota salen de la corrida del 30-nov-2026; con otras semillas cambian en el último decimal.

## 0. Veredicto

| # | Prueba | Veredicto |
|---|---|---|
| 1 | Incertidumbre de "fuerte cada ~9.6 años" y "muy fuerte cada ~19" | **Pasa con reservas.** Las cifras son correctas como conteo, pero su incertidumbre es enorme y la página no la muestra. |
| 2 | Lo que no se usó para calibrar | **Pasa con reservas** en frecuencias, duración, La Niña y espectro; **falla** en el ciclo estacional (bloqueo de primavera). 1870-1949 es solo parcialmente compatible. |
| 3 | Sensibilidad (climatología, umbrales, periodo, semilla, subpasos) | **Pasa con reservas.** Robusto a semilla, climatología, estructura y redondeo; muy sensible al periodo de calibración (muy fuerte cada 15 a 38 años) y al corte de categoría. Parámetros no identificados; predicciones sí. |
| 4 | Mecanismo de los escenarios y "Si la tendencia sigue" | Escalar el ruido: **pasa con reservas**. "Si la tendencia sigue": **falla** tal como está construido. |
| 5 | Condición inicial y tarjetas de `#ahora` | **Falla** la fecha de término (error de código que la atrasa) y el "pico según el modelo" no aporta información; las cifras de largo plazo **pasan**. |
| 6 | Código, método y comparación con el ONI | **Pasa con reservas**: el motor es correcto y reproducible; hay un error en `app.js`, un problema de convención de redondeo y un "récord" de 2026 que depende del producto de datos. |

### Fallos reales, por gravedad

1. **`#ahora`, "Terminaría hacia": sesgo de código.** `eventos()` exige 5 meses sobre 0.5 °C también al evento abierto. En 19-23 % de los futuros el Niño de 2026 se apaga antes de mayo de 2027, `enCurso()` no lo encuentra y lo descarta. Resultado: la fecha más temprana posible es mayo y la mediana se corre un mes. En la retroprueba (13 Niños de 1957-2024), el intervalo 10-90 que muestra la página contiene el término real solo 2 de 13 veces (esperado: ~10). Sin el filtro, 13 de 13.
2. **El modelo no tiene bloqueo estacional.** Solo 31 % de sus picos caen en noviembre-enero frente a 82 % observado (p < 0.001), y la varianza de noviembre es 0.78 °C frente a 1.02 °C observada. Consecuencias: (a) las fechas de término salen demasiado dispersas (hasta diciembre de 2027, cuando los Niños reales terminan entre febrero y julio); (b) la cola de noviembre es demasiado delgada, así que "Tan fuerte como 2026: uno cada N años" está probablemente inflado.
3. **"Si la tendencia sigue" arranca en +25 % de variabilidad en 2027** (k = 1.38, el nivel de la prueba de estrés), no en el +9 % observado hoy. Además, la pendiente que prolonga no se distingue del azar del propio modelo (p = 0.06 unilateral) y cambia de 0.7 a 4.0 milésimas de °C por año según el año de arranque de la recta.
4. **El conteo depende de la convención.** Con el ONI oficial de la NOAA (redondeado a 0.1 °C, como lo publica), 1950-2026 tiene 11 fuertes+ y 5 muy fuertes; con el catálogo de la página, 8 y 4. Eso es "cada 7.0 y 15.4 años" frente a "cada 9.6 y 19.2". Tres picos de la página están en 1.48-1.49 °C.
5. **El "récord" de 2026 depende del producto.** El índice propio llega a +3.14 °C en octubre-noviembre (OISST empalmado a HadISST). El ONI oficial (ERSSTv5) va en +2.46 en ASO, por debajo del +2.6 de 2015-16. Para el mismo trimestre ASO, el índice propio da 2.65: 0.19 °C más que el ONI.

### Intervalos que la página debería mostrar

| Cifra de la página | Valor | IC 95 % recomendado | Fuente del intervalo |
|---|---|---|---|
| Niño fuerte+ desde 1950 | cada 9.6 años (8 en 76.9 años) | **5 a 22 años** | Poisson exacto; cuasi-Poisson con la dispersión del modelo: 5.6-18 |
| Niño muy fuerte desde 1950 | cada 19 años (4 en 76.9 años) | **8 a 70 años** | Poisson exacto 7.5-71; cuasi-Poisson 8-62 |
| Mismas cifras con el ONI oficial | cada 7.0 y 15.4 años | — | mostrar como sensibilidad, no como intervalo |
| Modelo, fuerte+ (k = 1) | cada 10 años | 6.3-25 años en 76 años | dispersión entre 4000 ventanas de 76 años |
| Modelo, muy fuerte (k = 1) | cada 25 años | 13-150 años en 76 años | ídem; 4 % de las ventanas no tiene ninguno |
| Probabilidades de futuros (N = 400) | p. ej. 52 % | ± 4-5 puntos (2 sd) | error Monte Carlo entre réplicas de 400 corridas |
| "Muy fuerte cada" en futuros (N = 400) | p. ej. 25 años | ± 1.2 años (2 sd) | ídem |
| Término del Niño 2026 | "julio 2027 (mayo-noviembre)" | **junio 2027 (abril-noviembre)** con el filtro corregido; los análogos reales 1982-83, 1997-98 y 2015-16 terminaron en mayo-julio | prueba 5 |

## 1. Incertidumbre muestral (1950-2025)

Conteo observado con el catálogo de la página.

| Categoría | Conteo | n | Cada (años) | IC 90 % | IC 95 % |
|---|---|---|---|---|---|
| fuerte+ | cerrados 1950-2025 | 7 | 10.9 | 5.8-23.1 | 5.3-27.0 |
| fuerte+ | con 2026 (lo que muestra la página) | 8 | 9.6 | 5.3-19.3 | 4.9-22.3 |
| muy fuerte | cerrados 1950-2025 | 3 | 25.3 | 9.8-92.9 | 8.7-122.8 |
| muy fuerte | con 2026 | 4 | 19.2 | 8.4-56.3 | 7.5-70.6 |

El modelo calibrado conoce su verdad (fuerte+ cada 10.0; muy fuerte cada 25.0). En 4000 ventanas de 76 años, lo que un observador mediría:

| Categoría | Media por ventana | Fano (var/media) | Cuenta 95 % | "Cada N" 95 % | P(0 eventos) |
|---|---|---|---|---|---|
| fuerte+ | 7.6 | 0.64 | 3-12 | 6.3-25.3 | 0 |
| muy fuerte | 3.0 | 0.86 | 0-6 | 12.7-152 | 3.8 % |

- El oscilador espacia los fuertes más regularmente que un Poisson (Fano < 1). El IC de Poisson es algo conservador; el cuasi-Poisson da fuerte+ 5.6-18 y muy fuerte 8.0-62 años (con 2026).
- **Fragilidad del umbral**: bajar el corte de 1.50 a 1.45 pasa de 7 a 10 fuertes (cada 7.6 años). Picos de frontera: 1958 (1.48), 1987-88 (1.49), 1991-92 (1.49), 1972-73 y 2023-24 (1.88, a 0.12 del corte de muy fuerte).
- Esperas observadas entre fuertes+ 1870-2025 (n = 11): media 13.3, mediana 10.2, mínimo 5.8, máximo 34.9 años; IC 95 % bootstrap de la media 8.5-19.3.

**Veredicto: pasa con reservas.** "Cada 9.6" y "cada 19" son aritmética correcta, pero con 8 y 4 eventos el IC 95 % abarca un factor 4 a 9. La página debe mostrar el intervalo junto al número o decir "entre 5 y 20 años" y "entre 8 y 70 años".

## 2. Lo que no se usó para calibrar

Se calibraron 7 blancos (sd, asimetría, autocorrelación a 12 meses y 4 tasas). Todo lo demás es fuera de muestra.

### 2.1 Espectro y autocorrelación

| Estadístico | Observado | Modelo mediana | Modelo 95 % | Rango |
|---|---|---|---|---|
| fracción de varianza 2-7 años | 0.68 | 0.76 | 0.66-0.82 | 0.05 |
| fracción > 7 años | 0.12 | 0.06 | 0.02-0.12 | 0.97 |
| fracción < 2 años | 0.20 | 0.18 | 0.13-0.25 | 0.69 |
| periodo del pico | 4.8 años | 4.2 | 3.0-5.9 | 0.78 |
| autocorrelación a 18 meses | −0.22 | −0.37 | −0.49 a −0.24 | **0.99** |
| autocorrelación a 24 meses | −0.27 | −0.40 | −0.55 a −0.22 | 0.93 |

El pico de 2-7 años está bien ubicado, pero el modelo es **demasiado regular**: concentra más varianza en la banda ENSO, le falta variabilidad decenal y su autocorrelación a 18 meses es más negativa que la real. 81 % de las frecuencias (periodos de 0.5 a 20 años) caen en la banda 95 % del modelo; se esperaba ~95 %. Las que fallan están en 11-19 años y bajo 1.5 años.

### 2.2 Esperas entre fuertes+ (KS contra 10⁶ años simulados; valor p por Monte Carlo con ventanas del mismo largo)

| Periodo | n esperas | Media | Mediana | Mínimo | KS D | p (MC) | Rango del mínimo |
|---|---|---|---|---|---|---|---|
| 1870-2025 | 11 | 13.3 | 10.2 | 5.8 | 0.38 | **0.034** | 0.993 |
| 1950-2025 | 6 | 9.7 | 9.1 | 6.0 | 0.40 | 0.19 | 0.93 |
| modelo | — | 10.0 | 7.5 | — | — | — | — |

El modelo pone 31 % de las esperas por debajo de 5 años (un proceso sin memoria con la misma media pondría 39 %). Entre 1870 y 2025 no hubo **ninguna** espera menor de 5.8 años; el modelo produce un mínimo tan alto en menos del 1 % de sus ventanas de 156 años. Con 2026 aparece la primera espera corta (2023 → 2026: 2.9 años) y el contraste se suaviza, pero esta es exactamente la cantidad que alimenta "golpe sobre golpe". **Reserva importante para el paper**: las probabilidades de doble golpe pueden estar sobrestimadas.

### 2.3 Duración, mes del pico, La Niña

| Estadístico | Observado | Modelo mediana | Modelo 95 % | Rango |
|---|---|---|---|---|
| Niño: duración media (meses) | 9.1 | 10.4 | 8.5-13.0 | 0.10 |
| Niño fuerte+: duración media | 12.4 | 13.1 | 10-17 | 0.33 |
| Niña: duración media | 12.2 | 11.5 | 9.3-14.1 | 0.68 |
| Niña: duración máxima | 31 | 22 | 17-31 | 0.97 |
| La Niña ≤ −1.5 por siglo | 9.2 | 5.3 | 1.3-10.5 | 0.94 |
| La Niña ≤ −2.0 por siglo | 2.6 | 0.7 | 0-2.6 | 0.95 |

Mes del pico (% de eventos):

| Serie | ene | feb | mar | abr | may | jun | jul | ago | sep | oct | nov | dic |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| obs 1950-2025 | 23 | 0 | 0 | 0 | 0 | 0 | 0 | 5 | 9 | 5 | 36 | 23 |
| modelo | 12 | 13 | 12 | 10 | 7 | 6 | 5 | 5 | 5 | 6 | 8 | 11 |

- Picos en noviembre-enero: modelo 31 %; observado 18 de 22 (82 %, binomial p < 0.001); 1870-2025, 29 de 37; fuertes+, 11 de 12.
- Desviación estándar por mes: observado de 0.52 (mayo) a 1.04 (diciembre), razón 2.0; modelo de 0.66 a 0.87, razón 1.31, y su rango 95 % (1.15-1.63) no contiene la observada.
- Experimento: mover la fase del crecimiento (de diciembre a setiembre) o triplicar `c` solo lleva los picos en noviembre-enero al 62 %, y triplicar `c` cambia las tasas de eventos (fuerte+ de 10 a 7.4 años). La estructura `a + c·cos(...)` en un solo término no alcanza: hace falta estacionalidad también en el ruido o en el amortiguamiento.

### 2.4 ¿1870-1949 es una ventana plausible del modelo?

| Estadístico | 1950-2025 (calibración) | 1870-1949 | 1870-1909 | 1910-1949 |
|---|---|---|---|---|
| sd | 0.79 (rango 0.65) | 0.68 (0.07) | 0.76 (0.45) | **0.60 (0.02)** |
| asimetría | 0.40 (0.63) | 0.53 (0.87) | 0.72 (0.95) | 0.18 (0.24) |
| ac12 | −0.09 (0.54) | **+0.08 (0.997)** | **+0.09 (0.98)** | 0.01 (0.88) |
| fuerte+ por siglo | 9.2 (0.40) | 6.3 (0.09) | 10 (0.50) | 2.5 (0.026) |
| muy fuerte por siglo | 3.9 (0.52) | 2.5 (0.26) | 5 (0.65) | 0 (0.09) |

1910-1949 es demasiado tranquilo para el modelo y la autocorrelación anual de 1870-1949 es positiva cuando el modelo la quiere negativa. Puede ser no estacionariedad real o la calidad de HadISST antes de 1950 (pocas mediciones). No se puede distinguir con estos datos.

El aumento de la sd en ventanas de 30 años (de 0.56 en la ventana de 1920 a 0.84 en la de los últimos 30 años; razón máx/mín 1.59) queda **dentro** del rango del modelo estacionario (1.29-1.96; rango 0.63). La frase de la página "lo observado todavía cabe en ese rango" está bien sostenida.

**Veredicto: pasa con reservas** (frecuencias, duración, La Niña, espectro grueso); **falla** el ciclo estacional. Para la página basta decirlo; para el paper es la objeción principal de un revisor.

## 3. Sensibilidad

### 3.1 Ventana de la climatología

| Climatología | sd | ≥1.5 (1950-2025) | ≥2.0 (1950-2025) | ≥1.5 (1870-2025) | ≥2.0 (1870-2025) | Último trimestre 2026 |
|---|---|---|---|---|---|---|
| 21 años | 0.80 | 8 | 3 | 13 | 5 | 3.13 |
| **31 años (página)** | 0.79 | 7 | 3 | 12 | 5 | 3.14 |
| 41 años | 0.81 | 9 | 4 | 14 | 6 | 3.14 |
| 51 años | 0.80 | 8 | 3 | 13 | 5 | 3.14 |
| fija 1981-2010 (sin re-anclar) | 0.80 | 8 | 3 | 12 | 4 | 3.25 |

La ventana de 31 años da el **menor** número de fuertes 1950-2025 (7) de las cinco opciones; las otras dan 8 o 9. "Cada 9.6" es la cifra más conservadora del abanico; con 41 años sería "cada 7.7" (con 2026). No hay elección que la haga mucho más rara.

### 3.2 Umbrales y regla de evento (10⁶ años del modelo)

- Fuerte+ cada: 8.7 años con corte 1.4; 10.0 con 1.5; 11.7 con 1.6. Muy fuerte cada: 20.2 con 1.9; 24.7 con 2.0; 30.9 con 2.1. Un error de ±0.1 °C en el índice mueve "cada N" un 15-25 %.
- Regla de 4, 5 o 6 meses y umbral de evento 0.4-0.6: no cambian fuertes ni muy fuertes (sí el total de Niños: 26.5, 23.3, 20.6 por siglo).

### 3.3 Subpasos del integrador

| Subpasos | sd | Fuerte+ cada | Muy fuerte cada |
|---|---|---|---|
| 1 | 0.82 | 8.7 | 19.7 |
| 2 | 0.79 | 9.5 | 22.9 |
| **4 (usado)** | 0.77 | 9.9 | 24.3 |
| 8 | 0.76 | 10.2 | 25.5 |
| 16 | 0.76 | 10.3 | 26.2 |

Con 4 subpasos el esquema de Euler-Maruyama aún no converge (muy fuerte: −7 % frente a 16 subpasos). No afecta a la página porque Python y JS usan el mismo esquema y la calibración absorbe el sesgo, pero los parámetros publicados son específicos de `sub = 4`: no se pueden reportar como "parámetros físicos" del oscilador en el paper sin recalibrar con más subpasos.

### 3.4 Semilla, periodo de calibración, identificabilidad

Ruido Monte Carlo del costo con los parámetros publicados: 2.29 con la semilla de calibración (7) y 2.14-2.49 con otras 12 semillas; con 100 000 años, 2.21. **No hay sobreajuste a la semilla** (la versión anterior del script decía lo contrario sin que sus números lo sostuvieran; corregido).

Recalibraciones completas (Nelder-Mead como `calibrar.py`; 34 en paralelo, 3.5 min). "Costo indep." = costo con 100 000 años y semillas nuevas; "en 95 %" = cuántos de los 7 blancos caen dentro del 95 % de ventanas de 76 años del conjunto recalibrado.

| Calibración | Costo indep. | En 95 % | Fuerte+ cada | Muy fuerte cada | Esperas < 5 años | P(doble en 20 años) | k para ×2 |
|---|---|---|---|---|---|---|---|
| publicado | 2.22 | 7 | 10.0 | 24.4 | 32 % | 0.36 | 1.27 |
| reproducción (mismo arranque y semilla) | 2.21 | 7 | 9.9 | 24.2 | 32 % | 0.37 | 1.27 |
| semillas 1-5 | 2.10-2.38 | 7 | 9.8-10.2 | 23.6-25.1 | 32-33 % | 0.35-0.38 | 1.26-1.27 |
| blancos sin redondeo (1977 débil) | 2.70 | 7 | 10.0 | 24.4 | 32 % | 0.36 | 1.27 |
| ONI oficial 1950-2025 | 2.54 | 7 | 9.5 | 22.8 | 34 % | 0.40 | 1.27 |
| sin re-anclar (base fija) | 2.30 | 7 | 9.7 | 23.3 | 32 % | 0.37 | 1.27 |
| climatología 21 años | 1.16 | 7 | 9.5 | 23.5 | 33 % | 0.39 | 1.26 |
| climatología 41 años | 1.76 | 7 | 8.7 | **18.8** | 35 % | 0.44 | 1.34 |
| **periodo 1980-2025** | 1.98 | 7 | **8.3** | **15.4** | 37 % | **0.47** | **1.45** |
| **periodo 1870-2025** | 0.83 | 7 | **12.2** | **29.4** | 24 % | **0.24** | 1.25 |
| **periodo 1870-1949** | 0.42 | 7 | **15.0** | **38.2** | 16 % | **0.14** | 1.23 |
| estructura sin término cúbico (d = 0) | 4.66 | 6 | 11.3 | 23.7 | 39 % | 0.37 | 1.23 |
| estructura sin ruido multiplicativo (b = 0) | 15.9 | 6 | 9.5 | 35.3 | 33 % | 0.39 | 1.20 |
| estructura sin ciclo estacional (c = 0) | 2.09 | 7 | 9.9 | 24.5 | 33 % | 0.37 | 1.26 |
| estructura r = 0 | 2.43 | 7 | 10.3 | 23.3 | 32 % | 0.35 | 1.26 |

Identificabilidad. De 16 arranques aleatorios más las semillas, 17 conjuntos son "igual de buenos" (los 7 blancos dentro del 95 % muestral y costo independiente ≤ publicado + 2):

| Parámetro | Mín | Máx | Amplitud / valor publicado |
|---|---|---|---|
| a | −0.069 | +0.016 | 3.8 |
| c | 0.030 | 0.153 | 1.7 |
| w | 0.100 | 0.147 | 0.4 |
| r | 0.008 | 0.124 | 4.5 |
| d | 0.003 | 0.037 | 1.6 |
| s | 0.257 | 0.362 | 0.4 |
| b | 0.311 | 0.585 | 0.5 |

Pero las cifras que muestra la página casi no se mueven entre ellos: fuerte+ cada 9.2-10.5 años; muy fuerte cada 23-26; esperas < 5 años 29-35 %; P(doble golpe en 20 años) 0.33-0.41; k para ×2 1.23-1.29; con ×2, P(doble en 20 años) 0.63-0.69.

Lectura:

- **Los parámetros no están identificados** (a, c, d y r varían más que su propio valor); **las predicciones sí**. Para el paper: no interpretar físicamente a, c, d, r; reportar las predicciones con su abanico.
- **Sin ciclo estacional (c = 0) el ajuste es igual de bueno**: los 7 blancos no contienen información estacional. Es la razón de fondo del fallo de §2.3; hay que agregar blancos estacionales.
- `b` sí es necesario (sin él, costo 15.9 y muy fuerte cada 35 años): la asimetría manda.
- **El periodo de calibración es la mayor fuente de incertidumbre**, mayor que la semilla, la climatología o la estructura: muy fuerte cada 15 (1980-2025), 24 (1950-2025), 29 (1870-2025) o 38 años (1870-1949). La línea de base "promedio 1950-2025" es una elección, y la página la presenta como el clima histórico.

**Veredicto prueba 3: pasa con reservas.** El resultado es robusto a semilla, climatología, umbral de evento, estructura y redondeo; es sensible al periodo de calibración (factor 2.5 en muy fuertes) y al corte de categoría (±0.1 °C = ±15-25 %). Los subpasos sesgan un 7 % de forma consistente entre Python y JS.

## 4. Escenarios

### 4.1 Mismo "×2 de muy fuertes" con distintos mecanismos

Las escalas publicadas se verifican con semilla independiente: k = 1.1314 da ×1.49 y k = 1.2642 da ×2.00.

| Mecanismo (meta ×2 muy fuertes) | Valor | sd | Asimetría | Fuerte+ cada | Niña ≤ −1.5 /siglo | Esperas < 5 años | Golpe < 2050 (página) | Tiempo reconstruyendo |
|---|---|---|---|---|---|---|---|---|
| línea de base | — | 0.77 | 0.36 | 10.1 | 5.3 | 31 % | 52 % | 48 % |
| **ruido s × k (página)** | 1.27 | 0.90 | 0.43 | 6.7 | 10.1 | 46 % | 76 % | 65 % |
| crecimiento a + Δ | +0.044 | 0.97 | 0.28 | 6.8 | 11.2 | 47 % | 80 % | 67 % |
| ruido multiplicativo b × k | 2.42 | 0.82 | 0.91 | 7.7 | 5.4 | 41 % | 65 % | 57 % |
| ciclo estacional c × k | 3.43 | 0.88 | 0.31 | 6.8 | 12.4 | 46 % | 77 % | 65 % |
| saturación d ÷ k | 7.9 | 1.03 | 0.42 | 7.5 | 9.9 | 45 % | 78 % | 62 % |
| acoplamiento w × k | no alcanza ×1.5 en w ×2.5 | | | | | | | |
| amortiguamiento r ÷ k | no alcanza en r ÷ 30 | | | | | | | |

- El titular ("muy fuertes ×2") es el mismo por construcción; las cifras derivadas no: "golpe sobre golpe antes de 2050" va de 65 % a 80 % y "fuerte+ cada" de 6.7 a 7.7 años según el mecanismo. Escalar el ruido queda en el medio del abanico, lo cual es una elección razonable y neutral.
- Subir el acoplamiento `w` (el mecanismo de "más acoplamiento océano-atmósfera" de la literatura) **no** produce más muy fuertes en este modelo: acelera la oscilación sin amplificarla. Esto debe decirse en el paper; no es lo mismo que "más acoplamiento de Bjerknes", que aquí corresponde a `a`.
- Subir `b` duplica la asimetría (0.91 frente a 0.40 observada): es el único mecanismo que deja de parecerse al Pacífico real.

**Veredicto: pasa con reservas.** Escalar el ruido es defendible como "qué pasaría si". La página debería decir que el número de dobles golpes depende ±8 puntos del mecanismo supuesto.

### 4.2 "Si la tendencia sigue" (`TEND` en `app.js`)

Réplica exacta en Python (recta de MCO a las 68 ventanas de 30 años con centro desde 1945; pendiente +4.04 milésimas de °C/año; k = 1 + (sd/0.768 − 1)/0.65).

| Año | sd de la recta | vs sd0 | k(t) |
|---|---|---|---|
| 2011 (último centro) | 0.89 | +16 % | 1.25 |
| 2027 | 0.96 | **+25 %** | **1.38** |
| 2046 | 1.03 | +35 % | 1.53 |
| 2100 | 1.25 | +63 % | 1.97 |

Problemas:

1. **Salto inicial.** La sd observada en los últimos 30 años es 0.84 (+9 %). La recta no pasa por ahí: en 2027 ya vale +25 %, el nivel de la "Prueba de estrés". El escenario no "sigue" la tendencia: arranca por encima de ella.
2. **La pendiente no es distinguible del azar.** Con el modelo estacionario como hipótesis nula (4000 tramos de 96 años, mismo cálculo de ventanas solapadas), una pendiente ≥ +4.04 aparece el 6 % de las veces (bilateral 12 %). El error estándar de MCO no sirve aquí porque las ventanas se solapan.
3. **Depende del año de arranque.** Recta desde 1900: +2.1 (k₂₁₀₀ = 1.51); desde 1930: +4.0; desde 1945: +4.0; desde 1960: +2.8; desde 1975: +0.7 (k₂₁₀₀ = 1.27). Se eligió el arranque que maximiza la pendiente junto con 1930.
4. **La conversión sd → k no es lineal.** Δsd/Δk vale 0.71 cerca de k = 1 y 0.55 en k = 2. Con k(2100) = 1.97 el modelo produce sd +55 %, no el +63 % que dice la nota.
5. **Magnitud.** +35 % en 2046 y +63 % en 2100 están muy por encima del rango de la literatura (+10 a 15 % en el siglo, sin consenso; ver `docs/ciencia.md`).

Cifras que produce (8000 futuros desde el estado de 2026):

| Escenario | Fuerte+ cada | Muy fuerte cada | Muy fuerte < 2047 | Golpe < 2050 | Golpe < 2100 | Tiempo reconstruyendo |
|---|---|---|---|---|---|---|
| Menos variable (k = 0.88) | 13.7 | 42.9 | 37 % | 38 % | 71 % | 39 % |
| Promedio 1950-2025 (k = 1) | 10.2 | 25.3 | 55 % | 52 % | 88 % | 48 % |
| Últimas décadas (k = 1.13) | 8.1 | 17.0 | 70 % | 65 % | 96 % | 57 % |
| Si sigue subiendo (k = 1.26) | 6.9 | 12.7 | 82 % | 75 % | 99 % | 65 % |
| **Si la tendencia sigue, k(t)** | 5.0 | 7.4 | 92 % | 87 % | 100 % | 78 % |

**Veredicto: falla** tal como está. Para que sea defendible como "qué pasaría si": (a) anclar la recta en el valor observado de hoy (0.84) y prolongar solo la pendiente; (b) mostrar el abanico de pendientes (0.7 a 4.0) o usar la mediana; (c) decir en la nota que la pendiente no es estadísticamente distinguible del azar; (d) corregir el +63 % (el modelo da +55 %). Otra opción honesta: retirarlo y dejar "Si sigue subiendo (+17 %)" como cota alta.

## 5. Condición inicial y `#ahora`

### 5.1 Qué tan extremo es el arranque

- T observada en noviembre de 2026: +3.14 °C (trimestre provisional de dos meses, OISST).
- En 400 000 noviembres del modelo estacionario, P(T ≥ 3.14) = 0.065 %: **uno cada ~1500 años**. Entre los noviembres con T ≥ 1.8, 2.7 % (la página dice 3 % "de sus Niños fuertes"; correcto, pero esconde que es un evento de 1 en 1500 años para el modelo). Con k = 1.13: 1 en ~520 años.
- La varianza de noviembre del modelo (0.78 °C) es 24 % menor que la observada (1.02 °C), consecuencia directa de la falta de bloqueo estacional. El modelo ve 2026 como mucho más raro de lo que probablemente es.
- El `h` inicial de la página (media −0.61, sd 0.71) coincide con el de los estados del modelo con T a ±0.15 (KS p = 0.95): la regresión de `estado_inicial.py` está bien hecha.

### 5.2 Lo que muestra la página (20 000 futuros, k = 1 salvo indicación)

| Arranque | Futuros descartados | Pico p10/p50/p90 | P(el pico sube) | Término como la página (p10/p50/p90) | Término sin descartar |
|---|---|---|---|---|---|
| página, k = 1 | 18.7 % | 3.14 / 3.14 / 3.51 | 22 % | may / jul / nov 2027 | abr / jun / nov 2027 |
| página, k = 1.13 (escenario por defecto) | 23.1 % | 3.14 / 3.14 / 3.64 | 27 % | may / jul / dic 2027 | mar / jun / nov 2027 |
| h = 0 | 10.5 % | 3.14 / 3.14 / 3.55 | 24 % | may / jul / dic 2027 | abr / jul / dic 2027 |
| h en el cuartil bajo | 23.3 % | 3.14 / 3.14 / 3.47 | 20 % | may / jun / oct 2027 | abr / jun / set 2027 |
| h en el cuartil alto | 11.9 % | 3.14 / 3.14 / 3.54 | 23 % | may / jul / dic 2027 | abr / jul / dic 2027 |
| T = 2.46 (ONI ASO) | 23.1 % | 2.46 / 2.46 / 3.11 | 40 % | may / jul / dic 2027 | mar / jun / nov 2027 |

- **Pico según el modelo.** El p10 y la mediana son exactamente el valor observado: el modelo apaga el evento desde el primer mes (el término cúbico `d·T³` domina a +3 °C). La tarjeta solo dice "ya tocó techo, con 1 en 5 de subir algo más". No es un pronóstico de pico y no debe presentarse como tal.
- **Término.** Error de código descrito en §0. Corregido, la página debería decir "hacia junio de 2027 (entre abril y noviembre)".
- Lo no observado (`h`) mueve el p90 del término entre setiembre y diciembre de 2027; el pico casi no cambia.

### 5.3 Retroprueba (arrancar en noviembre de cada Niño ≥ 1.0 de 1950-2025)

| Evento | T nov | Fin observado | Página: fin 10-90 | Sin filtro: fin 10-90 | Mediana sin filtro |
|---|---|---|---|---|---|
| 1957-58 | 1.34 | may 1958 | may 1958 – feb 1959 | feb – dic 1958 | may 1958 |
| 1963-64 | 0.97 | mar 1964 | may 1964 – abr 1965 | dic 1963 – dic 1964 | abr 1964 |
| 1965-66 | 1.70 | may 1966 | may 1966 – feb 1967 | feb – dic 1966 | jun 1966 |
| 1972-73 | 1.83 | abr 1973 | may 1973 – ene 1974 | mar – dic 1973 | jun 1973 |
| 1982-83 | 2.01 | jul 1983 | may 1983 – ene 1984 | mar – dic 1983 | jun 1983 |
| 1987-88 | 1.29 | feb 1988 | may 1988 – feb 1989 | ene – dic 1988 | may 1988 |
| 1991-92 | 1.00 | jul 1992 | may 1992 – abr 1993 | dic 1991 – dic 1992 | abr 1992 |
| 1994-95 | 1.07 | abr 1995 | may 1995 – mar 1996 | ene – dic 1995 | may 1995 |
| 1997-98 | 2.44 | may 1998 | may – dic 1998 | mar – nov 1998 | jun 1998 |
| 2002-03 | 1.37 | mar 2003 | may 2003 – mar 2004 | feb 2003 – ene 2004 | jun 2003 |
| 2009-10 | 1.43 | may 2010 | may 2010 – feb 2011 | feb – dic 2010 | jun 2010 |
| 2015-16 | 2.43 | may 2016 | may – dic 2016 | mar – nov 2016 | jun 2016 |
| 2023-24 | 1.87 | may 2024 | may 2024 – feb 2025 | mar – dic 2024 | jun 2024 |

Cobertura del intervalo 10-90 (esperado 80 %): **como la página, 2 de 13**; sin el filtro, 13 de 13 (demasiado ancho: el modelo no sabe que los Niños mueren en otoño austral). El término real fue en febrero-julio en los 13 casos; para los tres análogos de 2026 (1982-83, 1997-98, 2015-16), mayo-julio. Rango medio del término real dentro de la distribución sin filtro: 0.35 (el modelo lo atrasa ~1 mes).

El pico final quedó dentro del intervalo 10-90 en 12 de 13 casos, pero es trivial: el p10 es siempre el pico ya observado.

### 5.4 Cifras de largo plazo

| Arranque | Fuertes+ 2027-2046 (media) | Muy fuerte < 2047 | Fuerte+ cada | Golpe < 2050 | Golpe < 2100 |
|---|---|---|---|---|---|
| página (desde 2026) | 1.81 | 55 % | 10.2 | 52 % | 87 % |
| noviembre cualquiera | 1.94 | 58 % | 10.0 | 43 % | 85 % |
| desde cero | 1.91 | 56 % | 10.1 | 42 % | 85 % |

- Arrancar desde 2026 casi anula un fuerte nuevo en 2027-2029 (0.1, 0.3, 2.9 % por año frente a ~10 %) y lo concentra en 2030-2031 (14 % por año): es la descarga y recarga del oscilador. Es física plausible y está bien que la página la herede.
- "Golpe sobre golpe antes de 2050" (52 %) incluye 2026 como primer golpe solo cuando el evento abierto se detecta. Contando 2026 siempre: 55 %; solo entre eventos nuevos: 40 %. La página debería decir cuál de las dos cosas mide.
- Error Monte Carlo de N = 400 (sd entre 50 réplicas): probabilidades ±2.2 puntos, "muy fuerte cada" ±0.6 años, "fuerte+ cada" ±0.1 años. Suficiente para la página; para el paper, usar ≥ 10 000.

### 5.5 Cola: "Tan fuerte como 2026 (+3 °C): uno cada N años"

| k | Picos ≥ 3.0 en 10⁵ años | Uno cada | sd de noviembre |
|---|---|---|---|
| 1 | 240 | 417 años | 0.78 |
| 1.13 | 613 | 163 años | 0.86 |
| 1.26 | 1183 | 85 años | 0.93 |
| 1.4 | 1935 | 52 años | 0.99 |

Observado: un pico ≥ 3.0 en 157 años (2026, y solo con OISST; ninguno con el ONI) → IC 95 % de 28 a 6200 años. Los datos no permiten contrastar la cola; el modelo la tiene más delgada que la realidad en noviembre (§5.1). **La tarjeta debería ir acompañada de "el modelo probablemente subestima estos extremos".**

**Veredicto prueba 5: falla** la fecha de término (código) y el pico no aporta información; **pasan** las cifras de largo plazo.

## 6. Código, método y ONI oficial

### 6.1 Reproducibilidad

- `sim()` del validador = `calibrar.simular` bit a bit; el detector vectorizado reproduce los 37 eventos cerrados de `observado.json`.
- `modelo.js` (40 000 años) frente a Python: sd 0.764 frente a 0.772, eventos por siglo [23.1, 18.8, 9.9, 3.9] frente a [23.4, 18.8, 10.0, 4.1]. Paridad correcta.
- `calibrar.py` arranca cada siglo en T = h = 0 sin calentamiento: efecto despreciable (tasas iguales a 0.1 por siglo).

### 6.2 Errores encontrados

| Gravedad | Dónde | Problema | Efecto | Arreglo |
|---|---|---|---|---|
| Alta | `app.js` `enCurso()` y `recuperacion()`, vía `modelo.js` `eventos()` | El evento abierto también exige ≥ 5 meses; 19-23 % de los futuros lo pierden | Término atrasado; cobertura 2 de 13 en retroprueba; "golpe < 2050" pierde el golpe de 2026 en ~1 de cada 5 futuros | No aplicar `minMeses` cuando `i === 0` (el evento ya cumplió 7 meses en la observación) |
| Alta | `app.js` `TEND` | Recta no anclada al presente; pendiente no significativa; conversión lineal | Escenario que arranca en +25 % | §4.2 |
| Media | `observado.py` | Umbrales aplicados a valores con 2 decimales; la NOAA redondea a 0.1 | 1987-88 y 1991-92 (1.49) quedan como moderados; con el ONI son fuertes | Decidir y documentar la convención; mostrar la cifra con el ONI como sensibilidad |
| Media | `calibrar.py` | Cuenta los eventos con el pico **redondeado** de `observado.json`: 1977-78 (0.995) entra como ≥ 1.0 | Blanco de "moderados+" 14 en vez de 13 (18.4 frente a 17.1 por siglo) | Usar el pico sin redondear |
| Media | `observado.py` `extender()` | Empalme HadISST + OISST corrigiendo solo la media de 24 meses | En jul-set de 2026 OISST supera a HadISST en 0.13-0.21 °C; históricamente, con anomalías ≥ 1.5, HadISST supera a OISST en 0.12. El signo del error del empalme no es estable: ±0.2 °C en el "hoy" | Declarar ±0.2 °C en `#ahora` o esperar HadISST |
| Baja | `observado.py` | Bordes de la climatología móvil: los últimos 15 años usan una ventana fija | Emulación en tiempo real: sesgo medio +0.04 °C, sd 0.10; 3 de 11 eventos cambian de categoría (1972-73 habría sido "muy fuerte") | Avisar que 2015, 2023 y 2026 pueden reclasificarse |
| Baja | `app.js` `seccionHoy()` | "3 % de sus Niños fuertes" | Correcto, pero sugiere más frecuencia de la real (1 en 1500 noviembres) | Reformular |
| Baja | `app.js` `fechaL()` | Redondear el mes puede dar 12 → "enero" del mismo año | No ocurre con las fechas actuales (múltiplos de 1/12) | `Math.floor` con tolerancia |
| Nota | `etl/validacion.py` (versión anterior) | Leía HadISST sin la extensión de NOAA CPC y suponía arranque en octubre | Prueba 5 desfasada | Corregido en esta versión |

### 6.3 Catálogo propio frente al ONI oficial (1950-2026)

Serie: correlación 0.991, diferencia media −0.02 °C, RMS 0.11, máxima 0.51; pendiente 1.00 (no hay amortiguamiento de extremos). La Niña: ONI [21, 14, 7, 1] frente a propio [20, 14, 7, 2] para ≤ −0.5/−1.0/−1.5/−2.0.

Discrepancias evento a evento (El Niño; ONI con su regla oficial, redondeado a 0.1):

| Pico | ONI | Categoría ONI | Propio | Categoría propia | Nota |
|---|---|---|---|---|---|
| 1951-52 | 1.0 | moderado | 0.98 | débil | cambia |
| 1953-54 | 0.8 | débil | — | — | falta en el propio |
| 1957-58 | 1.7 | fuerte | 1.48 | moderado | cambia (−0.22) |
| 1968-69 | 1.0 | moderado | 0.90 | débil | cambia |
| 1977-78 | 0.8 | débil | 0.995 | débil | +0.20 |
| 1979-80 | 0.6 | débil | — | — | falta en el propio |
| 1987-88 | 1.5 | fuerte | 1.49 | moderado | cambia (redondeo) |
| 1991-92 | 1.5 | fuerte | 1.49 | moderado | cambia (redondeo) |
| 2018-19 | 1.0 | moderado | 0.89 | débil | cambia |
| 2023-24 | 2.0 | muy fuerte | 1.88 | fuerte | cambia (−0.12) |
| 2026 (en curso) | 2.46 (ASO) | muy fuerte | 3.14 (oct-nov) | muy fuerte | +0.64; mismo trimestre ASO: 2.65 frente a 2.46 |

Conteos 1950-2026 (≥ 0.5 / 1.0 / 1.5 / 2.0): ONI redondeado [25, 17, 11, 5]; ONI sin redondear [23, 15, 10, 4]; catálogo propio [23, 14, 8, 4].

### 6.4 El "hoy" de 2026

| Producto | Trimestre | Valor |
|---|---|---|
| ONI oficial (ERSSTv5) | ASO 2026 | 2.46 |
| Índice propio (HadISST + OISST, clim. móvil) | ASO 2026 | 2.65 |
| Índice propio | oct-nov (provisional, 2 meses) | 3.14 |
| Récord ONI previo | OND/NDJ 2015-16 | 2.6 |

"Es el valor más alto de los 156 años de este registro" es cierto **en este registro**, no en el oficial a la fecha. Además, desde el 1-feb-2026 la NOAA monitorea con el índice relativo (RONI), que resta el calentamiento tropical medio y da valores menores. La página debería decir "en el índice de esta página; el ONI oficial aún no lo confirma".

**Veredicto: pasa con reservas.**

## 7. Qué cambiar antes de enviar a revisión por pares

1. Corregir el filtro de 5 meses del evento abierto en `app.js` y volver a publicar las tarjetas de `#ahora`.
2. Mostrar los IC 95 % de las tasas observadas (5-22 y 8-70 años) y la cifra con el ONI oficial como sensibilidad.
3. Rehacer o retirar "Si la tendencia sigue" (§4.2).
4. Agregar estacionalidad al ruido o al amortiguamiento y recalibrar con el bloqueo estacional como blanco (picos en noviembre-enero y sd por mes). Es la objeción principal: afecta a la fecha de término, a la cola de noviembre y quizá a las esperas cortas.
5. Incertidumbre de parámetros: reportar el abanico de recalibraciones igual de buenas (§3.4) y propagarlo a "golpe sobre golpe", no un único óptimo de Nelder-Mead.
6. Validación fuera de muestra explícita: calibrar 1950-1990 y probar 1991-2025.
7. Comparar con dos nulos simples: proceso de renovación con la distribución de esperas observada y AR(2) estacional. Si el oscilador no gana en las esperas, el aporte del paper es el marco, no el modelo.
8. Subpasos: recalibrar con 16 subpasos para reportar parámetros.
9. Recalcular el catálogo con ERSSTv5 (base del ONI) y con RONI; mostrar las tres series de conteos.
10. Presentar la línea de base como una elección: con 1980-2025 los muy fuertes salen cada 15 años; con 1870-2025, cada 29. Los escenarios "×1.5" y "×2" son relativos a 1950-2025 y heredan esa elección.
