"""Paso 2: calibra un oscilador de recarga estocástico (Jin 1997) contra lo observado.

Modelo mensual (el MISMO se implementa en site/js/modelo.js):
    dT = [ (a + c·cos(2π(mes − 11)/12))·T + w·h − d·T³ ] dt + s·(1 + b·T⁺)·dW
    dh = [ −w·T − r·h ] dt
T = anomalía Niño 3.4 (°C); h = contenido de calor del Pacífico ecuatorial (adim.).
- c: acoplamiento estacional (los Niños maduran en noviembre-enero)
- b: ruido multiplicativo -> El Niño más intenso que La Niña (asimetría observada)
- d: saturación no lineal

Objetivo: reproducir (1950-2025) la desviación estándar, la asimetría, la
autocorrelación a 12 meses y la tasa de eventos por categoría.
Salida: site/data/modelo.json
"""
import json
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

RAIZ = Path(__file__).resolve().parents[1]
OUT = RAIZ / "site" / "data"
SUB = 4  # subpasos por mes


def simular(p, meses, rng, mes0=0):
    a, c, w, r, d, s, b = p
    dt = 1.0 / SUB
    T = np.zeros(rng.shape[0])
    h = np.zeros_like(T)
    out = np.empty((rng.shape[0], meses))
    for m in range(meses):
        mes = (mes0 + m) % 12
        g = a + c * np.cos(2 * np.pi * (mes - 11) / 12)
        for _ in range(SUB):
            ruido = rng.standard_normal(T.shape) * np.sqrt(dt)
            dT = (g * T + w * h - d * T ** 3) * dt + s * (1 + b * np.maximum(T, 0)) * ruido
            dh = (-w * T - r * h) * dt
            T, h = T + dT, h + dh
        out[:, m] = T
    return out


class RNG:
    """Generador con forma (n,) para vectorizar muchas corridas."""

    def __init__(self, n, seed):
        self.g = np.random.default_rng(seed)
        self.shape = (n,)

    def standard_normal(self, shape):
        return self.g.standard_normal(shape)


def media3(x):
    y = x.copy()
    y[..., 1:-1] = (x[..., :-2] + x[..., 1:-1] + x[..., 2:]) / 3
    return y


def tasas(T, umbrales=(0.5, 1.0, 1.5, 2.0), min_meses=5):
    """Eventos por siglo con pico >= cada umbral (misma regla que observado.py)."""
    x = media3(T)
    cuentas = np.zeros(len(umbrales))
    for fila in x:
        sobre = fila >= 0.5
        i, n = 0, len(fila)
        while i < n:
            if sobre[i]:
                j = i
                while j + 1 < n and sobre[j + 1]:
                    j += 1
                if j - i + 1 >= min_meses:
                    pico = fila[i : j + 1].max()
                    cuentas += pico >= np.array(umbrales)
                i = j + 1
            else:
                i += 1
    anios = x.shape[0] * x.shape[1] / 12
    return cuentas / anios * 100


def estadisticos(T):
    x = media3(T)
    z = x - x.mean(axis=1, keepdims=True)
    sd = z.std()
    sk = (z ** 3).mean() / sd ** 3
    ac = (z[:, 12:] * z[:, :-12]).mean() / sd ** 2
    return sd, sk, ac


def main():
    obs = json.loads((OUT / "observado.json").read_text())
    a0 = obs["inicio"]
    x = np.array([np.nan if v is None else v for v in obs["n34"]])
    serie = x[(1950 - a0) * 12 : (2026 - a0) * 12]
    serie = serie[~np.isnan(serie)][None, :]
    sd_o, sk_o, ac_o = estadisticos(serie)
    ev = obs["eventos34"]
    t_o = np.array([sum(1 for e in ev if 1950 <= e["pico_t"] < 2026 and e["pico"] >= u)
                    for u in (0.5, 1.0, 1.5, 2.0)]) / 76 * 100
    print(f"observado: sd={sd_o:.3f} asim={sk_o:.3f} ac12={ac_o:.3f} tasas/siglo={np.round(t_o, 1)}")

    N, MESES = 200, 12 * 100  # 20 000 años simulados por evaluación

    def costo(p):
        a, c, w, r, d, s, b = p
        if not (-0.2 < a < 0.1 and 0 <= c < 0.3 and 0.03 < w < 0.4 and 0 < r < 0.3
                and 0 <= d < 0.2 and 0.02 < s < 0.6 and 0 <= b < 2):
            return 1e6
        T = simular(p, MESES, RNG(N, 7))
        if not np.isfinite(T).all() or np.abs(T).max() > 20:
            return 1e6
        sd, sk, ac = estadisticos(T)
        t = tasas(T)
        return (((sd - sd_o) / 0.05) ** 2 + ((sk - sk_o) / 0.15) ** 2 + ((ac - ac_o) / 0.08) ** 2
                + (((t - t_o) / np.maximum(t_o, 3) / 0.15) ** 2).sum())

    p0 = np.array([-0.03, 0.06, 0.13, 0.03, 0.02, 0.18, 0.5])
    mejor = minimize(costo, p0, method="Nelder-Mead",
                     options={"maxiter": 700, "xatol": 1e-4, "fatol": 1e-3, "disp": True})
    p = mejor.x
    T = simular(p, MESES * 5, RNG(N, 99))  # validación con otra semilla, 100 000 años
    sd, sk, ac = estadisticos(T)
    t = tasas(T)
    print(f"modelo:    sd={sd:.3f} asim={sk:.3f} ac12={ac:.3f} tasas/siglo={np.round(t, 1)}")
    print("parámetros:", np.round(p, 4).tolist())

    # Escenarios futuros (supuestos, no proyecciones): escalar el forzamiento (s) para que
    # los muy fuertes (>=2.0) se multipliquen por 1.5 y por 2. Equivale a +9 % y +17 % de
    # desviación estándar. Ver docs/ciencia.md para la relación con la literatura.
    def factor_muy_fuerte(k):
        q = p.copy()
        q[5] *= k
        return tasas(simular(q, MESES * 2, RNG(N, 11)))[3] / t[3]

    escalas = {}
    for meta in (1.5, 2.0):
        lo, hi = 1.0, 1.6
        for _ in range(14):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if factor_muy_fuerte(mid) < meta else (lo, mid)
        escalas[str(meta)] = round((lo + hi) / 2, 4)
    print("escala de ruido para x1.5 y x2 de muy fuertes:", escalas)

    nombres = ["a", "c", "w", "r", "d", "s", "b"]
    (OUT / "modelo.json").write_text(json.dumps({
        "parametros": dict(zip(nombres, [round(float(v), 5) for v in p])),
        "subpasos": SUB,
        "observado_1950_2025": {"sd": round(sd_o, 3), "asimetria": round(sk_o, 3), "ac12": round(ac_o, 3),
                                "por_siglo": [round(v, 1) for v in t_o]},
        "modelo_100k_anios": {"sd": round(sd, 3), "asimetria": round(sk, 3), "ac12": round(ac, 3),
                              "por_siglo": [round(v, 1) for v in t]},
        "escala_ruido": escalas,
        "umbrales": [0.5, 1.0, 1.5, 2.0],
    }, indent=1))


if __name__ == "__main__":
    main()
