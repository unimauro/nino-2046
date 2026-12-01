"""Divide el sitio en páginas livianas a partir de site/index.html (fuente única de las secciones).

Uso: ~/.venvs/nino-2046/bin/python etl/paginas.py
Lee site/fuente.html (si no existe, lo crea copiando el index.html actual) y escribe:
  index.html   Inicio: simulaciones primero (gráfico principal, futuros, catastrófico, recuperación), hoy y conclusión
  mapa.html    Cómo ocurre, mapa del calor y zonas afectadas
  datos.html   Cada cuánto, décadas, esperas, intensidad, historia, ¿y si?, costos y método
  impacto.html Impacto productivo, educación, empleo e ingreso (sección propia) + descargas
Cada página carga solo el JavaScript que usa.
"""
import json
import re
from pathlib import Path

SITE = Path(__file__).resolve().parents[1] / "site"
FUENTE = SITE / "fuente.html"
if not FUENTE.exists():
    FUENTE.write_text((SITE / "index.html").read_text())
src = FUENTE.read_text()

head = src[: src.index("<body>")]
cuerpo = src[src.index("<body>") + len("<body>"): src.index("<main>")]
hero = cuerpo[cuerpo.index('<header class="hero">'): cuerpo.index("</header>") + len("</header>")]
boton_tema = cuerpo[: cuerpo.index('<header class="hero">')]
pie = src[src.index("<footer>"): src.index("</footer>") + len("</footer>")]
_obs = json.loads((SITE / "data" / "observado.json").read_text())
_n = _obs["inicio"] * 12 + len(_obs["n34"]) - 1
_MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "setiembre", "octubre", "noviembre", "diciembre"]
pie = pie.replace('<span id="f-fecha"></span>', f'<span id="f-fecha">{_MESES[_n % 12]} de {_n // 12}</span>')
tema_js = re.search(r"<script>\n\(\(\) => \{.*?</script>", src, re.S).group(0)
secciones = dict(re.findall(r'(<section id="([a-z]+)">.*?</section>)', src, re.S)[i][::-1] for i in range(len(re.findall(r'<section id="([a-z]+)">', src))))
VERSION = "55"

PAGINAS = {
    "index.html": {
        "titulo": "¿Cada cuánto vuelve El Niño? · Perú 2046",
        "hero": True,
        "secciones": ["real", "futuros", "verano", "caminos", "catastrofe", "recuperar", "ahora", "conclusion", "descargas"],
        "js": ["app", "verano"],
    },
    "mapa.html": {
        "titulo": "El calor del Pacífico, mes a mes · Perú 2046",
        "secciones": ["calor", "como", "zonas"],
        "js": ["oceano", "calor", "mapa"],
        "intro": ("Mapa del calor", "Cómo se mueve el agua caliente por el Pacífico, desde 1970 hasta futuros simulados, y a quién golpea."),
    },
    "datos.html": {
        "titulo": "Datos, historia y método · Perú 2046",
        "secciones": ["respuesta", "decadas", "reloj", "aumenta", "historia", "ysi", "costo", "metodo"],
        "js": ["app", "ysi"],
        "intro": ("Datos e historia", "Cada cuánto vuelve El Niño según los datos, si está aumentando, qué se advirtió y cómo se hizo esta página."),
    },
    "impacto.html": {
        "titulo": "Impacto en el Perú: producción, educación, empleo e ingreso · Perú 2046",
        "secciones": ["descargas", "riesgo", "migracion", "impacto"],
        "js": ["impacto", "riesgo", "migracion"],
        "intro": ("Impacto en el Perú", "Qué le hace El Niño a la producción, la educación, el empleo y el ingreso, según los Niños ya ocurridos, y qué implicaría cada escenario."),
    },
}

PAGINAS["plan.html"] = {
    "titulo": "Plan de mitigación: qué hacer en 2027 y de 2028 en adelante · Perú 2046",
    "secciones": ["mitigacion", "quedarse"],
    "js": ["mitigacion", "quedarse"],
    "intro": ("Plan de mitigación", "Por departamento, ciudad y distrito: qué peligros vienen, qué puede faltar (agua, alimentos, salud) y qué hacer en 2027 y de 2028 en adelante. Y la pregunta difícil: ¿quedarse o reubicarse?"),
}

