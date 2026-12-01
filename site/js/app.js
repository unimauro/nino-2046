import { crearRng, simular, media3, eventos, mediana, NOMBRE, NIVEL, tendencia } from "./modelo.js";

// En páginas que no tienen una sección, $ devuelve un objeto inerte que acepta cualquier uso sin fallar.
const NULO = new Proxy(function () {}, { get: (t, k) => (k === Symbol.toPrimitive ? () => "" : k === "checked" || k === "hidden" ? false : NULO), set: () => true, apply: () => NULO });
const $ = (s, r = document) => r.querySelector(s) || NULO;
const existe = (s) => !!document.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const COLOR = ["#fde68a", "#fb923c", "#ef4444", "#f0abfc"];
const TENUE = "#93a7b8", TINTA = "#e8eef4", BORDE = "#1c3549", FRIO = "#38bdf8";
const FUENTE = "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif";
const f1 = (v) => v.toLocaleString("es-PE", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const pct = (v) => Math.round(v * 100) + " %";
const quieto = matchMedia("(prefers-reduced-motion: reduce)").matches;

const [obs, mod, BASE] = await Promise.all(["data/observado.json", "data/modelo.json", "data/base_calor.json"].map((u) => fetch(u).then((r) => r.json())));
const P = mod.parametros;
const T0F = mod.inicio_futuro.anio + mod.inicio_futuro.mes / 12; // primer mes simulado
const FIN = 2101, MESES = Math.round((FIN - T0F) * 12), N = 400, HOY = T0F;
const ANIOS_F = FIN - 2027;

const ESC = {
  menos: { nombre: "Menos variable (−9 %)", k: 0.88, nota: "Supuesto: el Pacífico se vuelve 9 % menos variable, como proyectan algunos estudios para un calentamiento fuerte o ya estabilizado (Wengel et al. 2021; Callahan et al. 2021). El signo del cambio no está resuelto." },
  hist: { nombre: "Promedio 1950-2025", k: 1, nota: "El Pacífico se comporta como el promedio de 1950 a 2025. Es la calibración del modelo, pero queda por debajo de lo observado en las últimas décadas." },
  inter: { nombre: "Como las últimas décadas (+9 %)", k: mod.escala_ruido["1.5"], nota: "El Pacífico sigue tan variable como desde 1990: entre 5 % y 15 % más que el promedio 1950-2025, según la ventana que se mida. También es del orden de lo que promedian los modelos climáticos para este siglo." },
  altas: { nombre: "Si sigue subiendo (+17 %)", k: mod.escala_ruido["2.0"], nota: "Supuesto: la variabilidad sigue subiendo hasta 17 % sobre el promedio 1950-2025, algo más que los últimos 30 años con 2026 incluido. Es una cota alta, no la proyección central." },
  tend: { nombre: "Si no se hace nada: la tendencia sigue (por defecto)", k: null, nota: "" },
  cambia: { nombre: "Si el mundo cambia (1.5-2 °C)", k: null, nota: "" },
  tend2: { nombre: "Tendencia acelerada (×2)", k: null, nota: "" },
  cat: { nombre: "Catastrófico: un Niño fuerte cada 3-4 años", k: 2.5, nota: "Escenario de crisis, no proyección: la energía del Pacífico sube 2.5 veces sobre la calibración y se mantiene hasta 2100. En los 400 futuros de la página da un Niño fuerte cada 3.8 años y uno muy fuerte cada 4.8. Ningún estudio publicado lo proyecta; sirve para medir qué pasaría si El Niño fuerte se volviera casi permanente." },
  cat2: { nombre: "Catastrófico hasta 2060, luego baja", k: null, nota: "Escenario de crisis, no proyección: un Niño fuerte cada 3-4 años hasta 2060 y después la energía del Pacífico baja poco a poco hasta la variabilidad actual en 2100, como si el calentamiento se frenara." },
  estres: { nombre: "Prueba de estrés", k: 1.4, nota: "No es una proyección. Sube la energía del Pacífico más allá de lo que plantea la literatura para ver cuánto haría falta para tener un Niño fuerte cada pocos años." },
};
const estado = { unidad: "real", esc: "tend", destacado: 0, reg: "34", rec: 5, impEsc: "cat" };

// ---------- escenario "si la tendencia sigue" ----------
// La variabilidad (desviación estándar en ventanas de 30 años) se ajusta con una recta desde 1945
// y se prolonga hasta 2100. Se traduce a un multiplicador k(t) con la relación del propio modelo
// entre k y la desviación estándar (k = 1, 1.13, 1.26, 1.40 → +0 %, +9 %, +17 %, +25 %).
const TEND = tendencia(obs, mod, T0F, 1);
ESC.tend.k = TEND;
ESC.tend.nota = `Supuesto, no proyección: parte de la variabilidad actual (+9 % sobre el promedio 1950-2025) y sigue creciendo al ritmo observado desde 1945 (+${(TEND.pend * 1000).toFixed(1)} milésimas de °C por año): +${Math.round((TEND.rEn(2060) - 1) * 100)} % en 2060 y +${Math.round((TEND.rEn(2100) - 1) * 100)} % en 2100. Esa pendiente todavía no se distingue del azar con 156 años de datos y ninguna proyección publicada respalda prolongarla: es lo que pasaría si nada la frena.`;
ESC.tend2.k = tendencia(obs, mod, T0F, 2);
// "Si el mundo cambia": emisiones bajas (Acuerdo de París). Calibrado con Wang et al. 2017 (Nature Climate Change 7:568):
// aun estabilizando en 1.5 °C, los Niños extremos se duplican hacia 2050 y siguen subiendo despacio (≈ +40 % en un siglo).
// En el modelo: duplicar los muy fuertes del promedio 1950-2025 ≈ k 1.27; +20 % más hacia 2100 ≈ k 1.40.
ESC.cambia.k = Object.assign((m) => { const a = T0F + m / 12, k0 = mod.escala_ruido["1.5"]; return a <= 2050 ? k0 + (1.27 - k0) * Math.max(0, a - 2027) / 23 : 1.27 + (0.13 * (a - 2050)) / 50; }, { id: "cambia" });
ESC.cambia.nota = "Supuesto calibrado con la literatura, no pronóstico: el mundo baja sus emisiones y el calentamiento se estabiliza entre 1.5 y 2 °C. Aun así, según Wang et al. (2017), los Niños extremos se duplican hacia 2050 porque el océano sigue ajustándose, y después suben despacio. Cambiar el consumo no evita lo que ya viene hasta 2050: evita que siga escalando después. Ojo: Wang et al. definen los Niños extremos por lluvia; aquí se traslada a temperatura como supuesto, y hacia 2050 la variabilidad supera la cota de +17 % de los escenarios fijos.";
ESC.cat2.k = Object.assign((m) => { const a = T0F + m / 12; return a <= 2060 ? 2.5 : 2.5 + (mod.escala_ruido["1.5"] - 2.5) * Math.min(1, (a - 2060) / 40); }, { id: "cat2" });
ESC.tend2.nota = `Supuesto más alarmista, no proyección: la variabilidad crece al doble del ritmo observado desde 1945: +${Math.round((ESC.tend2.k.rEn(2060) - 1) * 100)} % en 2060 y +${Math.round((ESC.tend2.k.rEn(2100) - 1) * 100)} % en 2100. Sirve para ver qué pasaría si el calentamiento acelera el cambio; ningún estudio publicado lo proyecta.`;
const idK = (k) => (typeof k === "function" ? k.id : k.toFixed(3));

// ---------- simulación (con caché por nivel de energía) ----------
const cacheF = new Map(), cacheL = new Map();
function futuros(k) {
  const id = idK(k);
  if (cacheF.has(id)) return cacheF.get(id);
  const rng = crearRng(20261130), ini = mod.estados_iniciales, corridas = [];
  for (let i = 0; i < N; i++) {
    const [T0, h0] = ini[i % ini.length];
    const x = media3(simular(P, k, MESES, mod.inicio_futuro.mes, T0, h0, rng));
    corridas.push({ x, ev: eventos(x, T0F) });
  }
  cacheF.set(id, corridas);
  return corridas;
}
function esperasLargas(k) {
  const id = idK(k);
  if (cacheL.has(id)) return cacheL.get(id);
  if (typeof k === "function") { // escenario que cambia: esperas dentro de los 400 futuros 2027-2100
    const g = [];
    for (const { ev } of futuros(k)) { let ant = null; for (const e of ev) if (e.pico >= 1.5 && !e.abierto) { if (ant !== null) g.push(e.pico_t - ant); ant = e.pico_t; } }
    cacheL.set(id, g); return g;
  }
  const A = 40000, x = media3(simular(P, k, A * 12, 0, 0, 0, crearRng(77)));
  const g = []; let ant = null;
  for (const e of eventos(x, 0)) if (e.pico >= 1.5) { if (ant !== null) g.push(e.pico_t - ant); ant = e.pico_t; }
  cacheL.set(id, g);
  return g;
}
const cache3 = new Map();
function cada3(k) { // cada cuántos años el modelo produce un pico trimestral de +3 °C o más
  const id = idK(k);
  if (typeof k === "function" && !cache3.has(id)) { const n = futuros(k).reduce((s, f) => s + f.ev.filter((e) => !e.abierto && e.pico >= 3).length, 0); cache3.set(id, (N * ANIOS_F) / Math.max(1, n)); }
  if (!cache3.has(id)) { const A = 60000, x = media3(simular(P, k, A * 12, 0, 0, 0, crearRng(31))); cache3.set(id, A / Math.max(1, eventos(x, 0).filter((e) => e.pico >= 3).length)); }
  return cache3.get(id);
}
function enCurso(k) { // cómo termina, en cada futuro, el Niño que hoy está en curso
  const o = obs.eventos34.find((e) => e.en_curso), c = futuros(k).map((f) => f.ev.find((e) => e.abierto)).filter(Boolean);
  const pico = c.map((e) => Math.max(e.pico, o ? o.pico : 0)).sort((a, b) => a - b), fin = c.map((e) => e.fin).sort((a, b) => a - b), q = (v, p) => v[Math.floor(v.length * p)];
  return { o, pico: [q(pico, 0.1), q(pico, 0.5), q(pico, 0.9)], fin: [q(fin, 0.1), q(fin, 0.5), q(fin, 0.9)] };
}
function resumen(k) {
  const c = futuros(k);
  let nF = 0, nMF = 0, conMF46 = 0; const hasta46 = [];
  for (const { ev } of c) {
    const nuevos = ev.filter((e) => !e.abierto);
    nF += nuevos.filter((e) => e.pico >= 1.5).length;
    nMF += nuevos.filter((e) => e.pico >= 2).length;
    hasta46.push(nuevos.filter((e) => e.pico >= 1.5 && e.pico_t < 2047).length);
    if (nuevos.some((e) => e.pico >= 2 && e.pico_t < 2047)) conMF46++;
  }
  hasta46.sort((a, b) => a - b);
  return { cadaF: (N * ANIOS_F) / nF, cadaMF: (N * ANIOS_F) / nMF, pMF46: conMF46 / N,
    med46: hasta46[N >> 1], p10: hasta46[Math.floor(N * 0.1)], p90: hasta46[Math.floor(N * 0.9)] };
}
function recuperacion(k, R) {
  const c = futuros(k);
  let g50 = 0, g100 = 0, enRec = 0;
  for (const { ev } of c) {
    const t = ev.filter((e) => e.pico >= 1.5).map((e) => e.pico_t);
    let a50 = false, a100 = false, cubierto = 0, finPrev = 2027;
    for (let i = 0; i < t.length; i++) {
      if (i > 0 && t[i] - t[i - 1] < R) { a100 = true; if (t[i] < 2051) a50 = true; }
      const ini = Math.max(t[i], finPrev), fin = Math.min(t[i] + R, FIN);
      if (fin > ini) { cubierto += fin - ini; finPrev = fin; }
    }
    g50 += a50; g100 += a100; enRec += cubierto / ANIOS_F;
  }
  return { p50: g50 / N, p100: g100 / N, enRec: enRec / N };
}
const cacheB = new Map();
// Por año: percentiles 10/50/90 del Niño más fuerte en la década centrada en ese año, en los 400 futuros.
// No cuenta el Niño que hoy está en curso: así se ve qué pasa con los siguientes.
function bandaAnual(k) {
  const id = idK(k);
  if (cacheB.has(id)) return cacheB.get(id);
  const c = futuros(k), rec = obs.eventos34.find((e) => e.en_curso)?.pico ?? Math.max(...obs.eventos34.map((e) => e.pico));
  const nuevos = c.map((f) => f.ev.filter((e) => !e.abierto));
  const filas = [];
  for (let a = 2031; a <= 2096; a++) {
    const mx = nuevos.map((ev) => Math.max(0, ...ev.filter((e) => e.pico_t >= a - 5 && e.pico_t < a + 5).map((e) => e.pico))).sort((x, y) => x - y);
    filas.push({ a, p10: mx[Math.floor(N * 0.1)], p50: mx[N >> 1], p90: mx[Math.floor(N * 0.9)] });
  }
  const prob = (a, b) => nuevos.filter((ev) => ev.some((e) => e.pico_t >= a && e.pico_t < b && e.pico > rec)).length / N;
  const r = { filas, rec, p1: prob(2027, 2051), p2: prob(2051, 2101) }; cacheB.set(id, r); return r;
}
// ---------- temperatura real: normal del mes + base de calentamiento + anomalía simulada ----------
// La anomalía se mide contra una base móvil que absorbe el calentamiento de fondo (Paul Maquet lo señaló):
// aquí se lo devuelve. Base observada: tendencia 1950-2025; base futura: 0.8 × calentamiento global del IPCC.
const ESC_BASE = { tend: "nada", tend2: "nada", altas: "nada", estres: "nada", cat: "nada", cat2: "nada", cambia: "cambia" };
const interp = (pts, x) => { if (x <= pts[0][0]) return pts[0][1]; for (let i = 1; i < pts.length; i++) if (x <= pts[i][0]) { const [a, va] = pts[i - 1], [b, vb] = pts[i]; return va + ((vb - va) * (x - a)) / (b - a); } return pts[pts.length - 1][1]; };
function baseEn(a, tipo = "obs", reg = "n34") {
  const obsB = (x) => (BASE[reg].tendencia_decada / 10) * (x - 2005);
  if (tipo === "obs" || a <= 2026) return obsB(Math.min(a, tipo === "obs" ? a : 2026));
  return obsB(2026) + BASE.meta.ratio_mar_global * (interp(BASE.gsat[tipo], a) - interp(BASE.gsat[tipo], 2026));
}
const cacheReal = new Map();
function realDecadas(k, tipo) { // pico más caliente (temperatura real) de cada década en los 400 futuros
  const clave = idK(k) + tipo; if (cacheReal.has(clave)) return cacheReal.get(clave);
  const c = futuros(k), mes0 = mod.inicio_futuro.mes, dec = [], cl = BASE.n34.clim;
  for (let d0 = 2027; d0 + 10 <= 2101; d0 += 10) dec.push({ a0: d0, a1: Math.min(d0 + 10, 2101), v: [] });
  const sup = { 2050: 0, 2070: 0, 2100: 0 };
  for (const f of c) {
    const mx = dec.map(() => -99); let primero = null;
    for (let m = 0; m < f.x.length; m++) {
      const a = T0F + m / 12, v = cl[(mes0 + m) % 12] + baseEn(a, tipo) + f.x[m] + BASE.meta.ajuste_modelo;
      const i = Math.floor((a - 2027) / 10); if (i >= 0 && i < dec.length && v > mx[i]) mx[i] = v;
      if (primero === null && v > BASE.n34.picos.find((p) => p[0] === 2026)[1]) primero = a;
    }
    mx.forEach((v, i) => dec[i].v.push(v));
    for (const y of [2050, 2070, 2100]) if (primero !== null && primero < y) sup[y]++;
  }
  const q = (v, p) => [...v].sort((x, y) => x - y)[Math.floor(v.length * p)];
  const r = { dec: dec.map((d) => ({ a0: d.a0, a1: d.a1, p10: q(d.v, 0.1), p50: q(d.v, 0.5), p90: q(d.v, 0.9) })), sup: Object.fromEntries(Object.entries(sup).map(([y, n]) => [y, n / N])) };
  cacheReal.set(clave, r); return r;
}
const tipoBase = (id) => ESC_BASE[id] || "obs";
const REC_REAL = () => BASE.n34.picos.find((p) => p[0] === 2026)[1];
// Por futuro: mes más caliente (temperatura real) de cada año 2027-2100, sin contar el Niño que hoy está en curso.
const cacheRA = new Map();
function realAnual(k, tipo) {
  const clave = idK(k) + tipo; if (cacheRA.has(clave)) return cacheRA.get(clave);
  const cl = BASE.n34.clim, mes0 = mod.inicio_futuro.mes;
  const r = futuros(k).map((f) => {
    const desde = f.ev.find((e) => e.abierto)?.fin ?? T0F, mx = new Array(FIN - 2027).fill(-99);
    for (let m = 0; m < f.x.length; m++) {
      const a = T0F + m / 12; if (a < desde) continue;
      const v = cl[(mes0 + m) % 12] + baseEn(a, tipo) + f.x[m] + BASE.meta.ajuste_modelo, i = Math.floor(a) - 2027;
      if (i >= 0 && i < mx.length && v > mx[i]) mx[i] = v;
    }
    return mx;
  });
  cacheRA.set(clave, r); return r;
}
const cacheBR = new Map();
function bandaReal(k, tipo) { // como bandaAnual, pero en temperatura real
  const clave = idK(k) + tipo; if (cacheBR.has(clave)) return cacheBR.get(clave);
  const A = realAnual(k, tipo), rec = REC_REAL(), filas = [];
  const mxEn = (mx, a, b) => { let v = -99; for (let y = Math.max(a, 2027); y < Math.min(b, FIN); y++) v = Math.max(v, mx[y - 2027]); return v; };
  for (let a = 2031; a <= 2096; a++) { const v = A.map((mx) => mxEn(mx, a - 5, a + 5)).sort((x, y) => x - y); filas.push({ a, p10: v[Math.floor(N * 0.1)], p50: v[N >> 1], p90: v[Math.floor(N * 0.9)] }); }
  const prob = (a, b) => A.filter((mx) => mxEn(mx, a, b) > rec).length / N;
  const r = { filas, rec, p1: prob(2027, 2051), p2: prob(2051, 2101), mxEn, A }; cacheBR.set(clave, r); return r;
}
const kActual = () => ESC[estado.esc].k;
const destacada = () => futuros(kActual())[estado.destacado % N];

// ---------- utilidades de lienzo ----------
const lienzos = [];
function lienzo(id, dibujar) {
  if (!existe(id)) return { c: NULO, w: 0, h: 0, pintar() {}, falta: true };
  const c = $(id), ctx = c.getContext("2d");
  const o = { c, ctx, w: 0, h: 0, pintar() { if (o.w) { ctx.setTransform(o.dpr, 0, 0, o.dpr, 0, 0); ctx.clearRect(0, 0, o.w, o.h); dibujar(ctx, o.w, o.h); marca(ctx, o.w, o.h); } } };
  new ResizeObserver(() => {
    const r = c.parentElement.getBoundingClientRect();
    o.dpr = Math.min(devicePixelRatio || 1, 2.5); o.w = r.width; o.h = r.height;
    c.width = Math.round(r.width * o.dpr); c.height = Math.round(r.height * o.dpr);
    o.pintar();
  }).observe(c.parentElement);
  lienzos.push(o);
  return o;
}
function marca(ctx, w, h) { ctx.save(); ctx.globalAlpha = 0.55; texto(ctx, "unimauro.github.io", w - 6, h - 5, { alin: "right", tam: 9.5, color: TENUE }); ctx.restore(); }
function texto(ctx, s, x, y, { color = TENUE, tam = 11, alin = "left", peso = 400 } = {}) {
  ctx.font = `${peso} ${tam}px ${FUENTE}`; ctx.fillStyle = color; ctx.textAlign = alin; ctx.fillText(s, x, y);
}
function punto(ctx, x, y, r, nivel, hueco = false) {
  ctx.beginPath(); ctx.arc(x, y, r, 0, 7);
  if (hueco) { ctx.lineWidth = 1.6; ctx.strokeStyle = COLOR[nivel]; ctx.stroke(); }
  else { ctx.fillStyle = COLOR[nivel]; ctx.fill(); }
  if (nivel === 3) { ctx.beginPath(); ctx.arc(x, y, r + 2.5, 0, 7); ctx.lineWidth = 1; ctx.strokeStyle = COLOR[3] + "88"; ctx.stroke(); }
}

// ---------- 1. héroe: el pulso 1870 → 2100 (con acercamiento) ----------
const serieObs = obs.n34.map((v) => (v === null ? 0 : v));
let avance = quieto ? 1 : 0;
const LIM = [obs.inicio, FIN], MES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "set", "oct", "nov", "dic"];
const vista = { a: LIM[0], b: LIM[1], cursor: null };
const valorEn = (t) => (t < HOY ? serieObs[Math.round((t - obs.inicio) * 12)] : destacada().x[Math.round((t - T0F) * 12)]);
// temperatura real del mes t: normal del mes (1991-2020) + mar de fondo + anomalía (+ ajuste del modelo si es simulado)
const fondoEn = (t) => { const sim = t >= HOY; return BASE.n34.clim[((Math.round(t * 12) % 12) + 12) % 12] + baseEn(t, sim ? tipoBase(estado.esc) : "obs") + (sim ? BASE.meta.ajuste_modelo : 0); };
const fondoAnual = (t) => BASE.n34.clim.reduce((s, x) => s + x, 0) / 12 + baseEn(t, t >= HOY ? tipoBase(estado.esc) : "obs");
const enReal = () => estado.unidad === "real";
const heroe = lienzo("#c-hero", (ctx, w, h) => {
  const ml = 4, mr = 4, mt = 22, mb = 24, A0 = vista.a, A1 = vista.b, span = A1 - A0, completo = span > LIM[1] - LIM[0] - 1;
  const X = (t) => ml + ((t - A0) / span) * (w - ml - mr);
  const R = enReal(), Y = R ? (v) => mt + ((34.5 - v) / 11) * (h - mt - mb) : (v) => mt + ((4.0 - v) / 6.6) * (h - mt - mb);
  const vr = (t, v) => (R ? fondoEn(t) + v : v); // valor a dibujar
  const y0 = Y(0), xHoy = X(HOY), xLim = completo ? X(A0 + avance * span) : w - mr;
  const paso = span > 150 ? 20 : span > 70 ? 10 : span > 30 ? 5 : span > 12 ? 2 : 1, pxPaso = (paso / span) * w;
  ctx.lineWidth = 1; ctx.strokeStyle = BORDE;
  for (let a = Math.ceil(A0 / paso) * paso; a < A1; a += paso) {
    ctx.beginPath(); ctx.moveTo(X(a), mt); ctx.lineTo(X(a), h - mb); ctx.stroke();
    if (pxPaso > 38 || (a / paso) % 2 === 0) texto(ctx, a, X(a), h - 8, { alin: "center" });
  }
  if (R) {
    for (let v = 24; v <= 34; v += 2) { ctx.strokeStyle = BORDE; ctx.beginPath(); ctx.moveTo(ml, Y(v)); ctx.lineTo(w - mr, Y(v)); ctx.stroke(); texto(ctx, `${v}°`, ml + 2, Y(v) - 3, { tam: 10 }); }
  } else {
    ctx.setLineDash([3, 5]); ctx.strokeStyle = "#ef444477"; ctx.beginPath(); ctx.moveTo(ml, Y(1.5)); ctx.lineTo(w - mr, Y(1.5)); ctx.stroke(); ctx.setLineDash([]);
    texto(ctx, "fuerte: +1.5 °C", ml + 6, Y(1.5) - 5, { color: "#ef4444cc", tam: 10 });
    ctx.strokeStyle = "#ffffff33"; ctx.beginPath(); ctx.moveTo(ml, y0); ctx.lineTo(w - mr, y0); ctx.stroke();
  }

  const barras = (serie, t0, alfa) => { // modo real: cada mes, del mar de fondo a la temperatura (rojo arriba, azul abajo)
    const bw = Math.max(1, (w - ml - mr) / (span * 12) + 0.4), linea = [];
    ctx.save(); ctx.beginPath(); ctx.rect(ml, 0, Math.max(0, xLim - ml), h); ctx.clip(); ctx.globalAlpha = alfa;
    for (let i = 0; i < serie.length; i++) {
      const t = t0 + i / 12; if (t < A0 - 0.2 || t > A1 + 0.2) continue;
      const f = fondoEn(t), x = X(t), ya = Y(f), yv = Y(f + serie[i]);
      ctx.fillStyle = serie[i] >= 0 ? "#ef4444" : FRIO; ctx.fillRect(x - bw / 2, Math.min(ya, yv), bw, Math.abs(yv - ya)); linea.push([x, yv]);
    }
    ctx.globalAlpha = 1;
    if (span < 60 && linea.length > 1) { ctx.beginPath(); linea.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.strokeStyle = "#ffffffaa"; ctx.lineWidth = 1.2; ctx.stroke(); }
    ctx.restore();
  };
  const area = (pts, alfa) => {
    if (pts.length < 2) return;
    for (const [color, y, alto] of [["#ef4444", mt - 20, y0 - mt + 20], [FRIO, y0, h - y0]]) {
      ctx.save(); ctx.beginPath(); ctx.rect(ml, y, Math.max(0, xLim - ml), alto); ctx.clip();
      ctx.beginPath(); ctx.moveTo(pts[0][0], y0); for (const [x, yy] of pts) ctx.lineTo(x, yy); ctx.lineTo(pts[pts.length - 1][0], y0); ctx.closePath();
      ctx.globalAlpha = alfa; ctx.fillStyle = color; ctx.fill(); ctx.restore();
    }
    if (span < 60) {
      ctx.save(); ctx.beginPath(); ctx.rect(ml, 0, Math.max(0, xLim - ml), h); ctx.clip();
      ctx.beginPath(); pts.forEach(([x, yy], i) => (i ? ctx.lineTo(x, yy) : ctx.moveTo(x, yy)));
      ctx.strokeStyle = "#ffffffaa"; ctx.lineWidth = 1.2; ctx.stroke(); ctx.restore();
    }
  };
  const visibles = (serie, t0) => { const p = []; for (let i = 0; i < serie.length; i++) { const t = t0 + i / 12; if (t >= A0 - 0.2 && t <= A1 + 0.2) p.push([X(t), Y(serie[i])]); } return p; };
  const d = destacada();
  if (R) {
    barras(serieObs, obs.inicio, 0.85); barras(d.x, T0F, 0.25);
    ctx.save(); ctx.beginPath(); ctx.rect(ml, 0, Math.max(0, xLim - ml), h); ctx.clip();
    ctx.beginPath(); for (let t = Math.max(A0, LIM[0]), i = 0; t <= A1; t += Math.max(0.25, span / 300), i++) (i ? ctx.lineTo(X(t), Y(fondoAnual(t))) : ctx.moveTo(X(t), Y(fondoAnual(t))));
    ctx.strokeStyle = "#e2e8f0"; ctx.lineWidth = 1.6; ctx.setLineDash([5, 4]); ctx.stroke(); ctx.setLineDash([]);
    if (span > 60) texto(ctx, "mar de fondo (promedio del año)", X(Math.min(A1, 2100)) - 4, Y(fondoAnual(Math.min(A1, 2100))) + 14, { color: "#e2e8f0", alin: "right", tam: 10 });
    ctx.restore();
  } else {
    area(visibles(serieObs, obs.inicio), 0.85);
    area(visibles([serieObs[serieObs.length - 1], ...d.x], T0F - 1 / 12), 0.22);
  }
  { // rango de los 400 futuros (pico de cada año) y récord de 2026
    const B = R ? bandaReal(kActual(), tipoBase(estado.esc)) : bandaAnual(kActual()), vis = B.filas.filter((f) => f.a + 0.5 >= A0 && f.a - 0.5 <= A1);
    ctx.save(); ctx.beginPath(); ctx.rect(ml, 0, Math.max(0, xLim - ml), h); ctx.clip();
    if (vis.length > 1) {
      const linea = (campo) => { ctx.beginPath(); vis.forEach((f, i) => (i ? ctx.lineTo(X(f.a), Y(f[campo])) : ctx.moveTo(X(f.a), Y(f[campo])))); };
      linea("p90"); [...vis].reverse().forEach((f) => ctx.lineTo(X(f.a), Y(f.p10))); ctx.closePath(); ctx.fillStyle = "#fbbf242e"; ctx.fill();
      linea("p50"); ctx.strokeStyle = "#fbbf24"; ctx.lineWidth = 2; ctx.stroke();
      const u = vis[vis.length - 1]; if (span > 60) texto(ctx, R ? "mes más caliente de cada década" : "Niño más fuerte de cada década", X(u.a) - 4, Y(u.p10) + 14, { color: "#fbbf24", alin: "right", tam: 10.5, peso: 600 });
    }
    const xr0 = Math.max(ml, X(2026.5));
    if (xr0 < w - mr) {
      ctx.setLineDash([6, 4]); ctx.strokeStyle = "#f0abfc"; ctx.lineWidth = 1.4; ctx.beginPath(); ctx.moveTo(xr0, Y(B.rec)); ctx.lineTo(w - mr, Y(B.rec)); ctx.stroke(); ctx.setLineDash([]);
      texto(ctx, R ? `récord 2026: ${B.rec.toFixed(1)} °C` : `2026: +${B.rec.toFixed(1)} °C`, w - mr - 6, Y(B.rec) - 6, { color: "#f0abfc", alin: "right", tam: 10.5, peso: 600 });
    }
    ctx.restore();
  }

  ctx.save(); ctx.beginPath(); ctx.rect(ml, 0, Math.max(0, xLim - ml), h); ctx.clip();
  const ancho = w > 560, cerca = span < 70;
  const marca = (e, hueco) => {
    if (e.pico < (cerca ? 0.5 : 1) || e.pico_t < A0 || e.pico_t > A1) return;
    const n = NIVEL[e.cat], yp = R ? Y(fondoEn(e.pico_t) + (valorEn(e.pico_t) ?? e.pico)) : Y(e.pico); punto(ctx, X(e.pico_t), yp - 5, n + 2 + (cerca ? 1 : 0), n, hueco);
    if (!hueco && (n === 3 || (n === 2 && (ancho || span < 130)) || cerca)) texto(ctx, e.en_curso ? "2026 ↑" : Math.floor(e.pico_t + 0.3), X(e.pico_t), yp - 14, { color: TINTA, tam: e.en_curso ? 13 : 10, alin: e.en_curso ? "right" : "center", peso: e.en_curso ? 700 : 400 });
  };
  for (const e of obs.eventos34) marca(e, false);
  for (const e of d.ev) if (!e.abierto || e.pico > (obs.eventos34.find((x) => x.en_curso)?.pico ?? 9)) marca(e, true);
  if (HOY > A0 && HOY < A1) {
    ctx.strokeStyle = "#fff"; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(xHoy, mt - 6); ctx.lineTo(xHoy, h - mb); ctx.stroke();
    texto(ctx, "hoy", xHoy - 5, mt + 2, { color: "#fff", alin: "right", peso: 600 });
    texto(ctx, "simulación, no pronóstico →", xHoy + 6, mt + 2, { color: TENUE });
  }
  if (2046 > A0 && 2046 < A1) {
    ctx.setLineDash([2, 4]); ctx.strokeStyle = "#fbbf24"; ctx.beginPath(); ctx.moveTo(X(2046), mt + 10); ctx.lineTo(X(2046), h - mb); ctx.stroke(); ctx.setLineDash([]);
    texto(ctx, "2046", X(2046), mt + 16, { color: "#fbbf24", alin: "center", tam: 10 });
  }
  ctx.restore();
  texto(ctx, R ? (w > 640 ? "Niño 3.4, temperatura real del mar (°C) · rojo: sobre lo normal del mes · banda: mes más caliente de cada década en 8 de cada 10 futuros" : "Niño 3.4, temperatura real (°C)") : "Niño 3.4 (°C) · caliente arriba, frío abajo · banda: Niño más fuerte de cada década en 8 de cada 10 futuros", w - mr - 6, h - mb - 8, { alin: "right", tam: 10 });

  const t = vista.cursor;
  if (t !== null && t >= A0 && t <= A1 && X(t) <= xLim) {
    const v = valorEn(t);
    if (v !== undefined) {
      const x = X(t), y = Y(vr(t, v)), sim = t >= HOY, ev = (sim ? d.ev : obs.eventos34).find((e) => t >= e.inicio && t < e.fin);
      ctx.strokeStyle = "#ffffff66"; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(x, mt); ctx.lineTo(x, h - mb); ctx.stroke();
      ctx.beginPath(); ctx.arc(x, y, 4, 0, 7); ctx.fillStyle = "#fff"; ctx.fill();
      const m = Math.round((t % 1) * 12) % 12, l1 = `${MES[m]} ${Math.floor(t + 1e-6)} · ` + (R ? `${vr(t, v).toFixed(1)} °C` : `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(1)} °C`);
      const l2 = (sim ? "simulado" : "observado") + (R ? ` · ${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(1)} sobre lo normal` : "") + (ev ? ` · Niño ${NOMBRE[ev.cat].toLowerCase()}` : v <= -0.5 ? " · fase fría" : "");
      ctx.font = `600 12px ${FUENTE}`; const bw = Math.max(ctx.measureText(l1).width, ctx.measureText(l2).width) + 16;
      const bx = Math.min(Math.max(x + 10, ml), w - mr - bw), by = Math.max(mt, Math.min(y - 48, h - mb - 44));
      ctx.fillStyle = "#06121dee"; ctx.strokeStyle = BORDE; ctx.beginPath(); ctx.roundRect(bx, by, bw, 40, 6); ctx.fill(); ctx.stroke();
      texto(ctx, l1, bx + 8, by + 16, { color: TINTA, tam: 12, peso: 600 }); texto(ctx, l2, bx + 8, by + 32, { tam: 11 });
    }
  }
  heroe.aT = (px) => A0 + ((px - ml) / (w - ml - mr)) * span;
});
function verTramo(a, b) {
  const minimo = 4; let span = Math.min(Math.max(b - a, minimo), LIM[1] - LIM[0]);
  a = Math.min(Math.max(a, LIM[0]), LIM[1] - span);
  cancelAnimationFrame(animando); avance = 1; vista.a = a; vista.b = a + span;
  $$("#hero-vistas button[data-tramo]").forEach((x) => x.classList.toggle("on", x.dataset.tramo === `${Math.round(vista.a)},${Math.round(vista.b)}`));
  heroe.pintar();
}
const acercar = (f, centro = (vista.a + vista.b) / 2) => { const s = (vista.b - vista.a) * f; const r = (centro - vista.a) / (vista.b - vista.a); verTramo(centro - s * r, centro + s * (1 - r)); };
if (existe("#hero-unidad")) $("#hero-unidad").onclick = (e) => {
  const b = e.target.closest("button[data-u]"); if (!b) return;
  estado.unidad = b.dataset.u; $$("#hero-unidad button").forEach((x) => x.classList.toggle("on", x === b));
  notaHeroe(); heroe.pintar();
};
$("#hero-vistas").onclick = (e) => {
  const b = e.target.closest("button"); if (!b) return;
  if (b.dataset.tramo) { const [a, z] = b.dataset.tramo.split(",").map(Number); verTramo(a, z); }
  else if (b.dataset.zoom) acercar(+b.dataset.zoom);
};
{
  const c = heroe.falta ? document.createElement("canvas") : heroe.c, dedos = new Map(); let previo = null;
  const tDe = (e) => heroe.aT(e.clientX - c.getBoundingClientRect().left);
  c.addEventListener("pointerdown", (e) => { dedos.set(e.pointerId, e.clientX); previo = null; c.setPointerCapture(e.pointerId); });
  c.addEventListener("pointermove", (e) => {
    if (!heroe.aT) return;
    if (dedos.has(e.pointerId)) {
      const antes = [...dedos.values()]; dedos.set(e.pointerId, e.clientX); const ahora = [...dedos.values()];
      const span = vista.b - vista.a, pxAnio = (heroe.w - 8) / span;
      if (ahora.length === 2) {
        const d0 = Math.abs(antes[0] - antes[1]), d1 = Math.abs(ahora[0] - ahora[1]);
        if (d0 > 8 && d1 > 8) acercar(d0 / d1, heroe.aT((ahora[0] + ahora[1]) / 2 - c.getBoundingClientRect().left));
      } else if (span < LIM[1] - LIM[0] - 1) { const dx = ahora[0] - antes[0]; verTramo(vista.a - dx / pxAnio, vista.b - dx / pxAnio); }
    }
    vista.cursor = Math.round(tDe(e) * 12) / 12; heroe.pintar();
  });
  const soltar = (e) => { dedos.delete(e.pointerId); };
  c.addEventListener("pointerup", soltar); c.addEventListener("pointercancel", soltar);
  c.addEventListener("pointerleave", (e) => { if (e.pointerType === "mouse") { vista.cursor = null; heroe.pintar(); } });
  c.addEventListener("dblclick", (e) => acercar(0.5, tDe(e)));
  c.addEventListener("wheel", (e) => {
    if (e.ctrlKey || e.metaKey) { e.preventDefault(); acercar(Math.exp(e.deltaY * 0.01), tDe(e)); }
    else if (Math.abs(e.deltaX) > Math.abs(e.deltaY) && vista.b - vista.a < LIM[1] - LIM[0] - 1) { e.preventDefault(); const d = (e.deltaX / heroe.w) * (vista.b - vista.a); verTramo(vista.a + d, vista.b + d); }
  }, { passive: false });
}
let animando = 0;
function reproducir(alTerminar) {
  cancelAnimationFrame(animando);
  if (quieto) { avance = 1; heroe.pintar(); alTerminar?.(); return; }
  const t0 = performance.now(), DUR = 11000;
  const paso = (t) => {
    avance = Math.min(1, (t - t0) / DUR); heroe.pintar();
    if (avance < 1) animando = requestAnimationFrame(paso); else alTerminar?.();
  };
  animando = requestAnimationFrame(paso);
}
$("#b-replay").onclick = () => reproducir();
const otroFuturo = () => { estado.destacado++; pintarTodo(); };
$("#b-otro").onclick = otroFuturo;
$$(".b-otro2").forEach((b) => (b.onclick = otroFuturo));
$("#b-video").onclick = (ev) => {
  const b = ev.currentTarget;
  if (!window.MediaRecorder || !heroe.c.captureStream) { b.textContent = "Este navegador no graba video"; return; }
  const tipo = ["video/mp4", "video/webm;codecs=vp9", "video/webm"].find((t) => MediaRecorder.isTypeSupported(t));
  const rec = new MediaRecorder(heroe.c.captureStream(30), { mimeType: tipo, videoBitsPerSecond: 6e6 }), trozos = [];
  rec.ondataavailable = (e) => trozos.push(e.data);
  rec.onstop = () => {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob(trozos, { type: tipo }));
    a.download = "el-nino-1870-2100." + (tipo.includes("mp4") ? "mp4" : "webm"); a.click();
    b.textContent = "● Grabar video"; b.classList.remove("grabando");
  };
  b.textContent = "Grabando…"; b.classList.add("grabando");
  rec.start(); reproducir(() => setTimeout(() => rec.stop(), 900));
};

