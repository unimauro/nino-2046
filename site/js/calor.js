// Mapa animado de la temperatura del mar: la masa de agua caliente moviéndose mes a mes.
// Datos reales: NOAA ERSST v5, anomalía contra 1991-2020. Ver docs/sst_mapa.md, etl/sst_serie.py y etl/sst_global.py.
// Pestañas: "Grandes Niños" (cinco eventos) y "Todo desde 1970". Vistas: Pacífico (rejilla de 2°) y Planeta (4°).
import { crearRng, simular, media3, eventos, tendencia, categoria } from "./modelo.js";
const $ = (s) => document.querySelector(s);
const FUENTE = "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif";
const quieto = matchMedia("(prefers-reduced-motion: reduce)").matches;
const MESL = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "set", "oct", "nov", "dic"];
const COL_CAT = { debil: "#fde68a", moderado: "#fb923c", fuerte: "#ef4444", muy_fuerte: "#a855f7" };
const NOM_CAT = { debil: "débil", moderado: "moderado", fuerte: "fuerte", muy_fuerte: "muy fuerte" };
const C_TIPO = { lluvia_extrema: "#0ea5e9", sequia: "#f59e0b", incendios: "#ef4444", calor: "#f472b6", pesca: "#a78bfa" };
const ESC = 10;
const ETIQ = { "2026": "2026 (medido)", "2027-x": "Verano 2027 · como 1983/98", "2027-r": "Verano 2027 · si se apaga rápido" };

let anom = null, abso = null, mundo = null, obs = null, serieP = null, serieG = null, zonas = null, mod = null, patron = null;
// futuro sintético: índice simulado × patrón histórico de cada celda
const FUT = { on: true, esc: "tend", semilla: 0, T: null, ev: [], lista: [], n12: null, cache: new Map() };
const caja = $("#calor-caja"), c = $("#c-calor"), ctx = c.getContext("2d");
const cs = $("#c-calor-serie"), sctx = cs.getContext("2d");
const est = { pest: "eventos", vista: "pacifico", ev: 0, t: 0, modo: "anom", corriendo: false, cargado: false, vel: 1, zonas: false };
let W = 0, H = 0, SW = 0, SH = 0, rejP = null, rej = null, seriesEv = null, seriesTodo = null;
const hoja = document.createElement("canvas"), hctx = hoja.getContext("2d");

// Mar normal en celeste claro; el calor sube a amarillo, naranja y rojo, y lo más intenso en violeta. El frío, en azul profundo.
const PAL_ANOM = [[-3, [16, 36, 96]], [-1.5, [34, 86, 160]], [-0.5, [110, 172, 214]], [0, [176, 222, 238]], [0.5, [240, 232, 176]], [1, [250, 200, 100]], [2, [242, 135, 40]], [3, [222, 52, 40]], [4, [165, 40, 200]], [6.5, [88, 18, 140]]];
const PAL_ABS = [[18, [37, 52, 148]], [22, [44, 127, 184]], [25, [110, 190, 214]], [27, [176, 222, 238]], [28, [255, 240, 160]], [29, [250, 170, 70]], [30, [228, 60, 36]], [31, [165, 40, 200]], [32, [88, 18, 140]]];
function colorDe(v, pal) {
  if (v <= pal[0][0]) return pal[0][1];
  for (let i = 1; i < pal.length; i++) if (v <= pal[i][0]) {
    const k = (v - pal[i - 1][0]) / (pal[i][0] - pal[i - 1][0]), a = pal[i - 1][1], b = pal[i][1];
    return a.map((x, j) => Math.round(x + (b[j] - x) * k));
  }
  return pal[pal.length - 1][1];
}

// ---------- fuentes de datos ----------
function decodificador(meta, buf) {
  const n = meta.rejilla.nlon * meta.rejilla.nlat, datos = new Int8Array(buf), cache = new Map();
  const [a0, m0] = meta.meses[0].split("-").map(Number), lista = [];
  for (let i = 0; i < meta.n_meses; i++) { const k = m0 - 1 + i; lista.push(`${a0 + Math.floor(k / 12)}-${String((k % 12) + 1).padStart(2, "0")}`); }
  const idx = new Map(lista.map((m, i) => [m, i]));
  const cuadro = (i) => {
    if (cache.has(i)) return cache.get(i);
    const out = new Array(n), base = i * n;
    for (let k = 0; k < n; k++) { const v = datos[base + k]; out[k] = v === -128 ? null : v; }
    if (cache.size > 60) cache.delete(cache.keys().next().value);
    cache.set(i, out); return out;
  };
  return { meta, lista, idx, cuadro, rejilla: meta.rejilla };
}
async function cargarBin(nombre) {
  const [meta, buf] = await Promise.all([fetch(`data/${nombre}.json`).then((r) => r.json()), fetch(`data/${nombre}.bin`).then((r) => r.arrayBuffer())]);
  return decodificador(meta, buf);
}
const nObs = () => serieP.lista.length;
const listaTodo = () => (FUT.on && FUT.T ? serieP.lista.concat(FUT.lista) : serieP.lista);
const meses = () => (est.pest === "serie" ? listaTodo() : anom.eventos[est.ev].meses);
const enFuturo = (i) => est.pest === "serie" && FUT.on && FUT.T && i >= nObs();
function sintetico(tipo, i) { // mapa del mes futuro i: a·T + b·max(T,0)² en cada celda (+ climatología si es temperatura real)
  const clave = `${est.vista}|${tipo}|${i}`;
  if (FUT.cache.has(clave)) return FUT.cache.get(clave);
  const P = patron[est.vista], T = FUT.T[i - nObs()], Tp = Math.max(T, 0) ** 2, mes = +FUT.lista[i - nObs()].slice(5, 7) - 1;
  const cl = tipo === "abs" ? (est.vista === "planeta" ? serieG : serieP).meta.clima[mes] : null;
  const out = P.a.map((a, k) => { if (a === null) return null; const v = (a * T + P.b[k] * Tp) / 100; return cl ? (cl[k] === null ? null : v + cl[k]) : v; });
  if (FUT.cache.size > 80) FUT.cache.delete(FUT.cache.keys().next().value);
  FUT.cache.set(clave, out); return out;
}
const nMeses = () => meses().length;
function cuadro(tipo, i) {
  if (enFuturo(i)) return sintetico(tipo, i);
  const mes = meses()[i];
  if (est.vista === "planeta") {
    const a = serieG.cuadro(serieG.idx.get(mes));
    if (tipo === "anom") return a;
    const cl = serieG.meta.clima[+mes.slice(5, 7) - 1];
    return a.map((v, k) => (v === null || cl[k] === null ? null : v + cl[k]));
  }
  if (est.pest === "serie") {
    const a = serieP.cuadro(i);
    if (tipo === "anom") return a;
    const cl = serieP.meta.clima[+mes.slice(5, 7) - 1];
    return a.map((v, k) => (v === null || cl[k] === null ? null : v + cl[k]));
  }
  return (tipo === "anom" ? anom : abso).eventos[est.ev].cuadros[i];
}
function cuadroEn(tipo, t) { // interpolado entre meses: el calor se desliza en vez de saltar
  const n = nMeses(), i = Math.min(Math.floor(t), n - 1), j = Math.min(i + 1, n - 1), f = t - i;
  const a = cuadro(tipo, i);
  if (f < 1e-3 || i === j) return a;
  const b = cuadro(tipo, j), out = new Array(a.length);
  for (let k = 0; k < a.length; k++) out[k] = a[k] === null || b[k] === null ? a[k] : a[k] + (b[k] - a[k]) * f;
  return out;
}