SECCIONES_EXTRA = {
    "mitigacion": '''<section id="mitigacion">
  <h2>Plan de mitigación por departamento, ciudad y distrito</h2>
  <p class="intro">Una síntesis ciudadana, no el plan oficial: junta los escenarios de riesgo de CENEPRED, las proyecciones de esta página y lo que anunciaron ENFEN, MIDAGRI, Sunass, MINSA y PRODUCE. Elige un departamento para ver sus peligros en 2027, los distritos más afectados de cada ciudad, qué puede faltar y qué hacer ahora y después.</p>
  <p class="descargas"><a class="desc" href="pdf/plan-mitigacion.pdf" download><b>Plan de mitigación (PDF)</b><span>41 páginas · 19 departamentos</span></a></p>
  <div id="mit-nacional"></div>
  <div class="mit-deps" id="mit-deps"></div>
  <div id="mit-dep" aria-live="polite"><p class="nota">Cargando…</p></div>
  <p class="nota" id="mit-adv"></p>
  <p class="nota">Método y fuentes: <a href="https://github.com/unimauro/nino-2046/blob/main/docs/mitigacion.md">docs/mitigacion.md</a>. Para decisiones: ENFEN, SENAMHI, CENEPRED, INDECI y tu gobierno regional.</p>
</section>''',
    "quedarse": '''<section id="quedarse">
  <h2>¿Quedarse o reubicarse si los Niños fuertes vienen más seguido?</h2>
  <p class="intro">Un análisis costo-beneficio simple y a la vista: cuánto cuesta en 30 años no hacer nada, protegerse o mudarse, con la frecuencia de Niños fuertes de siempre y con la de «si no se hace nada».</p>
  <div id="qd-cont"><p class="nota">Cargando…</p></div>
</section>''',
    "descargas": '''<section id="descargas">
  <h2>Descargas: informes y videos</h2>
  <p class="intro">Un informe en PDF por cada escenario y videos narrados, listos para compartir. Los escenarios son supuestos, no pronósticos; cada PDF lo dice en la portada.</p>
  <figure class="video-dest">
    <video controls playsinline preload="none" poster="video/muestras/nino-2026-2027-futuro.jpg" src="video/nino-2026-2027-futuro.mp4"></video>
    <figcaption><b>El Niño 2026-27: de enero 2026 a mayo 2027.</b> Hasta noviembre, lo medido por NOAA; de diciembre a mayo, la simulación del escenario «si la tendencia sigue» (400 futuros). La costa del Perú en esos meses se estima con lo que pasó en 1983, 1998, 2016 y 2024 (ver «Verano 2027»). Muestra cuánto se calienta el mar y en qué porcentaje de los futuros El Niño ya terminó: según el modelo, en mayo de 2027 terminó en 42 % y sigue fuerte en 18 %. Es una simulación, no un pronóstico: el oficial es el de ENFEN y NOAA. <a href="video/nino-2026-2027-futuro.mp4" download>Descargar MP4 vertical</a></figcaption>
  </figure>
  <div class="descargas">
    <a class="desc" href="pdf/plan-mitigacion.pdf" download><b>Plan de mitigación por región</b><span>PDF · 41 páginas · 2027 y 2028 en adelante</span></a>
    <a class="desc video" href="video/nino-2026-2027-futuro.mp4" download><b>Video: El Niño hasta mayo 2027</b><span>MP4 · vertical · medido + simulado</span></a>
    <a class="desc" href="pdf/hoy.pdf" download><b>El Niño 2026-27, hoy</b><span>PDF · situación y cifras con su fuente</span></a>
    <a class="desc" href="pdf/escenario-hist.pdf" download><b>Promedio 1950-2025</b><span>PDF · escenario base</span></a>
    <a class="desc" href="pdf/escenario-tend.pdf" download><b>Si no se hace nada</b><span>PDF · escenario por defecto</span></a>
    <a class="desc" href="pdf/escenario-cambia.pdf" download><b>Si el mundo cambia</b><span>PDF · emisiones bajas, 1.5-2 °C</span></a>
    <a class="desc" href="pdf/escenario-tend2.pdf" download><b>Tendencia acelerada ×2</b><span>PDF · escenario alarmista</span></a>
    <a class="desc" href="pdf/escenario-cat.pdf" download><b>Catastrófico</b><span>PDF · un Niño fuerte cada 3-4 años</span></a>
    <a class="desc" href="pdf/escenario-cat2.pdf" download><b>Catastrófico hasta 2060</b><span>PDF · y luego baja</span></a>
    <a class="desc video" href="video/temperatura-real.mp4" download><b>Video: en temperatura real</b><span>MP4 · vertical · 1950-2100</span></a>
    <a class="desc video" href="video/pacifico-1970-2026.mp4" download><b>Video: el Pacífico 1970-2026</b><span>MP4 · 16:9</span></a>
    <a class="desc video" href="video/nino-2026-vertical.mp4" download><b>Video: El Niño 2026-27</b><span>MP4 · vertical para WhatsApp</span></a>
    <a class="desc video" href="video/comparacion-1997-2026.mp4" download><b>Video: 1997-98 frente a 2026</b><span>MP4 · 16:9</span></a>
    <a class="desc video" href="video/planeta-1970-2026.mp4" download><b>Video: el planeta 1970-2026</b><span>MP4 · 16:9</span></a>
  </div>
  <p class="nota">Si un archivo todavía no está disponible, el enlace no descargará nada: los informes y videos se generan con los datos más recientes y se publican por partes.</p>
</section>''',
    "riesgo": '''<section id="riesgo">
  <h2>Mapa de riesgo 2026-27: qué región, cuándo y qué ayuda</h2>
  <p class="intro">El Niño no golpea igual en todo el Perú ni al mismo tiempo: lluvias e inundaciones en la costa norte de enero a abril, sequía en la sierra sur de diciembre a marzo, dengue después de las lluvias y ríos muy bajos en la Amazonía hacia fines de 2027. Elige un mes y un peligro, y toca una región para ver qué ayuda planificar.</p>
  <div class="fila-ctrl"><span class="conmutador" id="riesgo-vista"><button data-v="dep" class="on">Por región</button><button data-v="dist">Por distrito (CENEPRED)</button></span><button class="btn sec" id="riesgo-zoom" type="button">Acercar a la región</button><span class="nota" id="riesgo-estado"></span></div>
  <div class="chips mini" id="riesgo-meses" aria-label="Mes"></div>
  <div class="chips" id="riesgo-pd" aria-label="Peligro por distrito" hidden></div>
  <div class="chips" id="riesgo-peligros" aria-label="Peligro"></div>
  <div class="riesgo-grid">
    <div class="lienzo-caja riesgo-mapa" id="riesgo-caja"><canvas id="c-riesgo" aria-label="Mapa del Perú por departamento coloreado según el nivel de riesgo del mes elegido"></canvas></div>
    <div class="riesgo-lado">
      <label class="r-sel">Región: <select id="riesgo-dep"></select></label>
      <div id="riesgo-ficha" aria-live="polite"></div>
    </div>
  </div>
  <div class="riesgo-ley" id="riesgo-ley"></div>
  <div id="riesgo-lista"></div>
  <div id="riesgo-lecciones"></div>
  <details class="r-como"><summary>Cómo se calculó cada nivel</summary><ul class="linea" id="riesgo-reglas"></ul>
  <p class="nota">Es una síntesis propia de proyecciones de esta página y de advertencias publicadas, no el pronóstico oficial. Para decisiones: ENFEN, SENAMHI, CENEPRED e INDECI. La vista por región es una síntesis propia por mes. La vista por distrito usa los escenarios de riesgo de CENEPRED: lluvias asociadas a El Niño (junio 2026), lluvias de enero a marzo de 2027 (octubre 2026), déficit hídrico 2026-27 y heladas y friaje (2024), con población 2020 y pobreza 2018 del INEI. Límites distritales del INEI 2025. Un escenario de riesgo no es un pronóstico de daño. Detalle en <a href="https://github.com/unimauro/nino-2046/blob/main/docs/riesgo_distritos.md">docs/riesgo_distritos.md</a>. Acciones y programas: fuentes oficiales (CENEPRED, INDECI, MEF, ENFEN, OPS/OMS, Defensoría) y, donde se indica, prensa. Detalle en <a href="https://github.com/unimauro/nino-2046/blob/main/docs/plan_ayuda.md">docs/plan_ayuda.md</a>.</p></details>
</section>''',
    "migracion": '''<section id="migracion">
  <h2>¿Habrá que planificar ciudades nuevas por el clima?</h2>
  <p class="intro">Cuando un pueblo queda en zona de riesgo que no se puede reducir, la ley permite mudarlo. Pero en el Perú las reubicaciones tras los Niños han salido mal: obras paradas, casas en zonas que se vuelven a inundar y familias que regresan. Aquí, lo que proyectan los estudios, lo que ya pasó y qué habría que planificar. Ojo: un damnificado no es un migrante; la mayoría se queda o vuelve.</p>
  <div id="mig-cont"><p class="nota">Cargando…</p></div>
</section>''',
    "impacto": '''<section id="impacto">
  <h2>¿Qué le hace El Niño al Perú?</h2>
  <p class="intro">Cuatro dimensiones del riesgo, con lo que ya pasó en 1982-83, 1997-98, 2017 y 2023. Cada cifra lleva su fuente y su estado: verificado, referencial o sin dato.</p>
  <div class="conmutador" id="imp-dim" role="tablist"></div>
  <div id="imp-cont" aria-live="polite"><p class="nota">Cargando datos de impacto…</p></div>
  <div id="imp-esc-socio"></div>
</section>''',
}