// ---------- 2. tarjetas observadas ----------
function tarjetasObservadas() {
  const costa = estado.reg === "12", ev = (costa ? obs.eventos12 : obs.eventos34).filter((e) => e.pico_t >= 1950);
  const anios = obs.inicio + obs.n34.length / 12 - 1950;
  const grupos = costa
    ? [["Cualquier evento cálido", 0.4, 0], ["Moderado o mayor", 1.0, 1], ["Fuerte o mayor", 1.7, 2], ["Extraordinario", 3.0, 3]]
    : [["Cualquier Niño", 0.5, 0], ["Moderado o mayor", 1.0, 1], ["Fuerte o mayor", 1.5, 2], ["Muy fuerte", 2.0, 3]];
  $("#tarjetas").innerHTML = grupos.map(([nombre, u, n]) => {
    const t = ev.filter((e) => e.pico >= u).map((e) => e.pico_t), d = t.slice(1).map((v, i) => v - t[i]);
    return `<div class="tarjeta" style="--c:${COLOR[n]}"><div class="k">${nombre}</div>
      <div class="v">${f1(anios / t.length)} <small>años</small></div>
      <div class="d"><b>${t.length}</b> episodios desde 1950 · esperas de ${f1(Math.min(...d))} a ${f1(Math.max(...d))} años</div></div>`;
  }).join("");
  const f34 = obs.eventos34.filter((e) => e.pico_t >= 1950 && e.pico >= 1.5);
  const juntos = f34.filter((a) => obs.eventos12.some((b) => b.pico >= 1.7 && b.inicio < a.fin && b.fin > a.inicio)).length;
  $("#nota-reg").innerHTML = costa
    ? `Índice Niño 1+2 recalculado aquí con HadISST. Umbrales usados en esta página: 0.4 / 1.0 / 1.7 / 3.0 °C, al estilo del ICEN de 2012; el ENFEN cambió en 2024 a categorías por percentiles, así que esto es una aproximación y no el ICEN oficial. Los tres extraordinarios son 1982-83, 1997-98 y 2026 (en curso). De los ${f34.length} Niños fuertes del Pacífico central desde 1950, <b>${juntos}</b> coincidieron con un evento fuerte o extraordinario en la costa.`
    : `Con solo 76 años de datos, “cada 9.6 años” tiene un rango de 5 a 22 años (95 %) y “cada 19”, de 8 a 70. Además, el conteo depende del índice: con el ONI oficial de NOAA salen un Niño fuerte cada 7 años y uno muy fuerte cada 15. Umbrales del pico trimestral: 0.5 / 1.0 / 1.5 / 2.0 °C. Muy fuertes desde 1950: 1982-83, 1997-98, 2015-16 y 2026 (en curso, categoría provisional). El promedio engaña: entre dos Niños fuertes han pasado desde menos de 3 hasta 15 años.`;
}
$$("#respuesta .conmutador button").forEach((b) => (b.onclick = () => {
  estado.reg = b.dataset.reg; $$("#respuesta .conmutador button").forEach((x) => x.classList.toggle("on", x === b)); tarjetasObservadas();
}));

