"""Video vertical: El Niño 2026-27 de enero 2026 a mayo 2027, con los meses futuros SIMULADOS.

Uso: ~/.venvs/nino-2046/bin/python etl/video_futuro.py
Salida: site/video/nino-2026-2027-futuro.mp4 (+ muestra en site/video/muestras/)

Enero-octubre 2026: mapas reales (NOAA ERSST v5).
Noviembre 2026: mapa estimado con el patrón de El Niño y el índice semanal de NOAA (provisional).
Diciembre 2026-mayo 2027: escenario "si la tendencia sigue" de la página, los mismos 400 futuros
(misma semilla que el sitio y los PDF). El mapa usa la mediana; el gráfico, la banda del 10 al 90 %.
También muestra en qué porcentaje de los futuros El Niño ya terminó (índice de 3 meses < 0.5 °C).
"""
import json

import numpy as np
from PIL import Image, ImageDraw

import informes as I
import video as V

ESC = "tend"
FIN = (2027, 5)


def patron():
    p = json.loads((V.DATOS / "patron_enso.json").read_text())["pacifico"]
    r = p["rejilla"]
    a = np.array([np.nan if v is None else v for v in p["a"]], dtype=np.float32).reshape(r["nlat"], r["nlon"]) / 1000
    b = np.array([np.nan if v is None else v for v in p["b"]], dtype=np.float32).reshape(r["nlat"], r["nlon"]) / 1000
    return a, b