function proyeccion() {
  const { lon0, lat0, dlon, dlat, nlon, nlat } = rej;
  const L0 = lon0 - dlon / 2, L1 = lon0 + (nlon - 0.5) * dlon, B0 = lat0 - dlat / 2, B1 = lat0 + (nlat - 0.5) * dlat;
  return { L0, L1, B0, B1, X: (lon) => ((lon - L0) / (L1 - L0)) * W, Y: (lat) => ((B1 - lat) / (B1 - B0)) * H };
}
function promedioCaja(q, R, l0, l1, b0, b1) {
  const { lon0, lat0, dlon, dlat, nlon, nlat } = R; let s = 0, n = 0;
  for (let f = 0; f < nlat; f++) { const lat = lat0 + f * dlat; if (lat < b0 || lat > b1) continue;
    for (let k = 0; k < nlon; k++) { const lon = lon0 + k * dlon, v = q[f * nlon + k]; if (lon >= l0 && lon <= l1 && v !== null) { s += v; n++; } } }
  return n ? s / n / ESC : null;
}
function centroCalor(q) { // longitud media ponderada por el exceso sobre +1 °C, en el Pacífico ecuatorial (6S-6N, 120E-70W)
  const { lon0, lat0, dlon, dlat, nlon, nlat } = rej; let s = 0, p = 0;
  for (let f = 0; f < nlat; f++) { const lat = lat0 + f * dlat; if (lat < -6 || lat > 6) continue;
    for (let k = 0; k < nlon; k++) { const lon = lon0 + k * dlon, v = q[f * nlon + k]; if (v === null || lon < 120 || lon > 290) continue; const x = v / ESC - 1; if (x > 0) { s += x * lon; p += x; } } }
  return p > (est.vista === "planeta" ? 0.5 : 2) ? { lon: s / p, peso: p * (est.vista === "planeta" ? 4 : 1) } : null;
}
const tDeMes = (m) => +m.slice(0, 4) + (+m.slice(5, 7) - 1) / 12;
const eventoEn = (t) => (FUT.on && FUT.T && t >= tDeMes(FUT.lista[0]) ? FUT.ev : obs.eventos34).find((e) => t >= e.inicio - 1 / 24 && t < e.fin + 1 / 24);

// polígono lon/lat (-180..180) → trazado continuo dentro del rango del mapa, repetido a ±360 si cruza el borde
function trazarPoligono(P, anillo, rellenar) {
  const L = [];
  let prev = null;
  for (const [lo, la] of anillo) {
    let l = lo < P.L0 - 180 ? lo + 360 : lo;
    if (prev !== null) { while (l - prev > 180) l -= 360; while (prev - l > 180) l += 360; }
    L.push([l, la]); prev = l;
  }
  const mn = Math.min(...L.map((p) => p[0])), mx = Math.max(...L.map((p) => p[0]));
  for (const d of [-360, 0, 360, 720]) {
    if (mx + d < P.L0 || mn + d > P.L1) continue;
    ctx.beginPath(); L.forEach(([l, la], i) => { const x = P.X(l + d), y = P.Y(la); i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); }); ctx.closePath();
    rellenar();
  }
}