// ---------- 3. sucesos por década ----------
const decadas = lienzo("#c-dec", (ctx, w, h) => {
  const D0 = 1870, ND = 23, ml = 6, mb = 26, mt = 14, cw = (w - ml * 2) / ND, base = h - mb;
  const pilas = Array.from({ length: ND }, () => []);
  for (const e of obs.eventos34) pilas[Math.floor((e.pico_t - D0) / 10)]?.push({ n: NIVEL[e.cat], hueco: false, e });
  for (const e of destacada().ev) if (!e.abierto) pilas[Math.floor((e.pico_t - D0) / 10)]?.push({ n: NIVEL[e.cat], hueco: true, e });
  decadas.blancos = [];
  const maxPila = Math.max(...pilas.map((p) => p.length)), paso = Math.min((base - mt - 22) / maxPila, 38);
  const rMax = Math.min(cw * 0.42, paso * 0.46);
  const xHoy = ml + ((HOY - D0) / 10) * cw;
  ctx.fillStyle = "#ffffff08"; ctx.fillRect(xHoy, mt, w - ml - xHoy, base - mt);
  for (let i = 0; i < ND; i++) {
    const x = ml + (i + 0.5) * cw, dec = D0 + i * 10;
    ctx.strokeStyle = BORDE; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(ml + i * cw, base); ctx.lineTo(ml + i * cw, base + 5); ctx.stroke();
    if (cw > 36 || dec % 50 === 0) texto(ctx, dec, x, h - 8, { alin: "center", color: dec >= 2030 ? "#fbbf24" : TENUE });
    pilas[i].forEach((p, j) => {
      const y = base - paso * (j + 0.5) - 2, r = rMax * (0.5 + p.n * 0.166);
      punto(ctx, x, y, r, p.n, p.hueco); decadas.blancos.push({ x, y, r, p });
      if (decadas.sel === p.e) { ctx.beginPath(); ctx.arc(x, y, r + 5, 0, 7); ctx.strokeStyle = "#fff"; ctx.lineWidth = 1.5; ctx.stroke(); }
    });
  }
  ctx.strokeStyle = "#ffffff55"; ctx.beginPath(); ctx.moveTo(ml, base); ctx.lineTo(w - ml, base); ctx.stroke();
  ctx.strokeStyle = "#fff"; ctx.beginPath(); ctx.moveTo(xHoy, mt); ctx.lineTo(xHoy, base); ctx.stroke();
  texto(ctx, "hoy", xHoy - 4, mt + 10, { color: "#fff", alin: "right", peso: 600 });
  texto(ctx, "simulado", xHoy + 5, mt + 10, {});
});
{
  const elegir = (ev) => {
    const r = decadas.c.getBoundingClientRect(), x = ev.clientX - r.left, y = ev.clientY - r.top;
    const b = (decadas.blancos || []).map((o) => ({ o, d: Math.hypot(o.x - x, o.y - y) - o.r })).sort((a, z) => a.d - z.d)[0];
    if (!b || b.d > 14) return;
    const { e, hueco } = b.o.p, a0 = Math.floor(e.inicio), a1 = Math.floor(e.fin - 0.01);
    decadas.sel = e; decadas.pintar();
    $("#det-dec").innerHTML = `<b>${a0 === a1 ? a0 : a0 + "-" + String(a1).slice(2)}</b> · Niño ${NOMBRE[e.cat].toLowerCase()} · pico de +${e.pico.toFixed(1)} °C · ${Math.round((e.fin - e.inicio) * 12)} meses` + (hueco ? " · <i>simulado</i>" : e.en_curso ? " · <i>en curso</i>" : "");
  };
  decadas.c.addEventListener("click", elegir);
  decadas.c.addEventListener("pointermove", (ev) => { if (ev.pointerType === "mouse") elegir(ev); });
}
$("#lista-fuertes").innerHTML = "Fuertes y muy fuertes (★) desde 1870: " +
  obs.eventos34.filter((e) => e.pico >= 1.5).map((e) => Math.floor(Math.round(e.pico_t * 12) / 12) + (e.pico >= 2 ? "★" : "") + (e.en_curso ? " (en curso)" : "")).join(" · ") +
  ". El año es el del mes de mayor temperatura; varios se extienden al verano siguiente.";