# marca en el índice la sección que se está leyendo
ESPIA = """<script>
(() => {
  const enl = [...document.querySelectorAll('.indice a')];
  const mapa = new Map(enl.map((a) => [a.getAttribute('href').slice(1), a]));
  const marcar = (id) => enl.forEach((a) => a.classList.toggle('activo', a === mapa.get(id)));
  marcar(enl[0] && enl[0].getAttribute('href').slice(1));
  const obs = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) marcar(e.target.id); }), { rootMargin: '-30% 0px -60% 0px' });
  mapa.forEach((_, id) => { const s = document.getElementById(id); if (s) obs.observe(s); });
})();
</script>"""

NAV_PAGINAS = [("index.html", "Inicio y simulaciones"), ("mapa.html", "Mapa del calor"), ("datos.html", "Datos e historia"), ("impacto.html", "Impacto en el Perú"), ("plan.html", "Plan de mitigación")]


def nav(actual, secciones):
    pags = "".join(f'<a href="{p}"{" aria-current=\"page\"" if p == actual else ""}>{n}</a>' for p, n in NAV_PAGINAS)
    nombres = {"futuros": "Futuros", "catastrofe": "¿Catastrófico?", "recuperar": "Recuperación", "ahora": "Hoy", "conclusion": "Conclusión",
               "descargas": "Descargas", "calor": "Mapa del calor", "como": "Cómo ocurre", "zonas": "Zonas", "respuesta": "Cada cuánto",
               "decadas": "Décadas", "reloj": "Esperas", "aumenta": "¿Aumenta?", "historia": "¿Se advirtió?", "ysi": "¿Y si…?", "costo": "Costos",
               "metodo": "Método", "impacto": "Impacto", "verano": "Verano 2027", "caminos": "2050 y 2070", "riesgo": "Mapa de riesgo", "real": "Temperatura real", "migracion": "Migración y agua", "mitigacion": "Plan por región", "quedarse": "¿Quedarse o mudarse?"}
    anclas = "".join(f'<a href="#{s}">{nombres.get(s, s)}</a>' for s in secciones)
    return (f'<header class="barra"><div class="arriba"><a class="marca" href="index.html">El Niño y su impacto</a>'
            f'<nav class="paginas" aria-label="Páginas">{pags}</nav><a class="apoya" href="#apoyo" title="Apoya este trabajo">💛<span> Apoya</span></a>{boton_tema.strip()}</div>'
            f'<nav class="indice" aria-label="Secciones de esta página"><div class="indice-in">{anclas}</div></nav></header>')