// ---------- dibujo del mapa ----------
function pintar() {
  if (!est.cargado || !W) return;
  const { nlon, nlat } = rej, q = cuadroEn(est.modo, est.t), pal = est.modo === "anom" ? PAL_ANOM : PAL_ABS, plan = est.vista === "planeta";
  if (hoja.width !== nlon || hoja.height !== nlat) { hoja.width = nlon; hoja.height = nlat; }
  const img = hctx.createImageData(nlon, nlat);
  for (let f = 0; f < nlat; f++) for (let k = 0; k < nlon; k++) {
    const v = q[f * nlon + k], p = ((nlat - 1 - f) * nlon + k) * 4;
    if (v === null) { img.data[p + 3] = 0; continue; }
    const [r, g, b] = colorDe(v / ESC, pal); img.data[p] = r; img.data[p + 1] = g; img.data[p + 2] = b; img.data[p + 3] = 255;
  }
  hctx.putImageData(img, 0, 0);
  const P = proyeccion(), cw = W / nlon, ch = H / nlat, s = W < 600 ? 0.85 : 1;
  ctx.clearRect(0, 0, W, H);
  ctx.fillStyle = "#9ccfe2"; ctx.fillRect(0, 0, W, H);
  ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = "high";
  ctx.drawImage(hoja, 0, 0, W, H);

  if (est.modo === "abs") { // isoterma de 28 °C
    ctx.strokeStyle = "#ffffff"; ctx.lineWidth = 1.6; ctx.beginPath();
    const sobre = (f, k) => { const v = q[f * nlon + k]; return v !== null && v / ESC >= 28; };
    const hay = (f, k) => q[f * nlon + k] !== null;
    for (let f = 0; f < nlat; f++) for (let k = 0; k < nlon; k++) {
      if (!hay(f, k)) continue; const x = k * cw, y = (nlat - 1 - f) * ch;
      if (k + 1 < nlon && hay(f, k + 1) && sobre(f, k) !== sobre(f, k + 1)) { ctx.moveTo(x + cw, y); ctx.lineTo(x + cw, y + ch); }
      if (f + 1 < nlat && hay(f + 1, k) && sobre(f, k) !== sobre(f + 1, k)) { ctx.moveTo(x, y); ctx.lineTo(x + cw, y); }
    }
    ctx.stroke();
  }

  // continentes
  ctx.fillStyle = "#2b3f50"; ctx.strokeStyle = "#7f97ab"; ctx.lineWidth = 0.7;
  const tierra = () => { ctx.fill(); ctx.stroke(); };
  for (const p of mundo.paises) for (const a of p.poligonos) trazarPoligono(P, a, tierra);

  // zonas afectadas por El Niño (teleconexiones), encima
  if (est.zonas && zonas) {
    ctx.setLineDash([5, 3]); ctx.lineWidth = 1.6;
    for (const z of zonas.zonas) {
      if (!plan && z.ambito !== "latam" && !["indonesia", "australia_oriental", "filipinas", "papua_nueva_guinea", "gran_barrera"].includes(z.id)) continue;
      const col = C_TIPO[z.tipo] || "#fff";
      trazarPoligono(P, z.poligono, () => { ctx.fillStyle = col + "40"; ctx.fill(); ctx.strokeStyle = col; ctx.stroke(); });
    }
    ctx.setLineDash([]);
    zonas.zonas.forEach((z, i) => {
      let l = z.centro[0] < P.L0 - 180 ? z.centro[0] + 360 : z.centro[0]; while (l < P.L0) l += 360; while (l > P.L1) l -= 360;
      const x = P.X(l), y = P.Y(z.centro[1]); if (x < 0 || x > W || y < 0 || y > H) return;
      ctx.beginPath(); ctx.arc(x, y, 8 * s, 0, 7); ctx.fillStyle = "#06121dd9"; ctx.fill(); ctx.strokeStyle = C_TIPO[z.tipo]; ctx.lineWidth = 1.5; ctx.stroke();
      ctx.font = `700 ${9.5 * s}px ${FUENTE}`; ctx.textAlign = "center"; ctx.fillStyle = "#fff"; ctx.fillText(i + 1, x, y + 3.5 * s);
    });
  }

  ctx.setLineDash([3, 5]); ctx.strokeStyle = "#06121d66"; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(0, P.Y(0)); ctx.lineTo(W, P.Y(0)); ctx.stroke(); ctx.setLineDash([]);
  const cajaIdx = (l0, l1, b0, b1, txt) => {
    ctx.strokeStyle = "#06121dcc"; ctx.lineWidth = 1.4; ctx.strokeRect(P.X(l0), P.Y(b1), P.X(l1) - P.X(l0), P.Y(b0) - P.Y(b1));
    rot(txt, P.X(l0) + 3, P.Y(b1) - 4, { tam: 10 });
  };
  cajaIdx(190, 240, -5, 5, "Niño 3.4"); cajaIdx(270, 280, -10, 0, "1+2");

  // rastro del centro de la masa caliente
  const desde = est.pest === "serie" ? Math.max(0, Math.floor(est.t) - 12) : 0, rastro = [];
  for (let i = desde; i <= Math.floor(est.t); i++) rastro.push(centroCalor(cuadro("anom", i)));
  const ahora = centroCalor(cuadroEn("anom", est.t));
  rastro.push(ahora);
  const yR = P.Y(0) + 16 * s;
  ctx.lineWidth = 3; ctx.lineCap = "round"; ctx.strokeStyle = "#7c2d12";
  for (let i = 1; i < rastro.length; i++) {
    if (!rastro[i - 1] || !rastro[i]) continue;
    ctx.globalAlpha = 0.15 + 0.8 * (i / rastro.length);
    ctx.beginPath(); ctx.moveTo(P.X(rastro[i - 1].lon), yR); ctx.lineTo(P.X(rastro[i].lon), yR); ctx.stroke();
  }
  ctx.globalAlpha = 1;
  if (ahora) {
    const x = P.X(ahora.lon), y = P.Y(0), r = 5 + Math.min(10, ahora.peso / 25);
    const g = ctx.createRadialGradient(x, y, 0, x, y, r * 3); g.addColorStop(0, "#fff7cccc"); g.addColorStop(1, "#fff7cc00");
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, r * 3, 0, 7); ctx.fill();
    ctx.beginPath(); ctx.arc(x, y, 5, 0, 7); ctx.fillStyle = "#fff"; ctx.fill(); ctx.strokeStyle = "#06121d"; ctx.lineWidth = 1.5; ctx.stroke();
    rot("centro del calor", x, yR + 15 * s, { tam: 10.5 * s, alin: "center", peso: 700 });
  }

  if (plan) {
    rot("Océano Pacífico", P.X(205), P.Y(22), { tam: 12 * s, peso: 600, alin: "center", color: "#e8eef4" });
    rot("Atlántico", P.X(325), P.Y(18), { tam: 12 * s, peso: 600, alin: "center", color: "#e8eef4" });
    rot("Índico", P.X(78), P.Y(-22), { tam: 12 * s, peso: 600, alin: "center", color: "#e8eef4" });
    rot("Perú", P.X(286), P.Y(-11), { tam: 10.5 * s, peso: 600, alin: "right" });
  } else {
    rot("Indonesia", P.X(122), P.Y(-6), { tam: 11 * s, peso: 600 });
    rot("Australia", P.X(135), P.Y(-21), { tam: 11 * s, peso: 600 });
    rot("Perú", P.X(286), P.Y(-11), { tam: 11 * s, peso: 600, alin: "right" });
    rot("Piura ●", P.X(279.3), P.Y(-5.2) + 4, { tam: 10 * s, alin: "right" });
  }

  // fecha, lectura del mes y episodio
  const im = Math.min(Math.round(est.t), nMeses() - 1), mm = meses()[im], [a, m] = mm.split("-").map(Number), qa = cuadroEn("anom", est.t);
  const v34 = promedioCaja(qa, rej, 190, 240, -5, 5), v12 = promedioCaja(qa, rej, 270, 280, -10, 0);
  const sg = (v) => `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(1)} °C`;
  rot(`${MESL[m - 1]} ${a}`, W - 10, 28 * s, { tam: 24 * s, peso: 700, alin: "right", sombra: true });
  if (v34 !== null) rot(`Pacífico central ${sg(v34)} · costa ${sg(v12)}`, W - 10, 46 * s, { tam: 12 * s, alin: "right", sombra: true });
  const e = eventoEn(tDeMes(mm));
  if (e) rot(`Niño ${NOM_CAT[e.cat]}${e.en_curso ? " · en curso" : ""}${enFuturo(im) ? " (simulado)" : ""}`, W - 10, 63 * s, { tam: 12 * s, alin: "right", color: COL_CAT[e.cat], peso: 700, sombra: true });
  if (enFuturo(im)) {
    rot("SIMULADO · no es pronóstico", 12, 28 * s, { tam: 17 * s, peso: 800, color: "#fbbf24", sombra: true });
    rot(`${ESCF[FUT.esc].nombre} · futuro n.° ${FUT.semilla + 1}`, 12, 46 * s, { tam: 11.5 * s, color: "#fde68a", sombra: true });
  }
  if (mm === anom.meta.ultimo_mes) rot("datos preliminares", W - 10, 79 * s, { tam: 11 * s, alin: "right", color: "#fbbf24", sombra: true });
  const evP = est.pest === "eventos" ? anom.eventos[est.ev] : null;
  if (evP?.proy_desde && im >= evP.proy_desde) {
    rot("PROYECCIÓN · no es pronóstico", 12, 28 * s, { tam: 17 * s, peso: 800, color: "#fbbf24", sombra: true });
    rot(evP.id === "2027-x" ? "sigue como los Niños de 1983 y 1998" : "se apaga rápido, como 2016 y 2024", 12, 46 * s, { tam: 11.5 * s, color: "#fde68a", sombra: true });
  }
  if (est.vista === "pacifico") costaPeru(cuadroEn("abs", est.t), s);
  rot("unimauro.github.io · Creemos en el Amor de los Seres Humanos", 10, H - 8, { tam: 10 * s, color: "#fde68a" });
  const sl = $("#calor-mes"); sl.max = nMeses() - 1; sl.value = est.t;
  $("#calor-fecha").textContent = `${MESL[m - 1]} ${a}`;
  pintarSerie();
}
// temperatura real del mar frente a cada tramo de la costa (celda oceánica más cercana a la costa, rejilla de 2°)
const TRAMOS = [[-4, "Tumbes"], [-6, "Piura · Lambayeque"], [-8, "La Libertad"], [-10, "Áncash"], [-12, "Lima"], [-14, "Ica"]];
let celdasCosta = null;
function costaPeru(q, s) {
  if (!q) return;
  const R = rejP;
  if (!celdasCosta) {
    const ref = abso.eventos[0].cuadros[0];
    celdasCosta = TRAMOS.map(([lat, nom]) => {
      const f = Math.round((lat - R.lat0) / R.dlat); let k = -1;
      for (let c = 0; c < R.nlon; c++) if (R.lon0 + c * R.dlon < 290 && ref[f * R.nlon + c] !== null) k = c;
      return { nom, i: f * R.nlon + k };
    });
  }
  const fil = 15 * s, w = 218 * s, h = fil * (TRAMOS.length + 1) + 12 * s, x = W - w - 8, y = H - h - 8;
  ctx.fillStyle = "#06121dd9"; ctx.beginPath(); ctx.roundRect(x, y, w, h, 8); ctx.fill();
  rot("Mar frente a la costa (°C real)", x + 8, y + 15 * s, { tam: 10.5 * s, peso: 700, color: "#e8eef4" });
  celdasCosta.forEach(({ nom, i }, n) => {
    const v = q[i] === null ? null : q[i] / ESC, yy = y + 15 * s + fil * (n + 1);
    const col = v === null ? "#93a7b8" : v >= 27 ? "#f87171" : v >= 26 ? "#fb923c" : "#93a7b8";
    ctx.fillStyle = col; ctx.beginPath(); ctx.arc(x + 12, yy - 4 * s, 4 * s, 0, 7); ctx.fill();
    rot(nom, x + 22, yy, { tam: 10.5 * s, color: "#e8eef4" });
    rot(v === null ? "—" : `${v.toFixed(1)}${v >= 27 ? " · lluvias" : ""}`, x + w - 8, yy, { tam: 10.5 * s, alin: "right", peso: 700, color: col });
  });
}
function rot(txt, x, y, o = {}) {
  ctx.font = `${o.peso || 500} ${o.tam || 11}px ${FUENTE}`; ctx.textAlign = o.alin || "left";
  ctx.strokeStyle = "#06121dd9"; ctx.lineWidth = o.sombra ? 4.5 : 3.5; ctx.lineJoin = "round"; ctx.strokeText(txt, x, y);
  ctx.fillStyle = o.color || "#f8fafc"; ctx.fillText(txt, x, y);
}