// ---------- 4. histograma de esperas ----------
const esperasObs = (() => { const t = obs.eventos34.filter((e) => e.pico >= 1.5).map((e) => e.pico_t); return t.slice(1).map((v, i) => v - t[i]); })();
const histo = lienzo("#c-hist", (ctx, w, h) => {
  const g = esperasLargas(kActual()), ml = 10, mr = 10, mt = 30, mb = 28, MAX = 40, BIN = 2, nb = MAX / BIN;
  const cuenta = new Array(nb).fill(0); for (const v of g) if (v < MAX) cuenta[Math.floor(v / BIN)]++;
  const tope = Math.max(...cuenta), X = (v) => ml + (v / MAX) * (w - ml - mr), bw = (w - ml - mr) / nb;
  cuenta.forEach((c, i) => { const bh = (c / tope) * (h - mt - mb); ctx.fillStyle = "#ef4444cc"; ctx.fillRect(X(i * BIN) + 1, h - mb - bh, bw - 2, bh); });
  ctx.strokeStyle = "#ffffff55"; ctx.beginPath(); ctx.moveTo(ml, h - mb); ctx.lineTo(w - mr, h - mb); ctx.stroke();
  for (let v = 0; v <= MAX; v += 5) texto(ctx, v + (v === MAX ? " años" : ""), X(v), h - 9, { alin: v === MAX ? "right" : v === 0 ? "left" : "center" });
  const med = mediana(g);
  ctx.setLineDash([4, 4]); ctx.strokeStyle = "#fbbf24"; ctx.beginPath(); ctx.moveTo(X(med), mt - 6); ctx.lineTo(X(med), h - mb); ctx.stroke(); ctx.setLineDash([]);
  texto(ctx, `mediana ${f1(med)} años`, X(med) + 6, mt - 14, { color: "#fbbf24", peso: 600 });
  for (const v of esperasObs) { ctx.fillStyle = "#fff"; ctx.fillRect(X(Math.min(v, MAX)) - 1, mt - 4, 2, 12); }
  const p10 = [...g].sort((a, b) => a - b)[Math.floor(g.length * 0.1)];
  $("#nota-hist").innerHTML = `Con <b>${ESC[estado.esc].nombre.toLowerCase()}</b>: la mitad de las veces el siguiente Niño fuerte llega antes de <b>${f1(med)} años</b>, y una de cada diez veces antes de <b>${f1(p10)} años</b>. Esa cola corta es la que importa para la reconstrucción: dos golpes seguidos son raros, pero ya ocurren (1896 y 1899-1902; 2023 y 2026).`;
});

