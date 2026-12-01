// Mapa animado del Pacífico tropical: la masa de agua caliente moviéndose mes a mes.
// Datos reales: NOAA ERSST v5 (rejilla de 2°), anomalía contra 1991-2020. Ver docs/sst_mapa.md y etl/sst_serie.py.
// Dos pestañas: "Grandes Niños" (cinco eventos, 18 meses cada uno) y "Todo desde 1970" (serie continua).
const $ = (s) => document.querySelector(s);
const FUENTE = "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif";
const quieto = matchMedia("(prefers-reduced-motion: reduce)").matches;
const MESL = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "set", "oct", "nov", "dic"];
const COL_CAT = { debil: "#fde68a", moderado: "#fb923c", fuerte: "#ef4444", muy_fuerte: "#a855f7" };
const NOM_CAT = { debil: "débil", moderado: "moderado", fuerte: "fuerte", muy_fuerte: "muy fuerte" };

let anom = null, abso = null, mundo = null, obs = null, serie = null;
const caja = $("#calor-caja"), c = $("#c-calor"), ctx = c.getContext("2d");
const cs = $("#c-calor-serie"), sctx = cs.getContext("2d");
const est = { pest: "eventos", ev: 0, t: 0, modo: "anom", corriendo: false, cargado: false, vel: 1 };
let W = 0, H = 0, SW = 0, SH = 0, rej = null, seriesEv = null, seriesTodo = null;
const hoja = document.createElement("canvas"), hctx = hoja.getContext("2d");

// Sobre fondo oscuro: el centro es oscuro y el brillo crece con la magnitud. Lo más intenso, en violeta.
const PAL_ANOM = [[-3, [150, 205, 255]], [-1.5, [60, 125, 190]], [-0.5, [26, 58, 88]], [0, [16, 30, 44]], [0.5, [70, 48, 30]], [1, [150, 80, 28]], [2, [235, 125, 35]], [3, [240, 55, 45]], [4, [170, 50, 220]], [6.5, [230, 200, 255]]];
const PAL_ABS = [[18, [37, 52, 148]], [22, [44, 127, 184]], [25, [65, 182, 196]], [27, [161, 218, 180]], [28, [255, 255, 178]], [29, [254, 178, 76]], [30, [240, 59, 32]], [31, [170, 50, 220]], [32, [230, 200, 255]]];
function colorDe(v, pal) {
  if (v <= pal[0][0]) return pal[0][1];
  for (let i = 1; i < pal.length; i++) if (v <= pal[i][0]) {
    const k = (v - pal[i - 1][0]) / (pal[i][0] - pal[i - 1][0]), a = pal[i - 1][1], b = pal[i][1];
    return a.map((x, j) => Math.round(x + (b[j] - x) * k));
  }
  return pal[pal.length - 1][1];
}