// ---------- serie bajo el mapa (siempre con la rejilla del Pacífico) ----------
const SM = { ml: 30, mr: 10, mt: 14, mb: 18 };
function seriesDe(n, get) { const out = []; for (let i = 0; i < n; i++) { const q = get(i); out.push([promedioCaja(q, rejP, 190, 240, -5, 5), promedioCaja(q, rejP, 270, 280, -10, 0)]); } return out; }
function pintarSerie() {
  if (!SW) return;
  const todo = est.pest === "serie", d = todo ? (FUT.on && FUT.T ? seriesTodo.concat(FUT.serie) : seriesTodo) : seriesEv[est.ev], n = d.length, { ml, mr, mt, mb } = SM, maxV = 7, minV = -3;
  const X = (i) => ml + (i / Math.max(1, n - 1)) * (SW - ml - mr), Y = (v) => mt + ((maxV - v) / (maxV - minV)) * (SH - mt - mb);
  sctx.clearRect(0, 0, SW, SH);
  if (todo && FUT.on && FUT.T) { // zona simulada
    const xf = X(nObs()); sctx.fillStyle = "#fbbf2414"; sctx.fillRect(xf, mt, SW - mr - xf, SH - mt - mb);
    sctx.fillStyle = "#fbbf24"; sctx.font = `700 10px ${FUENTE}`; sctx.textAlign = "left"; sctx.fillText("simulado →", xf + 4, SH - mb - 4);
  }
  if (todo) {
    const t0 = tDeMes(serieP.lista[0]);
    for (const e of (FUT.on && FUT.T ? obs.eventos34.concat(FUT.ev) : obs.eventos34)) {
      if (e.fin < t0 || e.cat === "debil") continue;
      const x0 = X((e.inicio - t0) * 12), x1 = X((e.fin - t0) * 12);
      sctx.fillStyle = COL_CAT[e.cat] + "38"; sctx.fillRect(x0, mt, Math.max(2, x1 - x0), SH - mt - mb);
      if (e.cat === "muy_fuerte" || (e.cat === "fuerte" && SW > 700)) { sctx.fillStyle = COL_CAT[e.cat]; sctx.font = `700 10px ${FUENTE}`; sctx.textAlign = "center"; sctx.fillText(String(Math.floor(Math.round(e.pico_t * 12) / 12)), (x0 + x1) / 2, mt + 20); }
    }
  }
  sctx.font = `10px ${FUENTE}`; sctx.fillStyle = "#93a7b8"; sctx.textAlign = "right"; sctx.lineWidth = 1;
  for (const v of [-2, 0, 2, 4, 6]) { sctx.strokeStyle = v === 0 ? "#ffffff44" : "#1c3549"; sctx.beginPath(); sctx.moveTo(ml, Y(v)); sctx.lineTo(SW - mr, Y(v)); sctx.stroke(); sctx.fillText(`${v > 0 ? "+" : ""}${v}`, ml - 5, Y(v) + 3); }
  sctx.textAlign = "center";
  meses().forEach((mm, i) => {
    const [a, m] = mm.split("-").map(Number);
    if (todo ? m === 1 && a % (n > 1000 ? (SW > 700 ? 10 : 20) : SW > 700 ? 5 : 10) === 0 : m === 1 || m === 7) sctx.fillText(todo ? String(a) : `${MESL[m - 1]} ${String(a).slice(2)}`, X(i), SH - 4);
  });
  [[0, "#fb923c", "Pacífico central (Niño 3.4)"], [1, "#f472b6", "Costa del Perú (Niño 1+2)"]].forEach(([j, col, txt], idx) => {
    sctx.beginPath(); d.forEach((p, i) => (i ? sctx.lineTo(X(i), Y(p[j])) : sctx.moveTo(X(i), Y(p[j])))); sctx.strokeStyle = col; sctx.lineWidth = todo ? 1.3 : 2; sctx.stroke();
    sctx.fillStyle = col; sctx.textAlign = "left"; sctx.font = `600 10px ${FUENTE}`; sctx.fillText(txt, ml + 6 + idx * (SW < 520 ? 140 : 180), mt - 3);
  });
  const x = X(est.t); sctx.strokeStyle = "#fff"; sctx.lineWidth = 1.5; sctx.beginPath(); sctx.moveTo(x, mt); sctx.lineTo(x, SH - mb); sctx.stroke();
}

