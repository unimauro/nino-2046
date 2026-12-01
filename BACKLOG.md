# BACKLOG · nino-2046

## Hecho (1-dic-2026)
- [x] Navegación más directa: barra de páginas compacta, índice de secciones fijo con la sección activa, cabecera corta
- [x] Descargas primero en la página de impacto
- [x] Video vertical ene-2026 → may-2027 (medido + simulado, % de futuros en que El Niño ya terminó): etl/video_futuro.py

- [x] Verano 2027 en la costa: temperatura real por análogos (etl/verano.py → data/verano.json, js/verano.js)
- [x] «2050 y 2070: dos caminos»: escenario «Si el mundo cambia» (Wang et al. 2017) frente a «Si no se hace nada» (tendencia), con IPCC AR6 SPM.1
- [x] Video hasta mayo 2027 con la costa por análogos

- [x] Pruebas adversariales del asistente (tests/adversarial.mjs, 345 casos: jailbreak, inyección, XSS, escalada de tokens, ReDoS, límite 20/min); corren en Actions antes de publicar

- [x] Barra de navegación única y delgada (sin cabecera repetida)
- [x] Mapa del calor «Verano 2027» (etl/sst_proy.py): proyección nov-2026 → jun-2027 con dos variantes y recuadro de temperatura real por tramo de costa (Tumbes → Ica)

- [x] Narración con voz (ElevenLabs Emilia, etl/narrar.py + etl/narracion.json): 4 audios de página (botón «Escuchar» arriba a la izquierda) y los 5 videos narrados con firma y franja de marca
- [x] Marca unimauro.github.io en los gráficos y el mapa; «Creemos en el Amor de los Seres Humanos» en el pie

- [x] Temperatura real como vista principal (etl/base_calor.py; ajuste −0.30 °C; base 0.8×IPCC)
- [x] Mapa de riesgo por región y por distrito (CENEPRED 2026) + plan de ayuda (89 acciones)
- [x] Migración climática, reubicaciones y «¿Lima se quedará sin agua?»
- [x] Revisión adversarial de todo el sitio: 14 hallazgos corregidos (pico costero capado después de marzo, récord según fuente, ENFEN 21-2026, nombres de escenarios, Lima 4.7 meses, etc.)
- [x] FAQ 109 entradas (444 pruebas), 7 PDF (nuevo «Si el mundo cambia»), video «temperatura real», audios actualizados

## Pendiente nuevo
- [ ] Recalibrar el ciclo estacional del modelo (hoy se corrige con −0.30 °C)
- [ ] Licencia de los límites distritales (servicio PNUD sin licencia declarada)
- [ ] PDF del escenario «Si el mundo cambia» (agregar a etl/informes.py)
- [ ] Recalibrar el modelo con ciclo estacional (picos nov-ene: modelo 31 % vs real 82 %)
- [ ] Regenerar verano.json y el video cuando NOAA publique noviembre mensual
- [ ] FAQ del asistente: verano 2027 y dos caminos

## Hecho (30-nov-2026)
- [x] Datos HadISST 1870-2026, catálogo de eventos Niño 3.4 y Niño 1+2
- [x] Modelo calibrado (oscilador de recarga) + mismo modelo en JS
- [x] v1 de la página: pulso animado, décadas, esperas, 400 futuros, recuperación

## En curso
- [ ] Revisión científica de escenarios (literatura CMIP6)
- [ ] Zonas afectadas: Perú, Latinoamérica, mundo (mapa)
- [ ] Validación adversarial de la simulación
- [ ] Revisión de código y UI en móvil

## Pendiente
- [ ] Borrador de paper / nota técnica
- [ ] og.png para compartir
- [ ] Capa de población e infraestructura expuesta por departamento


## 1-dic-2026 (7)
- [x] Gráfico principal en temperatura real (anomalía como opción) y tabla de futuros con columnas reales.
- [x] Página plan.html: plan de mitigación por departamento/ciudad/distrito (etl/mitigacion.py, PDF 41 p.) y costo-beneficio quedarse vs reubicar (etl/costo_beneficio.py).
- [x] Audio nuevo plan.mp3; index.mp3 menciona el plan. FAQ 111 entradas.
- [ ] Comunicado ENFEN 21-2026: no se pudo abrir el original; confirmar y actualizar plan_ayuda/mitigacion.
- [ ] Costo-beneficio: montos sin ajustar por inflación (2009-2026); viviendas en zonas no mitigables sin dato.
- [ ] Plan de mitigación: 6 departamentos sin plan detallado (Amazonas, Cajamarca, Huánuco, Junín, Pasco, San Martín).