// ---------- fuente de datos según la pestaña ----------
const NCEL = () => rej.nlon * rej.nlat;
const cacheSerie = new Map();
function cuadroSerie(i) { // anomalía ×10 con null en tierra, desde el Int8Array
  if (cacheSerie.has(i)) return cacheSerie.get(i);
  const n = NCEL(), out = new Array(n), base = i * n;
  for (let k = 0; k < n; k++) { const v = serie.datos[base + k]; out[k] = v === -128 ? null : v; }
  if (cacheSerie.size > 60) cacheSerie.delete(cacheSerie.keys().next().value);
  cacheSerie.set(i, out); return out;
}
const mesesSerie = () => serie.lista;
const meses = () => (est.pest === "serie" ? mesesSerie() : anom.eventos[est.ev].meses);
const nMeses = () => meses().length;
function cuadro(tipo, i) {
  if (est.pest === "serie") {
    const a = cuadroSerie(i);
    if (tipo === "anom") return a;
    const cl = serie.meta.clima[+mesesSerie()[i].slice(5, 7) - 1];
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
const ESC = 10;

function proyeccion() {
  const { lon0, lat0, dlon, dlat, nlon, nlat } = rej;
  const L0 = lon0 - dlon / 2, L1 = lon0 + (nlon - 0.5) * dlon, B0 = lat0 - dlat / 2, B1 = lat0 + (nlat - 0.5) * dlat;
  return { L0, L1, B0, B1, X: (lon) => ((lon - L0) / (L1 - L0)) * W, Y: (lat) => ((B1 - lat) / (B1 - B0)) * H };
}
const lon360 = (lon) => (lon < 0 ? lon + 360 : lon);
function promedioCaja(q, l0, l1, b0, b1) {
  const { lon0, lat0, dlon, dlat, nlon, nlat } = rej; let s = 0, n = 0;
  for (let f = 0; f < nlat; f++) { const lat = lat0 + f * dlat; if (lat < b0 || lat > b1) continue;
    for (let k = 0; k < nlon; k++) { const lon = lon0 + k * dlon, v = q[f * nlon + k]; if (lon >= l0 && lon <= l1 && v !== null) { s += v; n++; } } }
  return n ? s / n / ESC : null;
}
function centroCalor(q) { // longitud media ponderada por el exceso sobre +1 °C, entre 6S y 6N
  const { lon0, lat0, dlon, dlat, nlon, nlat } = rej; let s = 0, p = 0;
  for (let f = 0; f < nlat; f++) { const lat = lat0 + f * dlat; if (lat < -6 || lat > 6) continue;
    for (let k = 0; k < nlon; k++) { const v = q[f * nlon + k]; if (v === null) continue; const x = v / ESC - 1; if (x > 0) { s += x * (lon0 + k * dlon); p += x; } } }
  return p > 2 ? { lon: s / p, peso: p } : null;
}
const tDeMes = (m) => +m.slice(0, 4) + (+m.slice(5, 7) - 1) / 12;
function eventoEn(t) { // episodio del catálogo (Niño 3.4) que contiene el año decimal t
  return obs.eventos34.find((e) => t >= e.inicio - 1 / 24 && t < e.fin + 1 / 24);
}

// ---------- dibujo del mapa ----------
function pintar() {
  if (!est.cargado || !W) return;
  const { nlon, nlat } = rej, q = cuadroEn(est.modo, est.t), pal = est.modo === "anom" ? PAL_ANOM : PAL_ABS;
  const img = hctx.createImageData(nlon, nlat);
  for (let f = 0; f < nlat; f++) for (let k = 0; k < nlon; k++) {
    const v = q[f * nlon + k], p = ((nlat - 1 - f) * nlon + k) * 4;
    if (v === null) { img.data[p + 3] = 0; continue; }
    const [r, g, b] = colorDe(v / ESC, pal); img.data[p] = r; img.data[p + 1] = g; img.data[p + 2] = b; img.data[p + 3] = 255;
  }
  hctx.putImageData(img, 0, 0);
  const P = proyeccion(), cw = W / nlon, ch = H / nlat, s = W < 600 ? 0.85 : 1;
  ctx.clearRect(0, 0, W, H);
  ctx.fillStyle = "#0c1e2e"; ctx.fillRect(0, 0, W, H);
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

  ctx.fillStyle = "#24384a"; ctx.strokeStyle = "#5b7690"; ctx.lineWidth = 0.8;
  for (const p of mundo.paises) for (const a of p.poligonos) {
    let dentro = false;
    for (const [lo, la] of a) { const l = lon360(lo); if (l >= P.L0 - 5 && l <= P.L1 + 5 && la >= P.B0 - 5 && la <= P.B1 + 5) { dentro = true; break; } }
    if (!dentro) continue;
    ctx.beginPath();
    a.forEach(([lo, la], i) => { const x = P.X(lon360(lo)), y = P.Y(la); i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); });
    ctx.closePath(); ctx.fill(); ctx.stroke();
  }

  ctx.setLineDash([3, 5]); ctx.strokeStyle = "#ffffff66"; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(0, P.Y(0)); ctx.lineTo(W, P.Y(0)); ctx.stroke(); ctx.setLineDash([]);
  const cajaIdx = (l0, l1, b0, b1, txt) => {
    ctx.strokeStyle = "#ffffffcc"; ctx.lineWidth = 1.2; ctx.strokeRect(P.X(l0), P.Y(b1), P.X(l1) - P.X(l0), P.Y(b0) - P.Y(b1));
    rot(txt, P.X(l0) + 3, P.Y(b1) - 4, { tam: 10, color: "#ffffffcc" });
  };
  cajaIdx(190, 240, -5, 5, "Niño 3.4"); cajaIdx(270, 280, -10, 0, "1+2");

  // rastro del centro de la masa caliente: todo el evento, o los últimos 12 meses en la serie larga
  const desde = est.pest === "serie" ? Math.max(0, Math.floor(est.t) - 12) : 0, rastro = [];
  for (let i = desde; i <= Math.floor(est.t); i++) { const cc = centroCalor(cuadro("anom", i)); rastro.push(cc); }
  const ahora = centroCalor(cuadroEn("anom", est.t));
  rastro.push(ahora);
  const yR = P.Y(0) + 16 * s;
  ctx.lineWidth = 2.5; ctx.lineCap = "round"; ctx.strokeStyle = "#fde68a";
  for (let i = 1; i < rastro.length; i++) {
    if (!rastro[i - 1] || !rastro[i]) continue;
    ctx.globalAlpha = 0.15 + 0.75 * (i / rastro.length);
    ctx.beginPath(); ctx.moveTo(P.X(rastro[i - 1].lon), yR); ctx.lineTo(P.X(rastro[i].lon), yR); ctx.stroke();
  }
  ctx.globalAlpha = 1;
  if (ahora) {
    const x = P.X(ahora.lon), y = P.Y(0), r = 5 + Math.min(10, ahora.peso / 25);
    const g = ctx.createRadialGradient(x, y, 0, x, y, r * 3); g.addColorStop(0, "#fde68acc"); g.addColorStop(1, "#fde68a00");
    ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, r * 3, 0, 7); ctx.fill();
    ctx.beginPath(); ctx.arc(x, y, 4.5, 0, 7); ctx.fillStyle = "#fff"; ctx.fill();
    rot("centro del calor", x, yR + 14 * s, { tam: 10.5 * s, alin: "center", color: "#fde68a", peso: 600 });
  }

  rot("ecuador", 6, P.Y(0) - 4, { tam: 10 * s, color: "#ffffffaa" });
  rot("Indonesia", P.X(122), P.Y(-6), { tam: 11 * s, peso: 600 });
  rot("Australia", P.X(135), P.Y(-21), { tam: 11 * s, peso: 600 });
  rot("Perú", P.X(286), P.Y(-11), { tam: 11 * s, peso: 600, alin: "right" });
  rot("Piura ●", P.X(279.3), P.Y(-5.2) + 4, { tam: 10 * s, alin: "right" });

  // fecha, lectura del mes y episodio en curso
  const im = Math.min(Math.round(est.t), nMeses() - 1), mm = meses()[im], [a, m] = mm.split("-").map(Number), qa = cuadroEn("anom", est.t);
  const v34 = promedioCaja(qa, 190, 240, -5, 5), v12 = promedioCaja(qa, 270, 280, -10, 0);
  const sg = (v) => `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(1)} °C`;
  rot(`${MESL[m - 1]} ${a}`, W - 10, 28 * s, { tam: 24 * s, peso: 700, alin: "right", sombra: true });
  if (v34 !== null) rot(`Pacífico central ${sg(v34)} · costa ${sg(v12)}`, W - 10, 46 * s, { tam: 12 * s, alin: "right", sombra: true });
  const e = eventoEn(tDeMes(mm));
  if (e) rot(`Niño ${NOM_CAT[e.cat]}${e.en_curso ? " · en curso" : ""}`, W - 10, 63 * s, { tam: 12 * s, alin: "right", color: COL_CAT[e.cat], peso: 700, sombra: true });
  if (mm === anom.meta.ultimo_mes) rot("datos preliminares", W - 10, 79 * s, { tam: 11 * s, alin: "right", color: "#fbbf24", sombra: true });
  const sl = $("#calor-mes"); sl.max = nMeses() - 1; sl.value = est.t;
  $("#calor-fecha").textContent = `${MESL[m - 1]} ${a}`;
  pintarSerie();
}
function rot(txt, x, y, o = {}) {
  ctx.font = `${o.peso || 500} ${o.tam || 11}px ${FUENTE}`; ctx.textAlign = o.alin || "left";
  ctx.strokeStyle = "#06121dcc"; ctx.lineWidth = o.sombra ? 4 : 3; ctx.lineJoin = "round"; ctx.strokeText(txt, x, y);
  ctx.fillStyle = o.color || "#f1f5f9"; ctx.fillText(txt, x, y);
}

