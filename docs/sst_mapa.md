# Mapa de TSM del Pacífico tropical por evento El Niño

Datos para animar cómo se desplaza la masa de agua caliente durante los grandes El Niño.

## Fuente

- NOAA NCEI, Extended Reconstructed Sea Surface Temperature (ERSST) v5, mensual, rejilla global de 2°x2°. Dominio público.
- Archivos: `https://www.ncei.noaa.gov/pub/data/cmb/ersst/v5/netcdf/ersst.v5.YYYYMM.nc` (variable `sst`).
- Descarga del 30-nov-2026: 406 archivos mensuales (60.9 MB). Último mes publicado de 2026: **octubre (2026-10)**.

## Archivos

| Archivo | Contenido | Tamaño |
|---|---|---|
| `site/data/sst_eventos.json` | anomalía de TSM, °C x10 | 471 KB |
| `site/data/sst_absoluta.json` | TSM absoluta, °C x10 | 705 KB |
| `data/raw/sst/ersst_v5_pacifico_tropical.npz` | recorte 30S-30N, 120E-70W de los 406 meses (centésimas de °C, int16) | 1.3 MB |
| `data/raw/sst/MANIFEST.json` | lista de meses y fecha de descarga | 6 KB |
| `etl/sst_mapa.py` | ETL reproducible | |

Los netCDF originales no se guardan en el repo (60.9 MB); el recorte `.npz` basta para regenerar los JSON.

## Método

1. Se baja `sst` de cada mes: 1991-2020 completo (climatología) más los meses de los eventos.
2. Se recorta a 30S-30N, 120E-290E y se guarda en el `.npz`.
3. Climatología: media por celda y mes calendario de 1991-2020 (30 años). No se usa la `ssta` del archivo porque su base es 1971-2000.
4. Anomalía = `sst` menos la climatología del mes.
5. Se publica 24S-24N (25 filas) x 120E-70W (86 columnas), valores x10 redondeados a entero; tierra = `null` (172 de 2150 celdas por cuadro).

Eventos: 1982-83, 1997-98, 2015-16 y 2023-24 (enero del año de inicio a junio del siguiente, 18 cuadros) y 2026 (enero a octubre, 10 cuadros).

Lectura de un cuadro: lista plana, filas de sur a norte y columnas de oeste a este. `valor = cuadro[fila*nlon + columna]`, `lat = lat0 + fila*2`, `lon = lon0 + columna*2` (0-360 E; restar 360 si pasa de 180). Cada valor es el centro de una celda de 2°.

Se recortó la latitud a 24S-24N (en vez de 30S-30N) para bajar el peso; el `.npz` conserva 30S-30N, así que basta cambiar `OUT_LAT` en el script para ampliarlo (la absoluta pasaría a ~875 KB).

## Reproducir

```
~/.venvs/nino-2046/bin/python -I etl/sst_mapa.py               # desde el recorte local
~/.venvs/nino-2046/bin/python -I etl/sst_mapa.py --actualizar  # vuelve a bajar de NOAA (~61 MB, se borran al terminar)
```

Requiere `numpy` y `netCDF4` (este último solo con `--actualizar`). Con `--actualizar` detecta solo el último mes publicado de 2026. El script imprime la verificación y sale con código 1 si la caja Niño 3.4 se aparta más de 0.2 °C de CPC.

## Verificación (30-nov-2026)

(a) Caja Niño 3.4 (5S-5N, 170W-120W), promedio ponderado por coseno de latitud y por fracción de celda, contra NOAA CPC (`data/raw/ersst5.nino.mth.91-20.ascii` y `data/raw/sstoi.indices`). Anomalías en °C:

| Mes | Este ETL | CPC ERSSTv5 | Dif. | CPC OISST | Dif. |
|---|---|---|---|---|---|
| 1982-12 | +2.20 | +2.20 | 0.00 | +2.21 | -0.01 |
| 1997-12 | +2.29 | +2.29 | 0.00 | +2.10 | +0.19 |
| 2015-12 | +2.66 | +2.66 | 0.00 | +2.39 | +0.27 |
| 2023-12 | +2.03 | +2.03 | 0.00 | +1.99 | +0.04 |
| 2026-05 | +0.90 | +0.90 | 0.00 | +0.94 | -0.04 |
| 2026-06 | +1.54 | +1.44 | +0.10 | +1.55 | -0.01 |
| 2026-07 | +2.00 | sin dato | | +2.03 | -0.03 |
| 2026-08 | +2.54 | sin dato | | +2.52 | +0.02 |
| 2026-09 | +2.89 | sin dato | | +2.84 | +0.05 |
| 2026-10 | +3.23 | sin dato | | +3.25 | -0.02 |

- Contra el índice CPC del mismo producto (ERSSTv5) coincide al centésimo, salvo junio de 2026 (+0.10): la copia local de la tabla CPC termina en ese mes y NOAA revisa los meses recientes de ERSST.
- Contra OISST la diferencia de dic-2015 (+0.27) supera 0.2 °C; es la diferencia entre los dos productos de NOAA (la propia tabla CPC de ERSSTv5 da +2.66), no un error del recorte.

(b) Orientación: en dic-1997 la anomalía sobre el ecuador crece de oeste a este, de -0.5 °C en 150E a +4.4 °C en 108W; el oeste (Australia, 24S 134E) y la costa sudamericana salen `null`. El máximo absoluto de ese mes en la rejilla es +5.33 °C en 6S, 80W (costa norte del Perú), no sobre el ecuador.

(c) Máximo de anomalía por evento en la rejilla publicada:

| Evento | Máximo | Mes | Ubicación | Máximo en 4S-4N |
|---|---|---|---|---|
| 1982-83 | +6.46 °C | 1983-04 | 6S, 80W | +5.61 °C, 1983-05, 4S 82W |
| 1997-98 | +5.63 °C | 1997-11 | 6S, 80W | +5.26 °C, 1997-11, 4S 84W |
| 2015-16 | +3.66 °C | 2015-12 | 0, 120W | igual |
| 2023-24 | +4.58 °C | 2023-04 | 6S, 80W | +4.10 °C, 2023-04, 4S 82W |
| 2026 | +6.52 °C | 2026-10 | 6S, 80W | +6.19 °C, 2026-10, 4S 84W |

Rango de valores en los JSON: anomalía de -2.3 a +6.5 °C; absoluta de 15.4 a 32.6 °C.

## Límites

- ERSST es una reconstrucción estadística suavizada a 2°: muestra el patrón de gran escala, no la surgencia costera ni detalles de menos de ~200 km. Las celdas pegadas a la costa mezclan agua costera y oceánica.
- La máscara de tierra es la de ERSST a 2°: la línea de costa se ve escalonada; conviene dibujar el contorno de continentes encima.
- Antes de la era satelital (1982 es el límite) la reconstrucción tiene menos observaciones; 1982-83 es algo más incierto que los demás.
- Los últimos meses de 2026 son preliminares y NOAA puede revisarlos; al volver a correr con `--actualizar` los valores pueden cambiar en décimas.
- La base 1991-2020 es fija: no descuenta la tendencia de calentamiento, así que los eventos recientes parten de un océano ya más cálido que el de 1982.
- El umbral de 28 °C para convección profunda es una referencia aproximada, no un límite físico exacto.