// ---------- textos y leyenda ----------
const TEXTOS = {
  "2027-x": "<b>Verano 2027, si sigue como 1983 y 1998.</b> Proyección, no pronóstico: hasta octubre de 2026 es lo medido; de noviembre a junio, el calor evoluciona como en esos dos Niños extraordinarios. El mar frente a la costa pasa los 27 °C primero en Tumbes y Piura (noviembre-diciembre), luego en Lambayeque y La Libertad, y después en Áncash; Lima e Ica se acercan en enero-febrero. El pico es en febrero-marzo y baja despacio desde abril. Mira el recuadro de la costa.",
  "2027-r": "<b>Verano 2027, si se apaga rápido como 2016 y 2024.</b> Proyección, no pronóstico. Aun en este caso, febrero de 2027 llega a 28-29 °C frente al norte, el nivel de los meses de desastre de 1998 y 2017, y el mar se enfría desde abril, primero en el sur.",
  "1982-83": "<b>1982-83.</b> Llegó sin aviso. El agua caliente se extiende desde el centro del Pacífico hasta la costa y frente al Perú supera los +6 °C en el otoño de 1983: lluvias en el norte y sequía en el sur.",
  "1997-98": "<b>1997-98.</b> El calor cruza el océano entre abril y noviembre de 1997 y se acumula frente a Ecuador y el Perú, con más de +5 °C. Fue el primer Niño pronosticado con meses de anticipación.",
  "2015-16": "<b>2015-16.</b> Tan intenso como 1997 en el Pacífico central, pero el calor se quedó más lejos de la costa: el norte del Perú tuvo lluvias moderadas. Por eso intensidad en el índice no es lo mismo que daño.",
  "2023-24": "<b>2023-24.</b> Empezó por la costa: en marzo y abril de 2023 el mar frente a Piura se calentó primero (Niño costero, ciclón Yaku) y después el calor se extendió hacia el oeste.",
  "2026": "<b>2026, en curso.</b> El calor frente al Perú ya supera lo visto en 1983 y 1998 en esta rejilla, y el Pacífico central está en +3 °C. Los últimos meses son preliminares.",
};
function leyenda() {
  const pal = est.modo === "anom" ? PAL_ANOM : PAL_ABS, a = pal[0][0], b = pal[pal.length - 1][0];
  const paradas = Array.from({ length: 13 }, (_, i) => { const v = a + ((b - a) * i) / 12, [r, g, bl] = colorDe(v, pal); return `rgb(${r},${g},${bl}) ${((i / 12) * 100).toFixed(1)}%`; });
  const marcas = est.modo === "anom" ? [-3, 0, 2, 4, 6] : [18, 22, 26, 28, 31];
  $("#calor-ley").innerHTML = `<div class="barra" style="background:linear-gradient(90deg,${paradas.join(",")})"></div>
    <div class="marcas">${marcas.map((v) => `<span style="left:${((v - a) / (b - a)) * 100}%">${v > 0 && est.modo === "anom" ? "+" : ""}${v}</span>`).join("")}</div>
    <p>${est.modo === "anom" ? "Anomalía de temperatura del mar (°C) respecto del promedio 1991-2020. Celeste: normal. Violeta: +4 °C o más" : "Temperatura del mar (°C). Línea blanca: 28 °C, cerca del umbral a partir del cual el mar alimenta lluvias intensas. Violeta: 31 °C o más"}. Punto blanco: centro de la masa caliente del Pacífico y su recorrido.${est.zonas ? " Contornos punteados: zonas con impacto documentado de El Niño (ver “Dónde golpea”)." : ""}</p>`;
  const base = est.pest === "serie"
    ? "<b>Todo desde 1970, y después un futuro simulado hasta 2100.</b> Los mapas posteriores a octubre de 2026 son sintéticos: el índice que produce el modelo multiplicado por el patrón con que cada punto del océano respondió a El Niño entre 1970 y 2026. Reproducen bien el Pacífico central, pero en la costa del Perú el patrón explica solo la mitad de la variación: los Niños costeros, como 2017, no salen. 682 meses observados. El calor aparece y desaparece cada pocos años; los grandes Niños (1972, 1982, 1997, 2015 y 2026, en violeta abajo) llevan el calor hasta la costa del Perú. Usa ◀ ▶ para saltar de un Niño fuerte al siguiente."
    : TEXTOS[anom.eventos[est.ev].id] || "";
  $("#calor-texto").innerHTML = base + (est.vista === "planeta" ? " <i>En la vista del planeta (rejilla de 4°) se ve que el calor de El Niño es sobre todo del Pacífico tropical; el Índico y el Atlántico tropical suelen calentarse unos meses después, y otros mares también varían por causas propias.</i>" : "");
}

