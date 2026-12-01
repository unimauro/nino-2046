"""Verano 2027 en la costa del Perú: temperatura real del mar (Niño 1+2) mes a mes, por análogos.

Uso: ~/.venvs/nino-2046/bin/python etl/verano.py  → site/data/verano.json

Por qué: el modelo de la página simula el Pacífico central y deduce la costa con un patrón (R² 0.49).
En los dos Niños extraordinarios medidos (1982-83 y 1997-98) la costa siguió caliente hasta mayo,
y como enero-abril es la época más caliente del año, la temperatura REAL llegó a 28-28.5 °C
aunque la anomalía bajara. Este cálculo usa esos dos análogos en vez del patrón.

Dos caminos, cada uno con dos análogos: la anomalía de 2027 sigue la misma proporción respecto
de noviembre que en esos años.
  «se apaga rápido»: como 2015-16 y 2023-24;
  «sigue como los extraordinarios»: como 1982-83 y 1997-98.
Datos: NOAA CPC sstoi.indices (OISST v2.1 mensual) y wksst9120.for (semanal) en data/raw/.
"""
import json
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
RAW = RAIZ / "data" / "raw"
MESN = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "setiembre", "octubre", "noviembre", "diciembre"]
UMBRAL = 27.0  # lluvias intensas en la costa norte (Woodman 1999; el sitio usa el mismo umbral en «¿Y si…?»)


def mensual():
    d = {}
    for ln in (RAW / "sstoi.indices").read_text().splitlines()[1:]:
        p = ln.split()
        d[(int(p[0]), int(p[1]))] = {"n12": float(p[2]), "a12": float(p[3]), "n34": float(p[8]), "a34": float(p[9])}
    return d


def semanal(anio, mes):
    filas = []
    for ln in (RAW / "wksst9120.for").read_text().splitlines():
        try:
            f = datetime.strptime(ln[1:10], "%d%b%Y")
        except ValueError:
            continue
        if (f.year, f.month) == (anio, mes):
            v = ln[10:].split()
            filas.append((float(v[0]), float(v[1]), float(v[6]), float(v[7])))
    assert filas, (anio, mes)
    n = len(filas)
    return {"n12": sum(r[0] for r in filas) / n, "a12": sum(r[1] for r in filas) / n,
            "n34": sum(r[2] for r in filas) / n, "a34": sum(r[3] for r in filas) / n, "semanas": n}


def main():
    M = mensual()
    clim = {m: sum(M[(a, m)]["n12"] - M[(a, m)]["a12"] for a in range(1991, 2021)) / 30 for m in range(1, 13)}
    nov = semanal(2026, 11)
    pasos = [(2026, 12)] + [(2027, m) for m in range(1, 7)]
    grupos = {"rapido": (2015, 2023), "extra": (1982, 1997)}   # año de noviembre de cada análogo

    def ratio(a0, k):
        aa, mm = a0 + (11 + k - 1) // 12, (11 + k - 1) % 12 + 1
        return M[(aa, mm)]["a12"] / M[(a0, 11)]["a12"]

    def prop(a0, k, m):
        # después de marzo (k > 4) la proporción no puede crecer: en 1983 la anomalía subió en abril-junio
        # porque el mar normal se enfría, y copiarla sobre el +5.6 de 2026 inventaba 30-31 °C en mayo
        # que ningún Niño tuvo (revisión 1-dic-2026). Se toma el mínimo con la proporción de marzo.
        r = ratio(a0, k) if k <= 4 else min(ratio(a0, k), ratio(a0, 4))
        return clim[m] + nov["a12"] * r

    filas = []
    for k, (a, m) in enumerate(pasos, start=1):
        g = {n: [round(prop(a0, k, m), 2) for a0 in ans] for n, ans in grupos.items()}
        filas.append({"mes": f"{a}-{m:02d}", "nombre": f"{MESN[m - 1]} {a}", "normal": round(clim[m], 2),
                      "rapido": round(sum(g["rapido"]) / 2, 2), "extra": round(sum(g["extra"]) / 2, 2),
                      "bajo": min(g["rapido"] + g["extra"]), "alto": max(g["rapido"] + g["extra"]), "analogos": g})
    hist = {}
    for et, (a0, a1) in {"1982-83": (1982, 1983), "1997-98": (1997, 1998), "2016-17": (2016, 2017)}.items():
        hist[et] = [round(M[(a0 if m >= 6 else a1, m)]["n12"], 2) for m in (6, 7, 8, 9, 10, 11, 12, 1, 2, 3, 4, 5, 6)]
    obs26 = [round(M[(2026, m)]["n12"], 2) for m in range(6, 11)] + [round(nov["n12"], 2)]
    invierno = min(range(6, 11), key=lambda m: M[(2026, m)]["n12"])
    meses_umbral = {et: sum(v >= UMBRAL for v in serie) for et, serie in hist.items()}
    ya = sum(v >= UMBRAL for v in obs26)
    meses_umbral["2026-27"] = [ya + sum(f["rapido"] >= UMBRAL for f in filas), ya + sum(f["extra"] >= UMBRAL for f in filas)]
    out = {
        "meta": {
            "fuente": "NOAA CPC: sstoi.indices (OISST v2.1 mensual) y wksst9120.for (semanal). Normal = promedio 1991-2020.",
            "metodo": "Análogos: la anomalía de la costa sigue, en proporción a la de noviembre, lo que pasó en otros Niños. «Se apaga rápido»: como 2015-16 y 2023-24. «Sigue como los extraordinarios»: como 1982-83 y 1997-98. Temperatura real = normal del mes + anomalía.",
            "estado": "estimación propia por análogos, no pronóstico oficial (el oficial es el de ENFEN)",
            "umbral": UMBRAL,
            "noviembre_2026": {"n12": round(nov["n12"], 2), "anom": round(nov["a12"], 2), "semanas": nov["semanas"], "tipo": "promedio semanal provisional"},
            "invierno_2026": {"mes": MESN[invierno - 1], "n12": M[(2026, invierno)]["n12"], "normal_mes": round(clim[invierno], 2),
                              "normal_enero": round(clim[1], 2)},
            "record": {"n12": max(v["n12"] for v in M.values()), "mes": max(M, key=lambda x: M[x]["n12"])},
            "meses_sobre_umbral_jun_jun": meses_umbral,
        },
        "eje": ["jun", "jul", "ago", "set", "oct", "nov", "dic", "ene", "feb", "mar", "abr", "may", "jun"],
        "historia": hist,
        "obs_2026": obs26,
        "futuro": filas,
    }
    (RAIZ / "site" / "data" / "verano.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(json.dumps(out["meta"], ensure_ascii=False, indent=1))
    for f in filas:
        print(f["nombre"], f["normal"], "rapido", f["rapido"], "extra", f["extra"], f["analogos"])


if __name__ == "__main__":
    main()