// ---------- 5. lluvia de futuros ----------
const lluvia = lienzo("#c-lluvia", (ctx, w, h) => {
  const c = futuros(kActual()), FILAS = h < 460 ? 44 : 60, ml = 8, mr = 8, mt = 26, mb = 26;
  const X = (t) => ml + ((t - 2027) / (FIN - 2027)) * (w - ml - mr), alto = (h - mt - mb) / FILAS;
  for (let a = 2030; a <= 2100; a += 10) { ctx.strokeStyle = BORDE; ctx.beginPath(); ctx.moveTo(X(a), mt); ctx.lineTo(X(a), h - mb); ctx.stroke(); if (w > 520 || a % 20 === 0) texto(ctx, a, X(a), h - 8, { alin: "center" }); }
  ctx.fillStyle = "#fbbf2412"; ctx.fillRect(X(2027), mt, X(2047) - X(2027), h - mt - mb);
  texto(ctx, "de aquí a 2046", X(2027) + 4, mt - 9, { color: "#fbbf24", peso: 600 });
  for (let f = 0; f < FILAS; f++) {
    const y = mt + (f + 0.5) * alto, corrida = c[(estado.destacado + f) % N];
    ctx.strokeStyle = f === 0 ? "#ffffff66" : "#ffffff10"; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(ml, y); ctx.lineTo(w - mr, y); ctx.stroke();
    for (const e of corrida.ev) if (!e.abierto && e.pico >= 1) { const n = NIVEL[e.cat]; ctx.globalAlpha = n === 1 ? 0.55 : 1; ctx.beginPath(); ctx.arc(X(e.pico_t), y, Math.min(alto * 0.48, 1.2 + n * 1.1), 0, 7); ctx.fillStyle = COLOR[n]; ctx.fill(); }
    ctx.globalAlpha = 1;
  }
  texto(ctx, "↑ primera fila: el futuro de los gráficos de arriba", w - mr, mt - 9, { alin: "right", tam: 10 });
});
function tarjetasFuturo() {
  const s = resumen(kActual()), b = resumen(1), dif = estado.esc !== "hist";
  const t = (k, v, d, n) => `<div class="tarjeta" style="--c:${COLOR[n]}"><div class="k">${k}</div><div class="v">${v}</div><div class="d">${d}</div></div>`;
  $("#stats").innerHTML =
    t("Niño fuerte o mayor", `${f1(s.cadaF)} <small>años</small>`, dif ? `con el promedio 1950-2025: cada <b>${f1(b.cadaF)}</b>` : "uno cada tantos años, en promedio", 2) +
    t("Muy fuerte (pico de +2 °C)", `${f1(s.cadaMF)} <small>años</small>`, dif ? `con el promedio 1950-2025: cada <b>${f1(b.cadaMF)}</b>` : "uno cada tantos años, en promedio", 3) +
    t("Niños fuertes de aquí a 2046", `${s.med46} <small>(${s.p10} a ${s.p90})</small>`, "mediana y rango de 8 de cada 10 futuros", 1) +
    t("Tan fuerte como 2026 (+3 °C)", `${Math.round(cada3(kActual()))} <small>años</small>`, `uno cada tantos años · otro muy fuerte antes de 2046: <b>${pct(s.pMF46)}</b>`, 0);
  $("#nota-esc").textContent = ESC[estado.esc].nota;
  // ¿por qué los Niños futuros no superan al de 2026? Picos por periodo, mediana de los 400 futuros
  const periodos = [[2027, 2050], [2051, 2075], [2076, 2101]], c = futuros(kActual()), rec = obs.eventos34.find((e) => e.en_curso)?.pico ?? 3;
  const filas = periodos.map(([a, b]) => {
    const maxes = c.map((f) => Math.max(0, ...f.ev.filter((e) => !e.abierto && e.pico_t >= a && e.pico_t < b).map((e) => e.pico))).sort((x, y) => x - y);
    const supera = maxes.filter((v) => v > rec).length / N;
    const BR = bandaReal(kActual(), tipoBase(estado.esc)), reales = BR.A.map((mx) => BR.mxEn(mx, a, b)).sort((x, y) => x - y);
    return `<tr><td>${a}-${Math.min(b, 2100)}</td><td>+${maxes[N >> 1].toFixed(1)} °C</td><td>${pct(supera)}</td><td>${reales[N >> 1].toFixed(1)} °C</td><td>${pct(reales.filter((v) => v > REC_REAL()).length / N)}</td></tr>`;
  }).join("");
  $("#t-picos").innerHTML = `<caption>El Niño más fuerte de cada periodo (mediana de los 400 futuros), en anomalía y en temperatura real, y probabilidad de superar a 2026 (anomalía +${rec.toFixed(1)} °C · real ${REC_REAL().toFixed(1)} °C)</caption><tr><th>Periodo</th><th>Pico (anomalía)</th><th>Supera a 2026</th><th>Pico (temperatura real)</th><th>Supera a 2026</th></tr>${filas}`;
}

// ---------- 6. recuperación ----------
const recup = lienzo("#c-rec", (ctx, w, h) => {
  const ids = ["hist", "tend", "tend2", "cat", "cat2", ...(estado.esc === "estres" ? ["estres"] : [])];
  const ml = w < 520 ? 150 : 190, mr = 46, mt = 30, fila = (h - mt - 8) / ids.length, X = (p) => ml + p * (w - ml - mr);
  texto(ctx, "Probabilidad de un golpe sobre golpe", ml, 14, { color: TINTA, peso: 600 });
  ids.forEach((id, i) => {
    const r = recuperacion(ESC[id].k, estado.rec), y = mt + i * fila, bh = Math.min(16, fila / 2 - 5);
    texto(ctx, ESC[id].nombre, ml - 8, y + bh + 3, { alin: "right", color: id === estado.esc ? "#fbbf24" : TINTA, tam: 12, peso: id === estado.esc ? 600 : 400 });
    [[r.p50, "#fb923c", "antes de 2050"], [r.p100, "#ef4444", "antes de 2100"]].forEach(([p, col, et], j) => {
      const yy = y + j * (bh + 3);
      ctx.fillStyle = "#ffffff0d"; ctx.fillRect(ml, yy, w - ml - mr, bh);
      ctx.fillStyle = col; ctx.fillRect(ml, yy, X(p) - ml, bh);
      texto(ctx, pct(p), X(p) + 5, yy + bh - 3, { color: TINTA, tam: 11, peso: 600 });
      if (i === 0 && X(p) - ml > 96) texto(ctx, et, ml + 5, yy + bh - 4, { color: "#1a1200", tam: 10, peso: 600 });
    });
  });
});
function tarjetasRec() {
  const r = recuperacion(kActual(), estado.rec), R = estado.rec;
  const t = (k, v, d, n) => `<div class="tarjeta" style="--c:${COLOR[n]}"><div class="k">${k}</div><div class="v">${v}</div><div class="d">${d}</div></div>`;
  $("#stats-rec").innerHTML =
    t("Golpe sobre golpe antes de 2050", pct(r.p50), `otro Niño fuerte a menos de ${R} años del anterior`, 1) +
    t("Golpe sobre golpe antes de 2100", pct(r.p100), "al menos una vez en el siglo", 2) +
    t("Tiempo reconstruyendo", pct(r.enRec), `de los años entre 2027 y 2100`, 0) +
    t("Tiempo sin emergencia", pct(1 - r.enRec), "años para adaptar con calma", 3);
  const base = recuperacion(1, R);
  $("#nota-rec").innerHTML = `Naranja: antes de 2050. Rojo: antes de 2100. Con ${R} años de reconstrucción, ${ESC[estado.esc].nombre.toLowerCase()} deja al norte del Perú reconstruyendo el <b>${pct(r.enRec)}</b> del tiempo${estado.esc !== "hist" ? ` (con clima histórico: ${pct(base.enRec)})` : ""}. Reconstruir más rápido y mejor mueve este número más que cualquier escenario climático: prueba bajar el control a 2 años.`;
}
$("#r-rec").oninput = (e) => { estado.rec = +e.target.value; $("#v-rec").textContent = estado.rec; recup.pintar(); tarjetasRec(); };