// ---------- animación ----------
const msMes = () => (est.pest === "serie" ? 220 : 900) / est.vel;
let raf = 0, reloj = 0, tPrev = 0, alFin = null;
function terminar() { pausar(); const f = alFin; alFin = null; f?.(); }
function cuadroAnim(ts) {
  if (!est.corriendo) return;
  const dt = tPrev ? Math.min(ts - tPrev, 100) : 16; tPrev = ts;
  est.t = Math.min(nMeses() - 1, est.t + dt / msMes());
  pintar();
  if (est.t >= nMeses() - 1) return terminar();
  raf = requestAnimationFrame(cuadroAnim);
}
function reproducir(alTerminar) {
  pausar(); alFin = alTerminar || null;
  if (est.t >= nMeses() - 1) est.t = 0;
  est.corriendo = true; $("#calor-play").textContent = "❚❚ Pausar";
  if (quieto) { est.t = Math.floor(est.t); pintar(); reloj = setInterval(() => { if (est.t >= nMeses() - 1) return terminar(); est.t += 1; pintar(); }, Math.max(400, msMes())); return; }
  tPrev = 0; raf = requestAnimationFrame(cuadroAnim);
}
function pausar() { cancelAnimationFrame(raf); clearInterval(reloj); est.corriendo = false; $("#calor-play").textContent = "▶ Reproducir"; }

