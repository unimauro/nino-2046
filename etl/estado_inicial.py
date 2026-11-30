"""Paso 3: estados iniciales para las simulaciones futuras y rango natural de variabilidad.

Los futuros no parten de cero: parten de "hoy". El último mes observado fija la
temperatura T0 (p. ej. noviembre de 2026, con El Niño en curso). Lo que no se observa
es h (el calor acumulado bajo la superficie): se toma de la relación que el propio
modelo muestra entre T y h en ese mes del año cuando T es alta (regresión + residuo).
Es una extrapolación si T0 supera lo que el modelo suele producir; se declara en la página.

También guarda cuánto varía, por puro azar, la desviación estándar en ventanas de
30 años del modelo calibrado: sirve para juzgar si el aumento observado es excepcional.
Se agrega todo a site/data/modelo.json.
"""
import json
from pathlib import Path

import numpy as np

from calibrar import SUB

RAIZ = Path(__file__).resolve().parents[1]
F = RAIZ / "site" / "data" / "modelo.json"
OBS = RAIZ / "site" / "data" / "observado.json"


def main():
    mod = json.loads(F.read_text())
    obs = json.loads(OBS.read_text())
    a, c, w, r, d, s, b = (mod["parametros"][k] for k in "acwrdsb")
    n_obs = len(obs["n34"])
    mes_ult = (n_obs - 1) % 12            # 0 = enero
    anio_ult = obs["inicio"] + (n_obs - 1) // 12
    T_hoy = obs["ultimo_mensual_n34"]

    g = np.random.default_rng(2026)
    n, anios = 600, 600
    T = np.zeros(n)
    h = np.zeros(n)
    dt = 1.0 / SUB
    pares = []
    serie = np.empty((anios * 12, n), dtype=np.float32)
    for m in range(anios * 12):
        mes = m % 12
        gr = a + c * np.cos(2 * np.pi * (mes - 11) / 12)
        for _ in range(SUB):
            z = g.standard_normal(n) * np.sqrt(dt)
            dT = (gr * T + w * h - d * T ** 3) * dt + s * (1 + b * np.maximum(T, 0)) * z
            dh = (-w * T - r * h) * dt
            T, h = T + dT, h + dh
        serie[m] = T
        if mes == mes_ult and m > 240:
            sel = T >= 1.8
            pares.extend(zip(T[sel], h[sel]))
    pares = np.array(pares)
    pend, orden = np.polyfit(pares[:, 0], pares[:, 1], 1)
    resid = pares[:, 1] - (orden + pend * pares[:, 0])
    T0 = T_hoy + g.normal(0, 0.08, 300)                     # incertidumbre de la medición reciente
    h0 = orden + pend * T0 + g.choice(resid, 300)
    mod["estados_iniciales"] = [[round(float(x), 3), round(float(y), 3)] for x, y in zip(T0, h0)]
    sig = (mes_ult + 1) % 12
    mod["inicio_futuro"] = {"anio": anio_ult + (1 if sig == 0 else 0), "mes": sig}
    mod["condicion_inicial"] = {
        "T_observada": T_hoy, "mes": f"{anio_ult}-{mes_ult + 1:02d}",
        "estados_modelo_usados": int(len(pares)), "T_max_modelo_en_ese_mes": round(float(pares[:, 0].max()), 2),
        "frac_modelo_sobre_T": round(float((pares[:, 0] >= T_hoy).mean()), 4),
    }

    # rango natural de la desviación estándar en ventanas de 30 años (media móvil de 3 meses)
    x = serie[240:]
    x3 = (x[:-2] + x[1:-1] + x[2:]) / 3
    v = np.array([x3[i : i + 360].std(axis=0) for i in range(0, len(x3) - 360, 360)]).ravel()
    mod["sd30_modelo"] = {q: round(float(np.percentile(v, p)), 3) for q, p in (("p05", 5), ("p50", 50), ("p95", 95))}
    F.write_text(json.dumps(mod, indent=1))
    print(mod["inicio_futuro"], mod["condicion_inicial"], mod["sd30_modelo"])
    print(f"h | T: h = {orden:.3f} + {pend:.3f}·T, sd residuo {resid.std():.3f}")


if __name__ == "__main__":
    main()