// ---------- escenarios ----------
$$(".esc-chips").forEach((caja) => {
  caja.innerHTML = Object.entries(ESC).map(([id, e]) => `<button data-esc="${id}">${e.nombre}</button>`).join("");
  caja.onclick = (ev) => { const id = ev.target.dataset?.esc; if (id) { estado.esc = id; pintarTodo(); } };
});
let pendiente = 0;
$("#r-k").oninput = (e) => {
  ESC.estres.k = +e.target.value; $("#v-k").textContent = "+" + Math.round((ESC.estres.k - 1) * 100) + " %";
  cancelAnimationFrame(pendiente); pendiente = requestAnimationFrame(pintarTodo);
};
const MESL = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "setiembre", "octubre", "noviembre", "diciembre"];
const fechaL = (t) => `${MESL[Math.round((t % 1) * 12) % 12]} de ${Math.floor(t + 1e-6)}`;
const CLIMA = obs.clima;
const PARECIDOS = (() => { // cuándo terminaron los Niños muy fuertes anteriores desde 1980
  const ev = obs.eventos34.filter((e) => !e.en_curso && e.pico >= 2 && e.pico_t > 1980);
  const mi = (t) => Math.round((t % 1) * 12) % 12, meses = ev.map((e) => mi(e.fin)).sort((a, b) => a - b);
  const nom = (e) => { const k = Math.round(e.pico_t * 12), y = Math.floor(k / 12) - (k % 12 >= 6 ? 0 : 1); return `${y}-${String(y + 1).slice(2)}`; };
  return { rango: `${MESL[meses[0]]}–${MESL[meses[meses.length - 1]]}`, detalle: ev.map((e) => `${nom(e)}: ${MESL[mi(e.fin)]}`).join(" · ") };
})();
function seccionHoy() {
  const r = enCurso(kActual()), o = r.o;
  if (!o) { $("#ahora").hidden = true; return; }
  const previos = obs.eventos34.filter((e) => !e.en_curso).sort((a, b) => b.pico - a.pico), costa = obs.eventos12.find((e) => e.en_curso), costaPrev = obs.eventos12.filter((e) => !e.en_curso).sort((a, b) => b.pico - a.pico)[0];
  const ext = obs.extension.meses, ult = ext[ext.length - 1], record = o.pico > previos[0].pico;
  const an = (e) => { const mi = Math.round(e.pico_t * 12), y = Math.floor(mi / 12) - (mi % 12 >= 6 ? 0 : 1); return `${y}-${String(y + 1).slice(2)}` + (y < 1950 ? " (con pocas mediciones)" : ""); };
  $("#ahora-txt").innerHTML = `El Pacífico central está <b>+${o.pico.toFixed(1)} °C</b> sobre lo normal (promedio de los dos últimos meses). ` +
    (record ? `En el índice de esta página es el valor más alto de 156 años, sobre ${an(previos[0])} (+${previos[0].pico.toFixed(1)}) y ${an(previos[1])} (+${previos[1].pico.toFixed(1)}). En los datos de NOAA, octubre de 2026 (+${CLIMA.n34.record_anom[0].toFixed(2)} °C) es el mes más caliente medido en el Pacífico central desde 1982; el índice trimestral oficial (ONI) todavía no supera a 2015-16.` : `El máximo del registro es ${an(previos[0])} (+${previos[0].pico.toFixed(1)}).`) +
    (costa ? ` Frente a Piura y Tumbes el mar está <b>+${costa.pico.toFixed(1)} °C</b>; en ${an(costaPrev)} llegó a +${costaPrev.pico.toFixed(1)}.` : "");
  const t = (k, v, d, n) => `<div class="tarjeta" style="--c:${COLOR[n]}"><div class="k">${k}</div><div class="v">${v}</div><div class="d">${d}</div></div>`;
  $("#ahora-stats").innerHTML =
    t("Pacífico central, hoy", `+${o.pico.toFixed(1)} <small>°C</small>`, `2015-16: +${obs.eventos34.find((e) => Math.floor(e.pico_t) === 2015).pico.toFixed(1)} · 1997-98: +${obs.eventos34.find((e) => Math.floor(e.pico_t) === 1997).pico.toFixed(1)}`, 3) +
    (costa ? t("Costa norte del Perú, hoy", `+${costa.pico.toFixed(1)} <small>°C</small>`, `${an(costaPrev)}: +${costaPrev.pico.toFixed(1)}`, 2) : "") +
    t("Niños parecidos terminaron", PARECIDOS.rango, PARECIDOS.detalle, 1) +
    t("Terminaría hacia", fechaL(r.fin[1]).replace(" de ", " "), `entre ${fechaL(r.fin[0])} y ${fechaL(r.fin[2])}`, 0);
  $("#ahora-nota").innerHTML = `Datos: HadISST hasta ${obs.extension.hadisst_hasta}, completados con NOAA CPC (${ext.map((m) => m.mes + ": " + m.tipo).join("; ")}). El último mes es provisional y el índice oficial de la NOAA puede diferir en décimas. La fecha de término sale del modelo estadístico de esta página, que rara vez produce un mar tan caliente en esta época del año (${(mod.condicion_inicial.frac_modelo_sobre_T * 100).toFixed(0)} % de sus Niños fuertes): es una extrapolación, no un pronóstico oficial. El ENFEN prevé condiciones extraordinarias en la costa hasta febrero de 2027 (comunicado 21-2026, 30 de noviembre).`;
}
const lienzoSd = lienzo("#c-sd", (ctx, w, h) => {
  const d = obs.sd30, b = mod.sd30_modelo, ml = 34, mr = 12, mt = 16, mb = 26, A0 = d[0][0], A1 = d[d.length - 1][0] + 1;
  const X = (a) => ml + ((a - A0) / (A1 - A0)) * (w - ml - mr), Y = (v) => mt + ((1.0 - v) / 0.5) * (h - mt - mb);
  ctx.fillStyle = "#38bdf81f"; ctx.fillRect(ml, Y(b.p95), w - ml - mr, Y(b.p05) - Y(b.p95));
  ctx.setLineDash([4, 4]); ctx.strokeStyle = "#38bdf8aa"; ctx.beginPath(); ctx.moveTo(ml, Y(b.p50)); ctx.lineTo(w - mr, Y(b.p50)); ctx.stroke(); ctx.setLineDash([]);
  texto(ctx, "rango que el modelo produce por azar (9 de cada 10 ventanas)", ml + 6, Y(b.p95) + 13, { color: "#7dd3fc", tam: 10 });
  for (const v of [0.6, 0.7, 0.8, 0.9]) { ctx.strokeStyle = BORDE; ctx.beginPath(); ctx.moveTo(ml, Y(v)); ctx.lineTo(w - mr, Y(v)); ctx.stroke(); texto(ctx, v.toFixed(1), ml - 6, Y(v) + 4, { alin: "right" }); }
  for (let a = 1900; a < A1; a += 20) texto(ctx, a, X(a), h - 8, { alin: "center" });
  ctx.beginPath(); d.forEach(([a, v], i) => (i ? ctx.lineTo(X(a), Y(v)) : ctx.moveTo(X(a), Y(v)))); ctx.strokeStyle = "#ef4444"; ctx.lineWidth = 2.5; ctx.stroke();
  const [au, vu] = d[d.length - 1], min = d.reduce((m, x) => (x[1] < m[1] ? x : m));
  ctx.beginPath(); ctx.arc(X(au), Y(vu), 5, 0, 7); ctx.fillStyle = "#fff"; ctx.fill();
  texto(ctx, `${vu.toFixed(2)} °C`, X(au) - 8, Y(vu) - 8, { alin: "right", color: TINTA, peso: 700, tam: 12 });
  texto(ctx, `${min[1].toFixed(2)}`, X(min[0]), Y(min[1]) + 16, { alin: "center", color: TINTA, tam: 11 });
  $("#nota-sd").innerHTML = `Cada punto es la variabilidad del Pacífico central en los 30 años alrededor de esa fecha. Bajó hasta <b>${min[1].toFixed(2)} °C</b> hacia ${min[0]} y hoy está en <b>${vu.toFixed(2)} °C</b>, el valor más alto del registro: <b>${Math.round((vu / min[1] - 1) * 100)} % más</b>. La intensidad sí viene subiendo desde mediados del siglo XX. Lo que estos datos no permiten afirmar es la causa: el modelo calibrado, sin ningún cambio climático, produce por azar ventanas de 30 años entre ${b.p05.toFixed(2)} y ${b.p95.toFixed(2)} °C, y lo observado todavía cabe en ese rango. Un siglo y medio de datos no alcanza para separar la tendencia del azar.`;
});
function notaHeroe() {
  if (enReal()) {
    const B = bandaReal(kActual(), tipoBase(estado.esc)), a = B.filas[0], z = B.filas[B.filas.length - 1], fb = (x) => f1(fondoAnual(x));
    $("#nota-hero").innerHTML = `En <b>temperatura real</b> del mar (normal del mes + mar de fondo + anomalía), con <b>${ESC[estado.esc].nombre.toLowerCase()}</b>. La línea punteada es el mar de fondo: ${fb(1950)} °C en 1950, ${fb(2026)} hoy y ${fb(2100)} en 2100 en este escenario (supuesto: 0.8 × el calentamiento global del IPCC). La línea amarilla es el mes más caliente de cada década en un futuro típico (${f1(a.p50)} °C hacia 2030, ${f1(z.p50)} °C hacia 2095) y la banda, 8 de cada 10 futuros. Sin contar el Niño en curso, la probabilidad de superar el récord de 2026 (${f1(B.rec)} °C) es <b>${pct(B.p1)}</b> hasta 2050 y <b>${pct(B.p2)}</b> entre 2051 y 2100. Antes de 1950 el fondo es la tendencia medida prolongada hacia atrás (aproximado). <a href="#real">Más en «En temperatura real» →</a>`;
    return;
  }
  const B = bandaAnual(kActual()), f0 = B.filas[0], fz = B.filas[B.filas.length - 1];
  $("#nota-hero").innerHTML = `A la derecha de “hoy”, con <b>${ESC[estado.esc].nombre.toLowerCase()}</b>: la línea amarilla es el Niño más fuerte de cada década en un futuro típico (+${f0.p50.toFixed(1)} °C hacia 2030, +${fz.p50.toFixed(1)} °C hacia 2095) y la banda, el rango de 8 de cada 10 futuros; la sombra tenue es uno de ellos al azar. Sin contar el Niño en curso, la probabilidad de que otro supere el récord de 2026 es <b>${pct(B.p1)}</b> hasta 2050 y <b>${pct(B.p2)}</b> entre 2051 y 2100. Esta vista mide la anomalía contra una base que se mueve, así que esconde el calentamiento de fondo: por eso, en anomalía, casi ningún Niño futuro supera a 2026, y en temperatura real, sí.`;
}
function titular() {
  const o = obs.eventos34.find((e) => e.en_curso), costa = obs.eventos12.find((e) => e.en_curso);
  if (!o) return;
  $("#titular").innerHTML = `<b>2026-27: Niño muy fuerte en curso.</b> En octubre el Pacífico central llegó a <b>+${CLIMA.n34.record_anom[0].toFixed(2)} °C</b>, el mes más caliente medido por NOAA desde 1982, y el mar frente a Piura a <b>+${CLIMA.n12.record_anom[0].toFixed(1)} °C</b>. Un Niño fuerte vuelve en promedio cada 8 a 10 años, pero no es un reloj: entre uno y otro han pasado de 3 a 15 años.`;
}
$("#imp-esc").innerHTML = ["hist", "tend", "tend2", "cat", "cat2"].map((id) => `<button data-e="${id}">${ESC[id].nombre.replace(" (por defecto)", "")}</button>`).join("");
$("#imp-esc").onclick = (e) => { const id = e.target.dataset?.e; if (id) { estado.impEsc = id; seccionImpacto(); } };
// ---------- impacto en el Perú y Ecuador según el escenario ----------
// Costos por Niño de impacto alto tomados de Niños pasados (CAF 2000; INDECI). Probabilidad de impacto alto en la
// costa del Perú: 2 de los 3 Niños muy fuertes desde 1980 (1982-83 y 1997-98 sí; 2015-16 casi normal, Cai et al. 2020).
const IMP = { pAlto: 2 / 3, peruPib: [4.5, 7], peruUsd: [3283, 3500], peruDamn: 531104, ecuUsd: [1051, 2882], ecuPib: 14.6 };
const ESC_IMP = ["hist", "tend", "tend2", "cat", "cat2"];
const cacheImp = new Map();
function impacto(id) {
  if (cacheImp.has(id)) return cacheImp.get(id);
  const c = futuros(ESC[id].k), dec = Array.from({ length: 8 }, () => 0);
  const mf = [], fu = [];
  for (const { ev } of c) {
    const nuevos = ev.filter((e) => !e.abierto);
    mf.push(nuevos.filter((e) => e.pico >= 2).length); fu.push(nuevos.filter((e) => e.pico >= 1.5).length);
    for (const e of nuevos) if (e.pico >= 2) { const d = Math.floor((e.pico_t - 2020) / 10); if (d >= 0 && d < 8) dec[d] += 1 / N; }
  }
  const q = (v, p) => [...v].sort((a, b) => a - b)[Math.floor(v.length * p)], media = (v) => v.reduce((s, x) => s + x, 0) / v.length;
  const r = { mf: media(mf), mf10: q(mf, 0.1), mf90: q(mf, 0.9), fu: media(fu), dec, rec: recuperacion(ESC[id].k, 5) };
  r.alto = r.mf * IMP.pAlto; cacheImp.set(id, r); return r;
}
const fmt = (v) => Math.round(v).toLocaleString("es-PE");
function seccionImpacto() {
  const id = estado.impEsc, r = impacto(id), b = impacto("hist");
  $$("#imp-esc button").forEach((x) => x.classList.toggle("on", x.dataset.e === id));
  const t = (k, v, d, n) => `<div class="tarjeta" style="--c:${COLOR[n]}"><div class="k">${k}</div><div class="v">${v}</div><div class="d">${d}</div></div>`;
  $("#imp-stats").innerHTML =
    t("Niños muy fuertes 2027-2100", `${f1(r.mf)}`, `uno cada ${f1(74 / Math.max(0.1, r.mf))} años (8 de cada 10 futuros: ${r.mf10} a ${r.mf90}) · con el promedio 1950-2025: ${f1(b.mf)}`, 3) +
    t("De impacto alto en el Perú", `${f1(r.alto)}`, `si 2 de cada 3 golpean la costa, como 1983 y 1998 (2015-16 no)`, 2) +
    t("Pérdida acumulada del Perú", `${fmt(r.alto * IMP.peruPib[0])}–${fmt(r.alto * IMP.peruPib[1])} <small>% de un PBI anual</small>`, `suma de golpes de ${IMP.peruPib[0]}-${IMP.peruPib[1]} % del PBI de su año, como 1998 y 1983 (CAF), repartida en 74 años · con el promedio: ${fmt(b.alto * IMP.peruPib[0])}–${fmt(b.alto * IMP.peruPib[1])} %`, 1) +
    t("Tiempo reconstruyendo", pct(r.rec.enRec), `de los años 2027-2100, si cada Niño fuerte toma 5 años · con el promedio: ${pct(b.rec.enRec)}`, 0);
  $("#imp-tabla").innerHTML = `<caption>Si cada Niño de impacto alto costara lo mismo que los de 1982-83 y 1997-98 (dólares de 1998, sin ajustar por crecimiento de población ni de infraestructura)</caption>
    <tr><th></th><th>Por golpe</th><th>Total 2027-2100</th></tr>
    <tr><td>Perú: daños (US$ millones)</td><td>${fmt(IMP.peruUsd[0])}–${fmt(IMP.peruUsd[1])}</td><td>${fmt(r.alto * IMP.peruUsd[0])}–${fmt(r.alto * IMP.peruUsd[1])}</td></tr>
    <tr><td>Perú: damnificados</td><td>${fmt(IMP.peruDamn)}</td><td>${fmt(r.alto * IMP.peruDamn)}</td></tr>
    <tr><td>Ecuador: daños (US$ millones)</td><td>${fmt(IMP.ecuUsd[0])}–${fmt(IMP.ecuUsd[1])}</td><td>${fmt(r.alto * IMP.ecuUsd[0])}–${fmt(r.alto * IMP.ecuUsd[1])}</td></tr>
    <tr><td>Ecuador: % del PIB (solo 1997-98)</td><td>${f1(IMP.ecuPib)} %</td><td>—</td></tr>`;
  $("#imp-nota").innerHTML = `${ESC[id].nota} Otros países del Pacífico no entran en la cuenta: Colombia sufre sobre todo sequía andina (1997-98: US$ 564 millones, menos de 1 % de su PIB), y en Chile y Centroamérica no hay costos comparables. Ecuador: CAF (2000), US$ 1,051 millones en 1982-83 y 2,882 millones en 1997-98 (14.6 % del PIB), dólares de 1998. La cuenta suma golpes como si cada uno fuera independiente; con golpes cada 3-4 años, la reconstrucción no termina antes del siguiente y el daño real sería mayor (casas y puentes reconstruidos a medias vuelven a caer). Damnificados de 1997-98: INDECI; daños: CAF (2000); Perú 1982-83: US$ 3,283 millones y ~7 % del PBI; 1997-98: US$ 3,500 millones y más de 4.5 %.`;
  impDec.pintar();
}
const impDec = lienzo("#c-imp", (ctx, w, h) => {
  const ml = 36, mr = 10, mt = 26, mb = 26, ids = ESC_IMP, cols = { hist: "#93a7b8", tend: "#fbbf24", tend2: "#fb923c", cat: "#ef4444", cat2: "#c084fc" };
  const datos = ids.map((id) => impacto(id).dec), mx = Math.max(2.5, ...datos.flat());
  const X = (d) => ml + (d / 8) * (w - ml - mr), Y = (v) => mt + (1 - v / mx) * (h - mt - mb), bw = (w - ml - mr) / 8 / (ids.length + 1);
  for (let v = 0; v <= mx; v += 1) { ctx.strokeStyle = BORDE; ctx.beginPath(); ctx.moveTo(ml, Y(v)); ctx.lineTo(w - mr, Y(v)); ctx.stroke(); texto(ctx, String(v), ml - 6, Y(v) + 4, { alin: "right" }); }
  for (let d = 0; d < 8; d++) {
    texto(ctx, `${2020 + d * 10}s`, X(d + 0.5), h - 8, { alin: "center" });
    ids.forEach((id, j) => { const v = datos[j][d], x = X(d) + bw * (j + 0.5); ctx.globalAlpha = id === estado.impEsc ? 1 : 0.45; ctx.fillStyle = cols[id]; ctx.fillRect(x, Y(v), bw - 1, Y(0) - Y(v)); });
  }
  ctx.globalAlpha = 1;
  texto(ctx, "Niños muy fuertes por década (promedio de 400 futuros)", ml, 14, { color: TINTA, peso: 600 });
  let xl = w - mr; [...ids].reverse().forEach((id) => { const n = ESC[id].nombre.split(":")[0].replace(" (por defecto)", ""); ctx.font = `11px ${FUENTE}`; const tw = ctx.measureText(n).width; xl -= tw + 22; if (w > 640) { ctx.fillStyle = cols[id]; ctx.fillRect(xl, 6, 10, 10); texto(ctx, n, xl + 14, 15, { tam: 11 }); } });
});
function pintarTodo() {
  // cada página calcula solo lo que muestra
  if (existe("#ahora")) seccionHoy();
  if (existe("#nota-hero")) notaHeroe();
  if (existe("#titular")) titular();
  if (existe("#imp-stats")) seccionImpacto();
  if (existe("#t-caminos")) seccionCaminos();
  if (existe("#real-stats")) seccionReal();
  $$(".esc-chips button").forEach((b) => b.classList.toggle("on", b.dataset.esc === estado.esc));
  $("#estres").hidden = estado.esc !== "estres";
  lienzos.forEach((l) => l.pintar());
  if (existe("#stats")) tarjetasFuturo();
  if (existe("#stats-rec")) tarjetasRec();
}