// ---------- serie bajo el mapa ----------
const SM = { ml: 30, mr: 10, mt: 14, mb: 18 };
function seriesDe(n, get) { const out = []; for (let i = 0; i < n; i++) { const q = get(i); out.push([promedioCaja(q, 190, 240, -5, 5), promedioCaja(q, 270, 280, -10, 0)]); } return out; }
function pintarSerie() {
  if (!SW) return;
  const todo = est.pest === "serie", d = todo ? seriesTodo : seriesEv[est.ev], n = d.length, { ml, mr, mt, mb } = SM, maxV = 7, minV = -3;
  const X = (i) => ml + (i / Math.max(1, n - 1)) * (SW - ml - mr), Y = (v) => mt + ((maxV - v) / (maxV - minV)) * (SH - mt - mb);
  sctx.clearRect(0, 0, SW, SH);
  // franjas de los episodios del catálogo, con el color de su categoría (violeta = muy fuerte)
  if (todo) {
    const t0 = tDeMes(mesesSerie()[0]);
    for (const e of obs.eventos34) {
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
    if (todo ? m === 1 && a % (SW > 700 ? 5 : 10) === 0 : m === 1 || m === 7) sctx.fillText(todo ? String(a) : `${MESL[m - 1]} ${String(a).slice(2)}`, X(i), SH - 4);
  });
  [[0, "#fb923c", "Pacífico central (Niño 3.4)"], [1, "#f472b6", "Costa del Perú (Niño 1+2)"]].forEach(([j, col, txt], idx) => {
    sctx.beginPath(); d.forEach((p, i) => (i ? sctx.lineTo(X(i), Y(p[j])) : sctx.moveTo(X(i), Y(p[j])))); sctx.strokeStyle = col; sctx.lineWidth = todo ? 1.3 : 2; sctx.stroke();
    sctx.fillStyle = col; sctx.textAlign = "left"; sctx.font = `600 10px ${FUENTE}`; sctx.fillText(txt, ml + 6 + idx * (SW < 520 ? 140 : 180), mt - 3);
  });
  const x = X(est.t); sctx.strokeStyle = "#fff"; sctx.lineWidth = 1.5; sctx.beginPath(); sctx.moveTo(x, mt); sctx.lineTo(x, SH - mb); sctx.stroke();
}

