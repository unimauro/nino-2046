"""Paso 3: estados iniciales para las simulaciones futuras.

Los futuros no parten de cero: parten de "hoy", con un Niño muy fuerte en curso.
Se simulan miles de años con el modelo calibrado y se guardan los estados (T, h)
de los octubres en que T está entre 2.0 y 2.8 °C, como en octubre de 2026.
Se agregan a site/data/modelo.json.
"""
import json
from pathlib import Path

import numpy as np

from calibrar import RNG, SUB, simular  # noqa: F401

RAIZ = Path(__file__).resolve().parents[1]
F = RAIZ / "site" / "data" / "modelo.json"


def main():
    mod = json.loads(F.read_text())
    a, c, w, r, d, s, b = (mod["parametros"][k] for k in "acwrdsb")
    g = np.random.default_rng(2026)
    n, anios = 400, 400
    T = np.zeros(n)
    h = np.zeros(n)
    dt = 1.0 / SUB
    estados = []
    for m in range(anios * 12):
        mes = m % 12
        gr = a + c * np.cos(2 * np.pi * (mes - 11) / 12)
        for _ in range(SUB):
            z = g.standard_normal(n) * np.sqrt(dt)
            dT = (gr * T + w * h - d * T ** 3) * dt + s * (1 + b * np.maximum(T, 0)) * z
            dh = (-w * T - r * h) * dt
            T, h = T + dT, h + dh
        if mes == 9 and m > 240:  # fin de octubre
            for i in np.where((T >= 2.0) & (T <= 2.8))[0]:
                estados.append([round(float(T[i]), 3), round(float(h[i]), 3)])
    g.shuffle(estados)
    mod["estados_iniciales"] = estados[:300]
    mod["inicio_futuro"] = {"anio": 2026, "mes": 10}
    F.write_text(json.dumps(mod, indent=1))
    e = np.array(estados)
    print(f"{len(estados)} estados; T medio {e[:, 0].mean():.2f}, h medio {e[:, 1].mean():.2f}")


if __name__ == "__main__":
    main()
