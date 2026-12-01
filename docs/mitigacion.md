# Plan de mitigación por departamento, ciudad y distrito

Script: `etl/mitigacion.py` · Salidas: `site/data/mitigacion.json` y `site/pdf/plan-mitigacion.pdf` · Fecha: 1-dic-2026

```
~/.venvs/nino-2046/bin/python etl/mitigacion.py
```

## Qué es

Una síntesis ciudadana de qué hacer ante El Niño, en dos plazos:

- **2027**: la temporada de El Niño, de diciembre de 2026 a noviembre de 2027.
- **2028 en adelante**: adaptarse a Niños más frecuentes y a un mar más caliente.

Va de lo general a lo particular: país → departamento → ciudades principales → distritos más afectados.
**No reemplaza los planes oficiales** (PCM, INDECI, CENEPRED, gobiernos regionales).

## De dónde salen los datos

Solo de archivos que ya están en el repo, más unas pocas fuentes nuevas de prensa:

| Insumo | Qué aporta | Estado |
|---|---|---|
| `riesgo_distritos.json` | Niveles de riesgo CENEPRED por distrito (lluvias FEN jun-2026, déficit hídrico 2026-27, heladas y friaje 2024), población INEI 2020, pobreza INEI 2018 | verificado |
| `riesgo_regiones.json` | Niveles por mes y departamento (lluvias, sequía, ríos bajos, dengue), daños de 2017, temperatura del mar | proyección propia / referencial |
| `plan_ayuda.json` | Acciones por peligro con fuente (CENEPRED, INDECI, MEF, OPS, CDC, Defensoría, DS 009-2025-PCM) | según cada acción |
| `migracion.json` | Ley 29869 (reasentamiento) y agua de Lima (Aquafondo) | verificado |
| Prensa nueva | Sunass (reservas de las EPS, 101 infraestructuras), MIDAGRI (S/ 800 M, ~540 puntos críticos), hidroeléctricas en riesgo, Plan Nacional de Adaptación, mango | referencial |

## Cómo se eligen los distritos

1. Cada departamento tiene de 1 a 6 **ciudades principales**, definidas por sus provincias (por ejemplo, Juliaca = provincia San Román).
2. Se usan los peligros que importan en cada zona:
   - costa: lluvias, inundaciones y huaicos;
   - sierra: lluvias, falta de agua (déficit hídrico) y heladas;
   - selva: lluvias, falta de agua y friaje.
3. **Lluvias** = nivel del estudio FEN de jun-2026 (el mayor entre inundación y huaicos). El escenario de enero–marzo de 2027 (oct-2026) se guarda aparte en cada distrito (`lluvias_ene_mar_2027`), porque es más reciente y a veces más alto.
4. Puntaje = población 2020 × (n.º de peligros en «muy alto» + 0.3 × n.º en «alto»).
5. Máximo 8 distritos por departamento, repartidos por turnos entre las ciudades (así cada ciudad tiene al menos uno si lo hay).

Los niveles y la población son datos oficiales (verificado). El orden es cálculo propio.

## Estados

| Estado | Significa |
|---|---|
| verificado | Leído en la fuente oficial, o calculado sobre su tabla |
| referencial | Prensa o fuente secundaria (incluye El Peruano y Andina, que no son la norma misma) |
| proyección propia | Síntesis o estimación de este sitio; no es pronóstico oficial |
| sin_dato | No hay dato o no se encontró fuente |

Cada acción lleva además `base`: «de la fuente» (la propone la fuente) o «síntesis propia» (este sitio la arma apoyándose en la fuente).

## Estructura del JSON

```
meta: titulo, fecha, plazos, estados, metodo, advertencias, notas_campos, fuentes[{id, nombre, url, estado}]
nacional: pronostico_oficial[], cenepred_muy_alto_total, acciones_2027[], acciones_2028_mas[], contexto_adicional[]
departamentos[]: id, nombre, zona, prioridad, poblacion, referencia_2017, peligros_evaluados_para_distritos,
                 cenepred_muy_alto{lluvias, sequia, heladas, friaje: {distritos_muy_alto, poblacion_2020}},
                 peligros_2027[{peligro, nivel_max, meses_alto, cifra?, tipo, fuente_id, url, estado}],
                 ciudades[{nombre, provincias, distritos_mas_afectados[{ubigeo, nombre, provincia, poblacion,
                           pobreza_pct, peligros[{peligro, nivel}], nivel, lluvias_ene_mar_2027, estado}],
                           riesgos{poblacion_2020, distritos, exposicion_cenepred, agua, alimentos, salud, calor?, energia}}],
                 acciones_2027[{accion, quien, cuando, costo_ref{texto, fuente_id?, url?, estado}, fuente_id, url, estado, base}],
                 acciones_2028_mas[...]
```

`fuente_id` apunta a `meta.fuentes`. Los 19 departamentos con `prioridad: true` van primero y son los que salen en el PDF.

## Límites (léelos antes de citar)

- Los niveles de CENEPRED son **escenarios de riesgo** (peligro × vulnerabilidad), no pronósticos de daño.
- `exposicion_cenepred` es la población **total** de los distritos en riesgo muy alto, no la población directamente expuesta.
- Los niveles de agua, alimentos, salud y calor por ciudad los asigna este sitio. El estado dice qué tan buena es la fuente del texto, no del nivel.
- Los costos de referencia son **cifras nacionales** de prensa. No hay presupuesto oficial por departamento ni por ciudad: no dividirlos ni sumarlos.
- Temperatura del aire por ciudad: sin pronóstico oficial numérico (sin_dato). La del mar es estimación propia por análogos (`verano.json`).
- Energía: no se encontró un escenario oficial de cortes por región (sin_dato).
- Heladas y friaje: estudio CENEPRED de 2024, no hecho para El Niño.
- El comunicado ENFEN N.° 21-2026 se cita como lo resume `plan_ayuda.json`; no se pudo abrir el original en esta revisión (referencial).
- La cifra de pérdidas del agro exportador (US$ 1,500 millones; mango 178,595 t frente a 557,440) sale de una sola fuente de prensa.