// ---------- carga y cambios de estado ----------
async function asegurar() {
  const tareas = [];
  if (est.pest === "serie" && !serieP) tareas.push(cargarBin("sst_serie").then((s) => { serieP = s; seriesTodo = seriesDe(s.lista.length, (i) => s.cuadro(i)); }));
  if (est.pest === "serie" && !patron) tareas.push(Promise.all([fetch("data/patron_enso.json").then((r) => r.json()), fetch("data/modelo.json").then((r) => r.json())]).then(([p, m]) => { patron = p; mod = m; }));
  if (est.vista === "planeta" && !serieG) tareas.push(cargarBin("sst_global").then((s) => { serieG = s; }));
  if (est.zonas && !zonas) tareas.push(fetch("data/zonas_mundo.json").then((r) => r.json()).then((z) => { zonas = z; }));
  if (tareas.length) { $("#calor-estado").textContent = "Cargando datos de NOAA…"; await Promise.all(tareas); $("#calor-estado").textContent = ""; }
  rej = est.vista === "planeta" ? serieG.rejilla : rejP;
  if (est.pest === "serie" && FUT.on && !FUT.T) generarFuturo();
}
const T0F = () => mod.inicio_futuro.anio + mod.inicio_futuro.mes / 12;
const ESCF = {
  tend: { nombre: "Si no se hace nada", k: () => tendencia(obs, mod, T0F(), 1) },
  cambia: { nombre: "Si el mundo cambia", k: () => Object.assign((m) => { const a = T0F() + m / 12, k0 = mod.escala_ruido["1.5"]; return a <= 2050 ? k0 + (1.27 - k0) * Math.max(0, a - 2027) / 23 : 1.27 + (0.13 * (a - 2050)) / 50; }, { id: "cambia" }) },
  tend2: { nombre: "Tendencia acelerada (×2)", k: () => tendencia(obs, mod, T0F(), 2) },
  altas: { nombre: "Si sigue subiendo (+17 %)", k: () => mod.escala_ruido["2.0"] },
  estres: { nombre: "Prueba de estrés (+40 %)", k: () => 1.4 },
};
function generarFuturo() { // un futuro: noviembre de 2026 estimado con el índice de NOAA y luego el modelo hasta 2100
  const ini = mod.estados_iniciales[FUT.semilla % mod.estados_iniciales.length], meses = Math.round((2101 - T0F()) * 12);
  const x = media3(simular(mod.parametros, ESCF[FUT.esc].k(), meses, mod.inicio_futuro.mes, ini[0], ini[1], crearRng(4242 + FUT.semilla * 977)));
  const ultObs = serieP.lista[serieP.lista.length - 1], [a0, m0] = ultObs.split("-").map(Number), lista = [];
  const T = [obs.n34[obs.n34.length - 1], ...x];
  for (let i = 0; i < T.length; i++) { const k = m0 + i; lista.push(`${a0 + Math.floor(k / 12)}-${String((k % 12) + 1).padStart(2, "0")}`); }
  const t0 = tDeMes(lista[0]);
  FUT.T = Float32Array.from(T); FUT.lista = lista; FUT.cache.clear();
  FUT.ev = eventos(FUT.T, t0).filter((e) => !e.abierto).map((e) => ({ ...e, cat: categoria(e.pico), simulado: true }));
  const P = patron.pacifico, R = P.rejilla, c12 = [];
  for (let f = 0; f < R.nlat; f++) { const lat = R.lat0 + f * R.dlat; if (lat < -10 || lat > 0) continue; for (let k = 0; k < R.nlon; k++) { const lon = R.lon0 + k * R.dlon; if (lon >= 270 && lon <= 280 && P.a[f * R.nlon + k] !== null) c12.push(f * R.nlon + k); } }
  const A12 = c12.reduce((s, k) => s + P.a[k], 0) / c12.length / 1000, B12 = c12.reduce((s, k) => s + P.b[k], 0) / c12.length / 1000;
  FUT.serie = Array.from(FUT.T, (t) => [t, A12 * t + B12 * Math.max(t, 0) ** 2]);
  const fuertes = FUT.ev.filter((e) => e.pico >= 1.5), mf = FUT.ev.filter((e) => e.pico >= 2), sup = FUT.ev.filter((e) => e.pico > (obs.eventos34.find((x) => x.en_curso)?.pico ?? 9));
  $("#calor-fut-res").innerHTML = `En este futuro (${ESCF[FUT.esc].nombre.toLowerCase()}): <b>${fuertes.length}</b> Niños fuertes entre 2027 y 2100 (uno cada ${(74 / Math.max(1, fuertes.length)).toFixed(1)} años), <b>${mf.length}</b> muy fuertes y <b>${sup.length}</b> más intensos que 2026${sup.length ? ` (${sup.map((e) => Math.floor(Math.round(e.pico_t * 12) / 12)).join(", ")})` : ""}. Es uno de miles posibles: pide otro para comparar.`;
}
async function cargar() {
  if (est.cargado) return;
  $("#calor-estado").textContent = "Cargando datos de NOAA…";
  let proy;
  [anom, abso, mundo, obs, proy] = await Promise.all(["sst_eventos", "sst_absoluta", "mundo", "observado", "sst_proy"].map((n) => fetch(`data/${n}.json`).then((r) => r.json()).catch(() => null)));
  if (proy) { anom.eventos.push(...proy.anom); abso.eventos.push(...proy.abs); } // verano 2027 proyectado (etl/sst_proy.py)
  rejP = rej = anom.rejilla;
  seriesEv = anom.eventos.map((e) => seriesDe(e.cuadros.length, (i) => e.cuadros[i]));
  $("#calor-ev").innerHTML = anom.eventos.map((e, i) => [i, e]).reverse().map(([i, e]) => `<button data-i="${i}"${e.proy_desde ? ' class="proy"' : ""}>${ETIQ[e.id] || e.id}</button>`).join("");
  const qs = new URLSearchParams(location.search), q = qs.get("calor"), iq = anom.eventos.findIndex((e) => e.id === q);
  const i26 = anom.eventos.findIndex((e) => e.id === "2027-x");
  est.ev = iq >= 0 ? iq : i26;
  if (q === "todo") est.pest = "serie";
  if (qs.get("vista_calor") === "planeta") est.vista = "planeta";
  if (qs.get("zonas_calor") === "1") est.zonas = true;
  await asegurar();
  est.cargado = true; $("#calor-estado").textContent = "";
  if (iq >= 0) {
    let mx = -1e9;
    anom.eventos[iq].cuadros.forEach((qq, i) => { const m = Math.max(...qq.filter((v) => v !== null)); if (m > mx) { mx = m; est.t = i; } });
  }
  marcar(); leyenda(); medir(); pintar();
  if (iq < 0 && q !== "todo") est.t = anom.eventos[est.ev].proy_desde ? anom.eventos[est.ev].proy_desde - 1 : nMeses() - 1, pintar();
  const mq = qs.get("mes_calor"), im = mq ? meses().indexOf(mq) : -1; // p. ej. ?calor=todo&mes_calor=2041-01
  if (im >= 0) { est.t = im; pintar(); }
}
async function cambiar(cambios, reiniciar) {
  const seguia = est.corriendo; pausar();
  Object.assign(est, cambios);
  if (reiniciar) est.t = 0;
  await asegurar(); marcar(); leyenda(); medir(); pintar();
  if ((reiniciar || seguia) && !quieto) reproducir();
}
function marcar() {
  document.querySelectorAll("#calor-pest button").forEach((b) => b.classList.toggle("on", b.dataset.p === est.pest));
  document.querySelectorAll("#calor-vista button").forEach((b) => b.classList.toggle("on", b.dataset.v === est.vista));
  $("#calor-ev").hidden = est.pest === "serie";
  $("#calor-saltos").hidden = est.pest !== "serie";
  $("#calor-fut").hidden = est.pest !== "serie";
  document.querySelectorAll("#calor-fut-esc button").forEach((b) => b.classList.toggle("on", b.dataset.e === FUT.esc));
  $("#calor-fut-on").checked = FUT.on;
  caja.classList.toggle("planeta", est.vista === "planeta");
  $("#calor-zonas").classList.toggle("on", est.zonas);
  document.querySelectorAll("#calor-ev button").forEach((b) => b.classList.toggle("on", +b.dataset.i === est.ev));
  document.querySelectorAll("#calor-modo button").forEach((b) => b.classList.toggle("on", b.dataset.modo === est.modo));
  document.querySelectorAll("#calor-vel button").forEach((b) => b.classList.toggle("on", +b.dataset.v === est.vel));
}
function medir() {
  const dpr = Math.min(devicePixelRatio || 1, 2.5);
  const r = caja.getBoundingClientRect(); W = r.width; H = r.height; c.width = Math.round(W * dpr); c.height = Math.round(H * dpr); ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  const r2 = cs.parentElement.getBoundingClientRect(); SW = r2.width; SH = r2.height; cs.width = Math.round(SW * dpr); cs.height = Math.round(SH * dpr); sctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}