// ---------- textos y leyenda ----------
const TEXTOS = {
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
    <p>${est.modo === "anom" ? "Anomalía de temperatura del mar (°C) respecto del promedio 1991-2020. Violeta: +4 °C o más" : "Temperatura del mar (°C). Línea blanca: 28 °C, cerca del umbral a partir del cual el mar alimenta lluvias intensas. Violeta: 31 °C o más"}. Punto amarillo: centro de la masa caliente y su recorrido.</p>`;
  $("#calor-texto").innerHTML = est.pest === "serie"
    ? "<b>Todo desde 1970.</b> 682 meses seguidos. Mira cómo el calor aparece y desaparece cada pocos años, y cómo los grandes Niños (1972, 1982, 1997, 2015 y 2026, en violeta abajo) llevan el calor hasta la costa del Perú. Usa ◀ ▶ para saltar de un Niño fuerte al siguiente."
    : TEXTOS[anom.eventos[est.ev].id] || "";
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

// ---------- carga ----------
async function cargarSerie() {
  if (serie) return;
  $("#calor-estado").textContent = "Cargando 682 meses de NOAA…";
  const [meta, buf] = await Promise.all([fetch("data/sst_serie.json").then((r) => r.json()), fetch("data/sst_serie.bin").then((r) => r.arrayBuffer())]);
  const [a0, m0] = meta.meses[0].split("-").map(Number), lista = [];
  for (let i = 0; i < meta.n_meses; i++) { const k = (m0 - 1) + i; lista.push(`${a0 + Math.floor(k / 12)}-${String((k % 12) + 1).padStart(2, "0")}`); }
  serie = { meta, datos: new Int8Array(buf), lista };
  seriesTodo = seriesDe(lista.length, (i) => cuadroSerie(i));
  $("#calor-estado").textContent = "";
}
async function cargar() {
  if (est.cargado) return;
  $("#calor-estado").textContent = "Cargando datos de NOAA…";
  [anom, abso, mundo, obs] = await Promise.all(["sst_eventos", "sst_absoluta", "mundo", "observado"].map((n) => fetch(`data/${n}.json`).then((r) => r.json())));
  rej = anom.rejilla; hoja.width = rej.nlon; hoja.height = rej.nlat;
  seriesEv = anom.eventos.map((e) => seriesDe(e.cuadros.length, (i) => e.cuadros[i]));
  $("#calor-ev").innerHTML = anom.eventos.map((e, i) => `<button data-i="${i}">${e.id === "2026" ? "2026 (en curso)" : e.id}</button>`).join("");
  const qs = new URLSearchParams(location.search), q = qs.get("calor"), iq = anom.eventos.findIndex((e) => e.id === q);
  est.ev = iq >= 0 ? iq : 1; est.cargado = true; $("#calor-estado").textContent = "";
  if (iq >= 0) {
    let mx = -1e9;
    anom.eventos[iq].cuadros.forEach((qq, i) => { const m = Math.max(...qq.filter((v) => v !== null)); if (m > mx) { mx = m; est.t = i; } });
  }
  if (q === "todo") { await cambiarPestana("serie", false); }
  marcar(); leyenda(); medir(); pintar();
  if (!quieto && iq < 0 && q !== "todo") reproducir();
}
async function cambiarPestana(p, auto = true) {
  pausar();
  if (p === "serie") { await cargarSerie(); est.t = 0; } else est.t = 0;
  est.pest = p; marcar(); leyenda(); pintar();
  if (auto && !quieto) reproducir();
}
function marcar() {
  document.querySelectorAll("#calor-pest button").forEach((b) => b.classList.toggle("on", b.dataset.p === est.pest));
  $("#calor-ev").hidden = est.pest === "serie";
  $("#calor-saltos").hidden = est.pest !== "serie";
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
  if (!serie) return;
  const t0 = tDeMes(mesesSerie()[0]), ahora = t0 + est.t / 12;
  const fuertes = obs.eventos34.filter((e) => e.pico >= 1.5 && e.pico_t >= t0).map((e) => e.pico_t).sort((a, b) => a - b);
  const dest = dir > 0 ? fuertes.find((t) => t > ahora + 0.05) : [...fuertes].reverse().find((t) => t < ahora - 0.05);
  if (dest === undefined) return;
  pausar(); est.t = Math.min(nMeses() - 1, Math.max(0, Math.round((dest - t0) * 12))); pintar();
}

// ---------- controles ----------
$("#calor-pest").onclick = (e) => { const p = e.target.dataset?.p; if (p && p !== est.pest) cambiarPestana(p); };
$("#calor-ev").onclick = (e) => { const i = e.target.dataset?.i; if (i === undefined) return; pausar(); est.ev = +i; est.t = 0; marcar(); leyenda(); reproducir(); };
$("#calor-modo").onclick = (e) => { const m = e.target.dataset?.modo; if (!m) return; est.modo = m; marcar(); leyenda(); pintar(); };
$("#calor-vel").onclick = (e) => { const v = e.target.dataset?.v; if (!v) return; est.vel = +v; marcar(); };
$("#calor-saltos").onclick = (e) => { const d = e.target.dataset?.d; if (d) saltar(+d); };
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
    a.download = `el-nino-${est.pest === "serie" ? "1970-2026" : anom.eventos[est.ev].id}-pacifico.` + (tipo.includes("mp4") ? "mp4" : "webm"); a.click();
    b.textContent = "● Grabar video"; b.classList.remove("grabando");
  };
  b.textContent = "Grabando…"; b.classList.add("grabando"); pausar(); est.t = 0;
  rec.start(); reproducir(() => setTimeout(() => rec.stop(), 1200));
};

new ResizeObserver(() => { if (est.cargado) { medir(); pintar(); } }).observe(caja);
new IntersectionObserver((e, io) => { if (e[0].isIntersecting) { cargar(); io.disconnect(); } }, { rootMargin: "400px" }).observe(caja);
