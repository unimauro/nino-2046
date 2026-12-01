"""Imagen para compartir (og:image 1200x630) y favicons, generados desde los datos reales.

Uso: ~/.venvs/nino-2046/bin/python etl/og.py
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from PIL import Image  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
IMG = RAIZ / "site" / "img"
obs = json.loads((RAIZ / "site" / "data" / "observado.json").read_text())

serif = next((f for f in ("Iowan Old Style", "Palatino", "Georgia") if any(f in x.name for x in font_manager.fontManager.ttflist)), "serif")
FONDO, TINTA, TENUE, ROJO, AZUL, VIOLETA = "#06121d", "#e8eef4", "#93a7b8", "#ef4444", "#38bdf8", "#c084fc"

x = np.array([np.nan if v is None else v for v in obs["n34"]])
t = obs["inicio"] + np.arange(len(x)) / 12
en_curso = next(e for e in obs["eventos34"] if e.get("en_curso"))
costa = next(e for e in obs["eventos12"] if e.get("en_curso"))
previo = next(e for e in obs["eventos34"] if 2015 <= e["pico_t"] < 2016.5)

fig = plt.figure(figsize=(12, 6.3), dpi=100, facecolor=FONDO)
ax = fig.add_axes([0.04, 0.08, 0.92, 0.42], facecolor=FONDO)
ax.fill_between(t, 0, np.where(x > 0, x, 0), color=ROJO, lw=0)
ax.fill_between(t, 0, np.where(x < 0, x, 0), color=AZUL, lw=0)
ax.axhline(0, color="#ffffff33", lw=1)
for e in obs["eventos34"]:
    if e["pico"] >= 2:
        c = VIOLETA if e.get("en_curso") else "#f0abfc"
        ax.plot(e["pico_t"], e["pico"] + 0.18, "o", ms=13 if e.get("en_curso") else 8, mfc=c, mec="white" if e.get("en_curso") else c, mew=2)
        a = int(round(e["pico_t"] * 12) // 12)
        ax.text(e["pico_t"], e["pico"] + 0.55, "2026" if e.get("en_curso") else str(a), color=TINTA if e.get("en_curso") else TENUE,
                ha="center", fontsize=15 if e.get("en_curso") else 11, fontweight="bold" if e.get("en_curso") else "normal")
ax.set_xlim(1870, 2029); ax.set_ylim(-2.6, 4.3)
ax.axis("off")
for a in (1880, 1920, 1960, 2000):
    ax.text(a, -2.55, str(a), color="#64788a", fontsize=11, ha="center")

fig.text(0.04, 0.89, "PERÚ · NOAA · 1870 → 2026", color="#fbbf24", fontsize=14, fontweight="bold")
fig.text(0.04, 0.73, "¿Cada cuánto vuelve El Niño?", color=TINTA, fontsize=46, family=serif, fontweight="bold")
fig.text(0.04, 0.615, "2026: el mes más caliente medido por NOAA en el Pacífico central.", color=TINTA, fontsize=19, fontweight="bold")
cl = obs["clima"]
fig.text(0.04, 0.555, f"Octubre: Pacífico central +{cl['n34']['record_anom'][0]:.2f} °C · frente a Piura +{cl['n12']['record_anom'][0]:.1f} °C (NOAA, desde 1982)", color=TENUE, fontsize=17)
fig.text(0.96, 0.03, "unimauro.github.io/nino-2046", color=TENUE, fontsize=13, ha="right")
IMG.mkdir(parents=True, exist_ok=True)
fig.savefig(IMG / "og.png", facecolor=FONDO, dpi=100)
im = Image.open(IMG / "og.png").convert("RGB")
im.save(IMG / "og.png", optimize=True)
print("og.png", im.size, (IMG / "og.png").stat().st_size // 1024, "KB")

SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
<rect width="64" height="64" rx="14" fill="#06121d"/>
<path d="M6 40 C14 40 16 14 24 14 S32 40 38 40 S44 22 50 22 S56 40 58 40" fill="none" stroke="#ef4444" stroke-width="6" stroke-linecap="round"/>
<circle cx="24" cy="14" r="6" fill="#c084fc"/>
<path d="M6 50 H58" stroke="#38bdf8" stroke-width="4" stroke-linecap="round"/>
</svg>"""
(IMG / "favicon.svg").write_text(SVG)
fig = plt.figure(figsize=(1.8, 1.8), dpi=100, facecolor=FONDO)
ax = fig.add_axes([0, 0, 1, 1], facecolor=FONDO); ax.axis("off"); ax.set_xlim(0, 64); ax.set_ylim(64, 0)
xs = np.linspace(6, 58, 200)
ys = 27 - 13 * np.sin((xs - 6) / 52 * 2.3 * np.pi + 0.0)
ax.plot(xs, ys, color=ROJO, lw=10, solid_capstyle="round"); ax.plot([6, 58], [52, 52], color=AZUL, lw=7, solid_capstyle="round")
ax.plot([xs[np.argmin(ys)]], [ys.min()], "o", ms=16, color=VIOLETA)
fig.savefig(IMG / "apple-touch-icon.png", facecolor=FONDO, dpi=100)
Image.open(IMG / "apple-touch-icon.png").convert("RGB").resize((180, 180)).save(IMG / "apple-touch-icon.png")
Image.open(IMG / "apple-touch-icon.png").resize((32, 32), Image.LANCZOS).save(IMG / "favicon-32.png")
print("favicons listos")