function saltar(dir) { // al siguiente/anterior Niño fuerte o muy fuerte (mes de su pico)
  if (est.pest !== "serie") return;
  const t0 = tDeMes(serieP.lista[0]), ahora = t0 + est.t / 12;
  const fuertes = (FUT.on && FUT.T ? obs.eventos34.concat(FUT.ev) : obs.eventos34).filter((e) => e.pico >= 1.5 && e.pico_t >= t0).map((e) => e.pico_t).sort((a, b) => a - b);
  const dest = dir > 0 ? fuertes.find((t) => t > ahora + 0.05) : [...fuertes].reverse().find((t) => t < ahora - 0.05);
  if (dest === undefined) return;
  pausar(); est.t = Math.min(nMeses() - 1, Math.max(0, Math.round((dest - t0) * 12))); pintar();
}

// ---------- controles ----------
$("#calor-pest").onclick = (e) => { const p = e.target.dataset?.p; if (p && p !== est.pest) cambiar({ pest: p }, true); };
$("#calor-vista").onclick = (e) => { const v = e.target.dataset?.v; if (v && v !== est.vista) cambiar({ vista: v }, false); };
$("#calor-zonas").onclick = () => cambiar({ zonas: !est.zonas }, false);
$("#calor-ev").onclick = (e) => { const i = e.target.dataset?.i; if (i !== undefined) cambiar({ ev: +i }, true); };
$("#calor-modo").onclick = (e) => { const m = e.target.dataset?.modo; if (!m) return; est.modo = m; marcar(); leyenda(); pintar(); };
$("#calor-vel").onclick = (e) => { const v = e.target.dataset?.v; if (!v) return; est.vel = +v; marcar(); };
$("#calor-saltos").onclick = (e) => { const d = e.target.dataset?.d; if (d) saltar(+d); };
function rehacerFuturo(cambios) {
  pausar(); Object.assign(FUT, cambios); FUT.T = null;
  if (FUT.on) generarFuturo(); else $("#calor-fut-res").textContent = "";
  if (est.t > nMeses() - 1) est.t = nMeses() - 1;
  marcar(); pintar();
}
$("#calor-fut-esc").onclick = (e) => { const x = e.target.dataset?.e; if (x) rehacerFuturo({ esc: x }); };
$("#calor-fut-otro").onclick = () => rehacerFuturo({ semilla: FUT.semilla + 1 });
$("#calor-fut-on").onchange = (e) => rehacerFuturo({ on: e.target.checked });
$("#calor-fut-ir").onclick = () => { pausar(); est.t = nObs() - 1; pintar(); reproducir(); };
$("#calor-play").onclick = () => (est.corriendo ? pausar() : reproducir());
$("#calor-mes").oninput = (e) => { pausar(); est.t = +e.target.value; pintar(); };
cs.addEventListener("pointerdown", (e) => {
  if (!est.cargado) return;
  const mover = (ev) => { const r = cs.getBoundingClientRect(), f = (ev.clientX - r.left - SM.ml) / (r.width - SM.ml - SM.mr); pausar(); est.t = Math.max(0, Math.min(nMeses() - 1, f * (nMeses() - 1))); pintar(); };
  mover(e); cs.setPointerCapture(e.pointerId); cs.onpointermove = mover; cs.onpointerup = () => { cs.onpointermove = null; };
});
$("#calor-video").onclick = (ev) => {
  const b = ev.currentTarget;
  if (!window.MediaRecorder || !c.captureStream) { b.textContent = "Este navegador no graba video"; return; }
  const tipo = ["video/mp4", "video/webm;codecs=vp9", "video/webm"].find((t) => MediaRecorder.isTypeSupported(t));
  const rec = new MediaRecorder(c.captureStream(30), { mimeType: tipo, videoBitsPerSecond: 6e6 }), trozos = [];
  rec.ondataavailable = (e) => trozos.push(e.data);
  rec.onstop = () => {
    const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob(trozos, { type: tipo }));
    a.download = `el-nino-${est.pest === "serie" ? "1970-2026" : anom.eventos[est.ev].id}-${est.vista}.` + (tipo.includes("mp4") ? "mp4" : "webm"); a.click();
    b.textContent = "● Grabar video"; b.classList.remove("grabando");
  };
  b.textContent = "Grabando…"; b.classList.add("grabando"); pausar(); est.t = 0;
  rec.start(); reproducir(() => setTimeout(() => rec.stop(), 1200));
};

new ResizeObserver(() => { if (est.cargado) { medir(); pintar(); } }).observe(caja);
new IntersectionObserver((e, io) => { if (e[0].isIntersecting) { cargar(); io.disconnect(); } }, { rootMargin: "400px" }).observe(caja);
