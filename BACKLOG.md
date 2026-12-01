# BACKLOG · nino-2046

## Hecho (1-dic-2026)
- [x] Navegación más directa: barra de páginas compacta, índice de secciones fijo con la sección activa, cabecera corta
- [x] Descargas primero en la página de impacto
- [x] Video vertical ene-2026 → may-2027 (medido + simulado, % de futuros en que El Niño ya terminó): etl/video_futuro.py

- [x] Verano 2027 en la costa: temperatura real por análogos (etl/verano.py → data/verano.json, js/verano.js)
- [x] «2050 y 2070: dos caminos»: escenario «Si el mundo cambia» (Wang et al. 2017) frente a «Si no se hace nada» (tendencia), con IPCC AR6 SPM.1
- [x] Video hasta mayo 2027 con la costa por análogos

- [x] Pruebas adversariales del asistente (tests/adversarial.mjs, 345 casos: jailbreak, inyección, XSS, escalada de tokens, ReDoS, límite 20/min); corren en Actions antes de publicar

## Pendiente nuevo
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