def main():
    P = V.cargar_rejilla("sst_serie")
    mundo = json.loads((V.DATOS / "mundo.json").read_text())
    obs = json.loads((V.DATOS / "observado.json").read_text())
    pa, pb = patron()
    assert pa.shape == P["v"].shape[1:]

    # ---- observado (índices de la página, media de 3 meses)
    def idx(a, m):
        return (a - obs["inicio"]) * 12 + m - 1
    o0, oN = idx(2026, 1), len(obs["n34"]) - 1            # enero 2026 .. último mes del índice (noviembre)
    o34 = obs["n34"][o0:oN + 1]
    o12 = obs["n12"][o0:oN + 1]
    a_u, m_u = obs["inicio"] + oN // 12, oN % 12 + 1
    assert (a_u, m_u) == (2026, 11), (a_u, m_u)

    # ---- simulado: escenario de la página, desde diciembre 2026
    t0 = I.mod["inicio_futuro"]
    assert (t0["anio"], t0["mes"] + 1) == (2026, 12)
    nfut = (FIN[0] - 2026) * 12 + FIN[1] - 12 + 1           # dic-2026 .. may-2027 = 6
    X = np.array([f["x"][:nfut] for f in I.futuros(ESC)])    # (400, nfut), media de 3 meses
    p10, p50, p90 = (np.percentile(X, q, axis=0) for q in (10, 50, 90))
    bajo = X < 0.5
    termino = np.array([bajo[:, :m + 1].any(axis=1).mean() for m in range(nfut)])
    fuerte = np.array([(X[:, m] >= 1.5).mean() for m in range(nfut)])

    # ---- cuadros del mapa: reales hasta octubre, sintéticos después
    i0 = next(i for i, (a, m) in enumerate(P["meses"]) if a == 2026 and m == 1)
    reales = P["v"][i0:]
    assert P["meses"][-1] == (2026, 10)
    T_fut = [o34[-1]] + list(p50)                            # noviembre (índice) + mediana dic-may
    sint = np.stack([pa * T + pb * max(T, 0) ** 2 for T in T_fut]).astype(np.float32)
    # la costa del mapa sigue la estimación por análogos (etl/verano.py): se suma la diferencia con un peso
    # que se desvanece lejos de la caja Niño 1+2 (≈ 15° de longitud, 10° de latitud)
    ver = json.loads((V.DATOS / "verano.json").read_text())["futuro"][:nfut]
    meta_r = P["r"]
    la = meta_r["lat0"] + np.arange(meta_r["nlat"]) * meta_r["dlat"]
    lo = meta_r["lon0"] + np.arange(meta_r["nlon"]) * meta_r["dlon"]
    caja12 = (la[:, None] >= -10) & (la[:, None] <= 0) & (lo[None, :] >= 270) & (lo[None, :] <= 280)
    peso = np.exp(-(np.maximum(0, 275 - lo[None, :]) / 15) ** 2 - (np.maximum(0, np.abs(la[:, None] + 5) - 5) / 10) ** 2)
    objetivo = [o12[-1]] + [(f["rapido"] + f["extra"]) / 2 - f["normal"] for f in ver]
    for q, obj in enumerate(objetivo):
        sint[q] += (obj - np.nanmean(sint[q][caja12])) * peso
    sint[:, np.isnan(reales[0])] = np.nan
    meses = list(P["meses"][i0:]) + [(2026, 11)] + [((2026 + (11 + k) // 12), (11 + k) % 12 + 1) for k in range(nfut)]
    sub = {"meta": P["meta"], "r": P["r"], "v": np.concatenate([reales, sint]), "meses": meses, "relleno": {}}
    n = len(meses)
    nreal = len(reales)

    # costa del Perú en el futuro: caja 1+2 del mapa sintético (el modelo solo simula el Pacífico central)
    c12 = V.caja(sub, 270, 280, -10, 0)
    s34 = list(o34) + list(p50)
    # costa: estimación por análogos de etl/verano.py (punto medio entre «se apaga rápido» y «como 1983 y 1998»)
    assert ver[0]["mes"] == "2026-12" and len(ver) == nfut
    s12 = list(o12) + [(f["rapido"] + f["extra"]) / 2 - f["normal"] for f in ver]
    assert len(s34) == n == len(s12)
    k_sim = len(o34)                                          # primer índice simulado (diciembre)

    W, H = 1080, 1920
    M = V.Mapa(sub, mundo, 178, 291, -25, 25, 1040, 460, grosor=1.6)
    MX, MY = 20, 560
    G = V.Grafico(960, 300, n, -1, 6, margen=(62, 20, 50, 46), escala=2.0)
    gb = G.base([(s34[:k_sim], V.C34, 4), (s12[:k_sim], V.C12, 4)], [0, 2, 4, 6],
                [(i, V.MESL[m - 1]) for i, (a, m) in enumerate(meses) if i % 2 == 0 or i == n - 1],
                leyenda=[(V.C34, "Pacífico central"), (V.C12, "Costa del Perú")])
    gi = Image.fromarray(gb).convert("RGBA")
    capa = Image.new("RGBA", gi.size, (0, 0, 0, 0))
    dc = ImageDraw.Draw(capa)
    xs = [G.X(i) for i in range(k_sim - 1, n)]
    arriba = [G.Y(o34[-1])] + [G.Y(v) for v in p90]
    abajo = [G.Y(o34[-1])] + [G.Y(v) for v in p10]
    xs0 = G.X(k_sim - 0.5)
    dc.rectangle([xs0, G.mt, G.w - G.mr, G.h - G.mb], fill=(255, 255, 255, 14))
    dc.polygon(list(zip(xs, arriba)) + list(zip(xs[::-1], abajo[::-1])), fill=V.C34 + (95,))
    gi = Image.alpha_composite(gi, capa)
    dg = ImageDraw.Draw(gi)
    for serie, col in ((s34, V.C34), (s12, V.C12)):
        pts = [(G.X(i), G.Y(serie[i])) for i in range(k_sim - 1, n)]
        for j in range(len(pts) - 1):  # discontinua: simulado
            x0, y0 = pts[j]
            x1, y1 = pts[j + 1]
            for f in np.arange(0, 1, 0.25):
                g = f + 0.14
                dg.line([(x0 + (x1 - x0) * f, y0 + (y1 - y0) * f), (x0 + (x1 - x0) * g, y0 + (y1 - y0) * g)], fill=col, width=4)
    V.texto(dg, (xs0 + 8, G.mt + 26), "SIMULADO", V.F("sans_b", 22), (251, 191, 36))
    gb = np.asarray(gi.convert("RGB"))
    GX, GY = 60, 1380

    bi = Image.new("RGB", (W, H), V.FONDO)
    d = ImageDraw.Draw(bi)
    V.texto(d, (60, 230), "El Niño 2026-27", V.F("serif_b", 104), V.BLANCO)
    V.texto(d, (62, 292), "Lo medido hasta noviembre y lo que viene", V.F("sans", 36), V.TENUE)
    base = np.asarray(bi).copy()
    V.pegar(base, gb, GX, GY)
    img, marcas = V.barra_color(900, 22)
    V.pegar(base, img, 90, 1730)
    bi = Image.fromarray(base)
    d = ImageDraw.Draw(bi)
    for px, eti in marcas:
        V.texto(d, (90 + px, 1786), eti, V.F("sans", 26), V.TENUE, "ms")
    V.texto(d, (90, 1718), "°C sobre lo normal (promedio 1991-2020)", V.F("sans", 26), V.TENUE)
    V.texto(d, (W / 2, 1850), "Datos: NOAA · simulación: unimauro.github.io/nino-2046", V.F("sans", 28), V.TENUE, "ms")
    base = np.asarray(bi).copy()

    cuadros = [(0.0, None)] * int(1.4 * V.FPS)
    for i in range(n - 1):
        lento = i >= nreal - 1
        paso = int((2.3 if lento else 1.3) * V.FPS)
        for k in range(paso):
            f = k / paso
            cuadros.append((i + (3 * f * f - 2 * f * f * f), None))
        if i == nreal:  # noviembre: pausa para avisar que empieza lo simulado
            cuadros += [(float(i + 1), None)] * int(0.6 * V.FPS)
    cuadros += [(float(n - 1), "fin")] * int(6.5 * V.FPS)

    AMAR = (251, 191, 36)
    enc = V.Codificador(V.SALIDA / "nino-2026-2027-futuro.mp4", W, H, crf=21)
    for t, rot in cuadros:
        fr = base.copy()
        fr[MY:MY + M.h, MX:MX + M.w] = M.imagen(t)
        im = Image.fromarray(fr)
        d = ImageDraw.Draw(im)

        def eti(s, lon, lat, tam, anc="ls", peso="sans_b"):
            V.texto(d, (MX + M.X(lon), MY + M.Y(lat)), s, V.F(peso, tam), V.BLANCO, anc, borde=4)
        eti("Perú", 286, -11, 34, "rs")
        eti("Piura ●", 279.3, -6.3, 26, "rs", "sans")
        eti("Océano Pacífico", 214, -18, 34, "ms", "sans_b")
        ix = min(int(round(t)), n - 1)
        a, m = meses[ix]
        V.texto(d, (60, 440), f"{V.MESN[m - 1]} {a}", V.F("serif_b", 118), V.BLANCO)
        j = ix - k_sim
        if ix < nreal:
            V.texto(d, (62, 515), "medido · Niño muy fuerte en curso", V.F("sans_b", 40), V.hexrgb(V.COL_CAT["muy_fuerte"]))
        elif ix == nreal:
            V.texto(d, (62, 515), "medido (semanal, provisional) · mapa estimado", V.F("sans_b", 36), AMAR)
        else:
            V.texto(d, (62, 515), "SIMULADO · no es pronóstico", V.F("sans_b", 40), AMAR)
            V.pastilla(d, MX + 16, MY + 16, "simulado: mediana de 400 futuros · costa por análogos", V.F("sans_b", 26), AMAR)
        v34, v12 = V.interp(s34, t), V.interp(s12, t)
        for col_x, nom, v, c in ((60, "Pacífico central", v34, V.C34), (560, "Costa del Perú", v12, V.C12)):
            V.texto(d, (col_x, 1090), nom, V.F("sans_b", 36), c)
            num = V.sg(v).replace(" °C", "")
            V.texto(d, (col_x - 4, 1225), num, V.F("serif_b", 140), V.color_txt(v))
            V.texto(d, (col_x + d.textlength(num, font=V.F("serif_b", 140)) + 8, 1225), "°C", V.F("sans_b", 48), V.color_txt(v))
        if j >= 0:
            f = ver[j]
            V.texto(d, (60, 1290), f"central: rango {V.sg(p10[j])} a {V.sg(p90[j])}", V.F("sans", 28), V.TENUE)
            V.texto(d, (560, 1290), f"mar real: {min(f['rapido'], f['extra']):.1f} a {max(f['rapido'], f['extra']):.1f} °C", V.F("sans_b", 28), (252, 165, 165))
            V.texto(d, (60, 1336), f"El Niño ya terminó en {termino[j] * 100:.0f} % de los futuros · sigue fuerte en {fuerte[j] * 100:.0f} %",
                    V.F("sans_b", 30), AMAR)
        else:
            V.texto(d, (60, 1290), "sobre lo normal para el mes (media de 3 meses)", V.F("sans", 30), V.TENUE)
        G.cursor(d, GX, GY, t, [(v34, V.C34), (v12, V.C12)], ancho=3)
        if rot == "fin":
            d.rounded_rectangle([40, 640, 1040, 960], radius=18, fill=(6, 18, 29))
            V.texto(d, (70, 712), f"Mayo 2027, en 400 futuros simulados:", V.F("sans_b", 40), V.BLANCO)
            V.texto(d, (70, 790), f"• El Niño ya terminó en {termino[-1] * 100:.0f} %", V.F("sans_b", 44), AMAR)
            V.texto(d, (70, 860), f"• Sigue fuerte (≥ +1.5 °C) en {fuerte[-1] * 100:.0f} %", V.F("sans_b", 44), V.hexrgb(V.COL_CAT["fuerte"]))
            V.texto(d, (70, 926), "Pronóstico oficial: ENFEN y NOAA. Esto es una simulación.", V.F("sans", 30), V.TENUE)
            mz = next(x for x in json.loads((V.DATOS / "verano.json").read_text())["futuro"] if x["mes"] == "2027-03")
            d.rounded_rectangle([40, 980, 1040, 1050], radius=14, fill=(6, 18, 29))
            V.texto(d, (70, 1030), f"Costa en marzo 2027: {mz['rapido']:.1f} a {mz['extra']:.1f} °C (récord: 28.5)", V.F("sans_b", 34), (252, 165, 165))
        fr = np.asarray(im)
        enc.poner(fr)
        if rot == "fin" and enc.muestra is None:
            enc.muestra = fr.copy()
    enc.cerrar()
    V.revisar(enc, "nino-2026-2027-futuro")
    print("termino %:", np.round(termino * 100).tolist(), "fuerte %:", np.round(fuerte * 100).tolist(),
          "p50:", np.round(p50, 2).tolist(), "costa:", np.round(s12[k_sim:], 2).tolist())


if __name__ == "__main__":
    main()