// ---------- 2050 y 2070: dos caminos ----------
const VENT = [["hacia 2050", 2041, 2061], ["hacia 2070", 2061, 2081]];
function ventana(k, a, b) {
  let nF = 0, nMF = 0, con2 = 0; const picos = [];
  for (const f of futuros(k)) {
    const ev = f.ev.filter((e) => !e.abierto && e.pico_t >= a && e.pico_t < b);
    nF += ev.filter((e) => e.pico >= 1.5).length; const mf = ev.filter((e) => e.pico >= 2).length; nMF += mf; con2 += mf >= 2;
    picos.push(Math.max(0, ...ev.map((e) => e.pico)));
  }
  picos.sort((x, y) => x - y);
  return { cadaF: (N * (b - a)) / nF, cadaMF: (N * (b - a)) / nMF, p2: con2 / N, pico: picos[N >> 1], mf100: (nMF / N / (b - a)) * 100 };
}
const IPCC = { nada: { "hacia 2050": "+2.4 °C (1.9 a 3.0)", "hacia 2070": "+4.4 °C a fin de siglo (3.3 a 5.7)" }, cambia: { "hacia 2050": "+1.7 °C (1.3 a 2.2)", "hacia 2070": "+1.8 °C a fin de siglo (1.3 a 2.4)" } };
function seccionCaminos() {
  const ob = obs.eventos34.filter((e) => e.pico_t >= 1950), A = obs.inicio + (obs.n34.length - 1) / 12 - 1950; // mismo conteo que «Cada cuánto»
  const hoyF = A / ob.filter((e) => e.pico >= 1.5).length, hoyMF = A / ob.filter((e) => e.pico >= 2).length;
  const V = { nada: VENT.map(([n, a, b]) => ventana(ESC.tend.k, a, b)), cambia: VENT.map(([n, a, b]) => ventana(ESC.cambia.k, a, b)) };
  const fila = (et, hoy, fn) => `<tr><td>${et}</td><td>${hoy}</td>${["nada", "cambia"].map((c) => V[c].map(fn).map((v) => `<td>${v}</td>`).join("")).join("")}</tr>`;
  $("#t-caminos").innerHTML = `<caption>Lo que muestran los 400 futuros en cada camino (ventanas de 20 años: 2041-2060 y 2061-2080)</caption>
    <tr><th rowspan="2">Indicador</th><th rowspan="2">1950-2026 (medido)</th><th colspan="2">Si no se hace nada</th><th colspan="2">Si el mundo cambia</th></tr>
    <tr><th>2050</th><th>2070 *</th><th>2050</th><th>2070 *</th></tr>
    ${fila("Un Niño fuerte cada…", `${f1(hoyF)} años`, (v) => `${f1(v.cadaF)} años`)}
    ${fila("Un Niño muy fuerte cada…", `${f1(hoyMF)} años`, (v) => `${f1(v.cadaMF)} años`)}
    ${fila("Dos o más muy fuertes en esos 20 años", "—", (v) => pct(v.p2))}
    <tr><td>Pico más caliente en temperatura real (mediana)</td><td>${f1(REC_REAL())} °C (2026)</td>${["tend", "cambia"].map((id) => [2041, 2061].map((a) => { const r = realDecadas(ESC[id].k, tipoBase(id)); const ds = r.dec.filter((d) => d.a0 >= a - 4 && d.a0 < a + 16); return `<td>${f1(Math.max(...ds.map((d) => d.p50)))} °C</td>`; }).join("")).join("")}</tr>
    ${fila("El Niño más fuerte de esos 20 años (mediana)", `+${f1(Math.max(...ob.map((e) => e.pico)))} °C (2026)`, (v) => `+${f1(v.pico)} °C`)}
    <tr><td>Calentamiento global sobre 1850-1900 (IPCC; * columna 2070: valor de 2081-2100)</td><td>+1.1 °C (2011-2020)</td><td>${IPCC.nada["hacia 2050"]}</td><td>${IPCC.nada["hacia 2070"]}</td><td>${IPCC.cambia["hacia 2050"]}</td><td>${IPCC.cambia["hacia 2070"]}</td></tr>`;
  const n50 = V.nada[0], c50 = V.cambia[0], n70 = V.nada[1], c70 = V.cambia[1];
  $("#caminos-frase").innerHTML = `Hacia 2050 los dos caminos se parecen: un Niño muy fuerte cada <b>${f1(n50.cadaMF)}</b> años si no se hace nada y cada <b>${f1(c50.cadaMF)}</b> si el mundo cambia (antes: cada ${f1(hoyMF)}). Hacia 2070 se separan: cada <b>${f1(n70.cadaMF)}</b> frente a cada <b>${f1(c70.cadaMF)}</b>, y el planeta estaría ${IPCC.nada["hacia 2070"].split(" ")[0]} frente a ${IPCC.cambia["hacia 2070"].split(" ")[0]} hacia fin de siglo: cada Niño golpearía sobre un mar y un aire mucho más calientes.`;
}
const lienzoCaminos = lienzo("#c-caminos", (ctx, w, h) => {
  const ml = 30, mr = 10, mt = 24, mb = 22, a0 = 2030, a1 = 2090, ymax = 16;
  const X = (a) => ml + ((a - a0) / (a1 - a0)) * (w - ml - mr), Y = (v) => mt + (1 - v / ymax) * (h - mt - mb);
  for (let v = 0; v <= ymax; v += 4) { ctx.strokeStyle = BORDE; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(ml, Y(v)); ctx.lineTo(w - mr, Y(v)); ctx.stroke(); texto(ctx, String(v), ml - 5, Y(v) + 4, { alin: "right", tam: 10.5 }); }
  for (let a = a0; a <= a1; a += 10) texto(ctx, String(a), X(a), h - 6, { alin: "center", tam: 10.5 });
  const curvas = [["Si no se hace nada", ESC.tend.k, COLOR[2]], ["Si el mundo cambia", ESC.cambia.k, FRIO], ["Como 1950-2025", 1, TENUE]];
  let lx = ml + 2;
  for (const [nom, k, col] of curvas) {
    ctx.strokeStyle = col; ctx.lineWidth = k === 1 ? 1.4 : 2.6; ctx.setLineDash(k === 1 ? [5, 4] : []); ctx.beginPath();
    for (let a = a0; a <= a1; a += 2) { const v = ventana(k, a - 10, a + 10).mf100; a === a0 ? ctx.moveTo(X(a), Y(v)) : ctx.lineTo(X(a), Y(v)); }
    ctx.stroke(); ctx.setLineDash([]);
    texto(ctx, nom, lx, 13, { color: col, peso: 700 }); ctx.font = `700 11px ${FUENTE}`; lx += ctx.measureText(nom).width + 14;
  }
  texto(ctx, "Niños muy fuertes por siglo (ventana móvil de 20 años)", w - mr, mt + 12, { alin: "right", tam: 10.5 });
});

