# ¿Cada cuánto vuelve El Niño? · Perú 2046

Sitio estático: https://unimauro.github.io/nino-2046/

156 años de temperatura del Pacífico (HadISST, 1870-2026) y un simulador estocástico
para estimar cada cuánto vuelve El Niño hoy y bajo escenarios de mayor variabilidad.

## Estructura
- `data/raw/` — series originales (NOAA PSL / CPC), tal como se descargaron.
- `etl/observado.py` — anomalía con climatología móvil de 31 años y catálogo de eventos.
- `etl/calibrar.py` — calibra el oscilador de recarga (Jin 1997) a 1950-2025.
- `etl/estado_inicial.py` — estados de partida (octubre con Niño muy fuerte, como 2026).
- `site/` — página (HTML + CSS + JS sin build). `site/js/modelo.js` es el mismo modelo en JS.

## Regenerar datos
```
python3 -m venv ~/.venvs/nino-2046 && ~/.venvs/nino-2046/bin/pip install numpy scipy
~/.venvs/nino-2046/bin/python etl/observado.py
~/.venvs/nino-2046/bin/python etl/calibrar.py
~/.venvs/nino-2046/bin/python etl/estado_inicial.py
```
El despliegue es automático al hacer push a `main` (GitHub Actions → Pages).

## Límites
Modelo estadístico, no climático. Los escenarios futuros son supuestos explícitos
(ver sección "Cómo se hizo y qué no dice" en la página).

Autor: Carlos Cárdenas Fernández. Fotos y créditos en la página.