def construir(nombre, cfg):
    h = re.sub(r"<title>.*?</title>", f"<title>{cfg['titulo']}</title>", head)
    h = re.sub(r'href="(css/estilo\.css)\?v=\d+"', rf'href="\1?v={VERSION}"', h)
    partes = [h, "<body>", nav(nombre, cfg["secciones"])]
    if cfg.get("hero"):
        partes.append(hero)
    partes.append("<main>")
    if not cfg.get("hero"):
        t, d = cfg["intro"]  # título para lectores de pantalla y buscadores; la página arranca directo en su primera sección
        partes.append(f'<h1 class="solo-lector">{t}: {d}</h1>')
    for s in cfg["secciones"]:
        partes.append(SECCIONES_EXTRA.get(s) or secciones[s])
    partes.append("</main>")
    partes.append(pie)
    partes.append(tema_js)
    partes.append(ESPIA)
    partes.append('''<script>
(() => { const b = document.getElementById("yape-btn"), x = document.getElementById("yape-box"); if (!b || !x) return;
  const abrir = (si) => { x.hidden = !si; b.setAttribute("aria-expanded", String(si)); };
  b.onclick = () => abrir(x.hidden);
  document.querySelectorAll('a[href="#apoyo"]').forEach((a) => a.addEventListener("click", () => abrir(true)));
})();
</script>''')
    for j in cfg["js"]:
        partes.append(f'<script type="module" src="js/{j}.js?v={VERSION}"></script>')
    partes.append(f'<script type="module" src="js/asistente.js?v={VERSION}"></script>')
    partes.append(f'<script type="module" src="js/audio.js?v={VERSION}"></script>')
    partes.append("</body>\n</html>\n")
    (SITE / nombre).write_text("\n\n".join(partes))
    print(nombre, len(cfg["secciones"]), "secciones")


for n, c in PAGINAS.items():
    construir(n, c)