const lienzoReal = lienzo("#c-real", (ctx, w, h) => {
  const ml = 34, mr = 10, mt = 26, mb = 24, a0 = 1950, a1 = 2101, y0 = 26.5, y1 = 33;
  const X = (a) => ml + ((a - a0) / (a1 - a0)) * (w - ml - mr), Y = (v) => mt + ((y1 - v) / (y1 - y0)) * (h - mt - mb);
  for (let v = 27; v <= 33; v++) { ctx.strokeStyle = BORDE; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(ml, Y(v)); ctx.lineTo(w - mr, Y(v)); ctx.stroke(); texto(ctx, `${v}°`, ml - 5, Y(v) + 4, { alin: "right", tam: 10.5 }); }
  for (let a = 1960; a <= 2100; a += 20) texto(ctx, String(a), X(a), h - 7, { alin: "center", tam: 10.5 });
  const rec = REC_REAL();
  ctx.setLineDash([6, 4]); ctx.strokeStyle = "#f0abfc"; ctx.lineWidth = 1.3; ctx.beginPath(); ctx.moveTo(ml, Y(rec)); ctx.lineTo(w - mr, Y(rec)); ctx.stroke(); ctx.setLineDash([]);
  texto(ctx, `récord 2026: ${rec.toFixed(1)} °C`, ml + 6, Y(rec) - 6, { color: "#f0abfc", tam: 10.5, peso: 600 });
  // medido: pico de cada año
  ctx.strokeStyle = "#93a7b888"; ctx.lineWidth = 1; ctx.beginPath();
  BASE.n34.picos.forEach(([a, v], i) => (i ? ctx.lineTo(X(a + 0.5), Y(v)) : ctx.moveTo(X(a + 0.5), Y(v)))); ctx.stroke();
  for (const [a, v] of BASE.n34.picos) if (v >= 28.6) { ctx.beginPath(); ctx.arc(X(a + 0.5), Y(v), v >= 29.4 ? 4.5 : 3.5, 0, 7); ctx.fillStyle = v >= 29.4 ? COLOR[3] : COLOR[2]; ctx.fill(); if (v >= 28.8) texto(ctx, String(a), X(a + 0.5), Y(v) - 8, { color: TINTA, tam: 10, alin: "center" }); }
  // futuros: banda del escenario elegido y mediana de «si el mundo cambia» para comparar
  const dibujar = (id, banda, col) => {
    const r = realDecadas(ESC[id].k, tipoBase(id));
    if (banda) { ctx.beginPath(); r.dec.forEach((d, i) => { const x0 = X(d.a0), x1 = X(d.a1); i ? ctx.lineTo(x0, Y(d.p90)) : ctx.moveTo(x0, Y(d.p90)); ctx.lineTo(x1, Y(d.p90)); }); [...r.dec].reverse().forEach((d) => { ctx.lineTo(X(d.a1), Y(d.p10)); ctx.lineTo(X(d.a0), Y(d.p10)); }); ctx.closePath(); ctx.fillStyle = col + "33"; ctx.fill(); }
    ctx.beginPath(); r.dec.forEach((d, i) => { i ? ctx.lineTo(X(d.a0), Y(d.p50)) : ctx.moveTo(X(d.a0), Y(d.p50)); ctx.lineTo(X(d.a1), Y(d.p50)); });
    ctx.strokeStyle = col; ctx.lineWidth = banda ? 2.6 : 2; ctx.setLineDash(banda ? [] : [6, 4]); ctx.stroke(); ctx.setLineDash([]);
  };
  if (estado.esc !== "cambia") dibujar("cambia", false, FRIO);
  dibujar(estado.esc, true, "#ef4444");
  ctx.strokeStyle = "#fff"; ctx.lineWidth = 1.2; ctx.beginPath(); ctx.moveTo(X(2026.9), mt); ctx.lineTo(X(2026.9), h - mb); ctx.stroke();
  let lx = ml + 2;
  for (const [s, col] of [["medido (pico de cada año)", TENUE], [`${ESC[estado.esc].nombre.split(":")[0].split("(")[0].trim()}: pico más caliente de cada década`, "#ef4444"], ...(estado.esc !== "cambia" ? [["si el mundo cambia", FRIO]] : [])]) { texto(ctx, s, lx, 14, { color: col, peso: 700, tam: 10.5 }); ctx.font = `700 10.5px ${FUENTE}`; lx += ctx.measureText(s).width + 14; }
  texto(ctx, "Pacífico central (Niño 3.4), temperatura real del mar en °C", w - mr, h - mb - 6, { alin: "right", tam: 10 });
});
function seccionReal() {
  const id = estado.esc, t = tipoBase(id), r = realDecadas(ESC[id].k, t), rObs = realDecadas(ESC[id].k, "obs"), rec = REC_REAL();
  const d = (rr, a) => rr.dec.find((x) => x.a0 <= a && x.a1 > a);
  const tj = (k, v, dd, n) => `<div class="tarjeta" style="--c:${COLOR[n]}"><div class="k">${k}</div><div class="v">${v}</div><div class="d">${dd}</div></div>`;
  const b50 = baseEn(2050, t), b70 = baseEn(2070, t), bHoy = baseEn(2026, t);
  $("#real-stats").innerHTML =
    tj("Pico más caliente hacia 2050", `${f1(d(r, 2050).p50)} <small>°C</small>`, `mediana de la década 2047-2056 en los 400 futuros · récord 2026: ${f1(rec)}`, 2) +
    tj("Pico más caliente hacia 2070", `${f1(d(r, 2070).p50)} <small>°C</small>`, `década 2067-2076 · con solo la tendencia medida: ${f1(d(rObs, 2070).p50)}`, 3) +
    tj("Supera el récord de 2026", `${pct(r.sup[2050])}`, `de los futuros antes de 2050 · ${pct(r.sup[2070])} antes de 2070`, 3) +
    tj("Mar de fondo más caliente", `+${f1(b70 - bHoy)} <small>°C</small>`, `en 2070 respecto de hoy (+${f1(b50 - bHoy)} en 2050) · ${t === "obs" ? "tendencia medida" : "0.8 × calentamiento global del IPCC"}`, 1);
  $("#nota-real").innerHTML = `Escenario: <b>${ESC[id].nombre}</b>. Temperatura real = normal del mes (1991-2020) + base de calentamiento + anomalía simulada, con un ajuste de ${f1(BASE.meta.ajuste_modelo)} °C para que, con el clima de siempre, el modelo reproduzca los picos medidos. ${t === "nada" ? "Base: emisiones altas (IPCC SSP5-8.5)." : t === "cambia" ? "Base: el mundo baja sus emisiones (IPCC SSP1-2.6)." : `Base: la tendencia medida en esta zona, +${BASE.n34.tendencia_decada.toFixed(2)} °C por década.`}`;
}

// ---------- validación y pie ----------
const o = mod.observado_1950_2025, m = mod.modelo_100k_anios;
$("#t-valid").innerHTML = `<caption>¿El modelo se parece al Pacífico real? Observado 1950-2025 frente a 100 000 años simulados.</caption>
  <tr><th></th><th>Observado</th><th>Modelo</th></tr>
  <tr><td>Desviación estándar (°C)</td><td>${o.sd.toFixed(2)}</td><td>${m.sd.toFixed(2)}</td></tr>
  <tr><td>Asimetría (Niño más intenso que Niña)</td><td>${o.asimetria.toFixed(2)}</td><td>${m.asimetria.toFixed(2)}</td></tr>` +
  ["Niños por siglo (todos)", "Moderados o más por siglo", "Fuertes o más por siglo", "Muy fuertes por siglo"]
    .map((n, i) => `<tr><td>${n}</td><td>${f1(o.por_siglo[i])}</td><td>${f1(m.por_siglo[i])}</td></tr>`).join("");
const ult = obs.inicio * 12 + obs.n34.length - 1;
$("#f-fecha").textContent = new Date(Math.floor(ult / 12), ult % 12, 1).toLocaleDateString("es-PE", { month: "long", year: "numeric" });

tarjetasObservadas();
pintarTodo();
const qs = new URLSearchParams(location.search);
if (ESC[qs.get("esc")]) { estado.esc = qs.get("esc"); pintarTodo(); }
const tramo = (qs.get("tramo") || "").split(",").map(Number);
if (!heroe.falta && tramo.length === 2 && tramo.every(Number.isFinite)) new ResizeObserver((e, ro) => { if (heroe.w) { verTramo(tramo[0], tramo[1]); ro.disconnect(); } }).observe(heroe.c);
else if (!heroe.falta) new IntersectionObserver((e, io) => { if (e[0].isIntersecting) { reproducir(); io.disconnect(); } }).observe(heroe.c);
