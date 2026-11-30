// Mapa animado del Pacífico tropical: la masa de agua caliente moviéndose mes a mes.
// Datos reales: NOAA ERSST v5 (rejilla de 2°), anomalía contra 1991-2020. Ver docs/sst_mapa.md.
const $ = (s) => document.querySelector(s);
const FUENTE = "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif";
const quieto = matchMedia("(prefers-reduced-motion: reduce)").matches;
const MESL = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "set", "oct", "nov", "dic"];
const MS_MES = 900; // duración de cada mes en la animación

let anom = null, abso = null, mundo = null;
const caja = $("#calor-caja"), c = $("#c-calor"), ctx = c.getContext("2d");
const cs = $("#c-calor-serie"), sctx = cs.getContext("2d");
const est = { ev: 0, t: 0, modo: "anom", corriendo: false, cargado: false };
let W = 0, H = 0, SW = 0, SH = 0, rej = null, series = null;
const hoja = document.createElement("canvas"), hctx = hoja.getContext("2d");

// Sobre fondo oscuro: el centro es oscuro y el brillo crece con la magnitud, para que resalte lo que importa.
const PAL_ANOM = [[-3, [150, 205, 255]], [-1.5, [60, 125, 190]], [-0.5, [26, 58, 88]], [0, [16, 30, 44]], [0.5, [70, 48, 30]], [1, [150, 80, 28]], [2, [235, 125, 35]], [3, [245, 60, 45]], [4.5, [225, 30, 120]], [6.5, [255, 205, 255]]];
const PAL_ABS = [[18, [37, 52, 148]], [22, [44, 127, 184]], [25, [65, 182, 196]], [27, [161, 218, 180]], [28, [255, 255, 178]], [29, [254, 178, 76]], [30, [240, 59, 32]], [31.5, [128, 0, 38]]];
function colorDe(v, pal) {
  if (v <= pal[0][0]) return pal[0][1];
  for (let i = 1; i < pal.length; i++) if (v <= pal[i][0]) {
    const k = (v - pal[i - 1][0]) / (pal[i][0] - pal[i - 1][0]), a = pal[i - 1][1], b = pal[i][1];
    return a.map((x, j) => Math.round(x + (b[j] - x) * k));
  }
  return pal[pal.length - 1][1];
}

function proyeccion() {
  const { lon0, lat0, dlon, dlat, nlon, nlat } = rej;
  const L0 = lon0 - dlon / 2, L1 = lon0 + (nlon - 0.5) * dlon, B0 = lat0 - dlat / 2, B1 = lat0 + (nlat - 0.5) * dlat;
  return { L0, L1, B0, B1, X: (lon) => ((lon - L0) / (L1 - L0)) * W, Y: (lat) => ((B1 - lat) / (B1 - B0)) * H };
}
const lon360 = (lon) => (lon < 0 ? lon + 360 : lon);
const evento = () => anom.eventos[est.ev];
const nMeses = () => evento().meses.length;

// valor interpolado entre dos meses: el calor se desliza en lugar de saltar
function cuadroEn(datos, t) {
  const cu = datos.eventos[est.ev].cuadros, i = Math.min(Math.floor(t), cu.length - 1), j = Math.min(i + 1, cu.length - 1), f = t - i;
  if (f < 1e-3 || i === j) return cu[i];
  const a = cu[i], b = cu[j], out = new Array(a.length);
  for (let k = 0; k < a.length; k++) out[k] = a[k] === null || b[k] === null ? a[k] : a[k] + (b[k] - a[k]) * f;
  return out;
}
function promedioCaja(q, l0, l1, b0, b1) {
  const { lon0, lat0, dlon, dlat, nlon, nlat } = rej; let s = 0, n = 0;
  for (let f = 0; f < nlat; f++) { const lat = lat0 + f * dlat; if (lat < b0 || lat > b1) continue;
    for (let k = 0; k < nlon; k++) { const lon = lon0 + k * dlon, v = q[f * nlon + k]; if (lon >= l0 && lon <= l1 && v !== null) { s += v; n++; } } }
  return n ? s / n / anom.escala : null;
}
// centro de la masa caliente: promedio de longitudes ponderado por el exceso sobre +1 °C, entre 6S y 6N
function centroCalor(q) {
  const { lon0, lat0, dlon, dlat, nlon, nlat } = rej; let s = 0, p = 0;
  for (let f = 0; f < nlat; f++) { const lat = lat0 + f * dlat; if (lat < -6 || lat > 6) continue;
    for (let k = 0; k < nlon; k++) { const v = q[f * nlon + k]; if (v === null) continue; const x = v / anom.escala - 1; if (x > 0) { s += x * (lon0 + k * dlon); p += x; } } }
  return p > 2 ? { lon: s / p, peso: p } : null;
}

function pintar() {
  if (!est.cargado || !W) return;
  const { nlon, nlat } = rej, datos = est.modo === "anom" ? anom : abso, q = cuadroEn(datos, est.t), esc = datos.escala, pal = est.modo === "anom" ? PAL_ANOM : PAL_ABS;
  const img = hctx.createImageData(nlon, nlat);
  for (let f = 0; f < nlat; f++) for (let k = 0; k < nlon; k++) {
    const v = q[f * nlon + k], p = ((nlat - 1 - f) * nlon + k) * 4;
    if (v === null) { img.data[p + 3] = 0; continue; }
    const [r, g, b] = colorDe(v / esc, pal); img.data[p] = r; img.data[p + 1] = g; img.data[p + 2] = b; img.data[p + 3] = 255;
  }
  hctx.putImageData(img, 0, 0);
  const P = proyeccion(), cw = W / nlon, ch = H / nlat, s = W < 600 ? 0.85 : 1;
  ctx.clearRect(0, 0, W, H);
  ctx.fillStyle = "#0c1e2e"; ctx.fillRect(0, 0, W, H);
  ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = "high";
  ctx.drawImage(hoja, 0, 0, W, H);

  if (est.modo === "abs") { // isoterma de 28 °C
    ctx.strokeStyle = "#ffffff"; ctx.lineWidth = 1.6; ctx.beginPath();
    const sobre = (f, k) => { const v = q[f * nlon + k]; return v !== null && v / esc >= 28; };
    const hay = (f, k) => q[f * nlon + k] !== null;
    for (let f = 0; f < nlat; f++) for (let k = 0; k < nlon; k++) {
      if (!hay(f, k)) continue; const x = k * cw, y = (nlat - 1 - f) * ch;
      if (k + 1 < nlon && hay(f, k + 1) && sobre(f, k) !== sobre(f, k + 1)) { ctx.moveTo(x + cw, y); ctx.lineTo(x + cw, y + ch); }
      if (f + 1 < nlat && hay(f + 1, k) && sobre(f, k) !== sobre(f + 1, k)) { ctx.moveTo(x, y); ctx.lineTo(x + cw, y); }
    }
    ctx.stroke();
  }

  // continentes encima (tapan el escalonado de la rejilla)
  ctx.fillStyle = "#24384a"; ctx.strokeStyle = "#5b7690"; ctx.lineWidth = 0.8;
  for (const p of mundo.paises) for (const a of p.poligonos) {
    let dentro = false;
    for (const [lo, la] of a) { const l = lon360(lo); if (l >= P.L0 - 5 && l <= P.L1 + 5 && la >= P.B0 - 5 && la <= P.B1 + 5) { dentro = true; break; } }
    if (!dentro) continue;
    ctx.beginPath();
    a.forEach(([lo, la], i) => { const x = P.X(lon360(lo)), y = P.Y(la); i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); });
    ctx.closePath(); ctx.fill(); ctx.stroke();
  }

  // ecuador y cajas de índices
  ctx.setLineDash([3, 5]); ctx.strokeStyle = "#ffffff66"; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(0, P.Y(0)); ctx.lineTo(W, P.Y(0)); ctx.stroke(); ctx.setLineDash([]);
  const cajaIdx = (l0, l1, b0, b1, txt) => {
    ctx.strokeStyle = "#ffffffcc"; ctx.lineWidth = 1.2; ctx.strokeRect(P.X(l0), P.Y(b1), P.X(l1) - P.X(l0), P.Y(b0) - P.Y(b1));
    rot(txt, P.X(l0) + 3, P.Y(b1) - 4, { tam: 10, color: "#ffffffcc" });
  };
  cajaIdx(190, 240, -5, 5, "Niño 3.4"); cajaIdx(270, 280, -10, 0, "1+2");

  // rastro del centro de la masa caliente (siempre con la anomalía, aunque se vea la temperatura)
  const rastro = [];
  for (let i = 0; i <= Math.floor(est.t); i++) { const cc = centroCalor(evento().cuadros[i]); if (cc) rastro.push(cc); }
  const ahora = centroCalor(cuadroEn(anom, est.t));
  if (ahora) rastro.push(ahora);
  const yR = P.Y(0) + 16 * s;
  if (rastro.length > 1) {
    ctx.lineWidth = 2.5; ctx.lineCap = "round"; ctx.strokeStyle = "#fde68a";
    for (let i = 1; i < rastro.length; i++) {
      ctx.globalAlpha = 0.15 + 0.75 * (i / rastro.length);
      ctx.beginPath(); ctx.moveTo(P.X(rastro[i - 1].lon), yR); ctx.lineTo(P.X(rastro[i].lon), yR); ctx.stroke();
    }
    ctx.globalAlpha = 1;
  }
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

  // fecha y lectura del mes
  const e = evento(), im = Math.min(Math.round(est.t), nMeses() - 1), [a, m] = e.meses[im].split("-").map(Number), qa = cuadroEn(anom, est.t);
  const v34 = promedioCaja(qa, 190, 240, -5, 5), v12 = promedioCaja(qa, 270, 280, -10, 0);
  const sg = (v) => `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(1)} °C`;
  rot(`${MESL[m - 1]} ${a}`, W - 10, 28 * s, { tam: 24 * s, peso: 700, alin: "right", sombra: true });
  if (v34 !== null) rot(`Pacífico central ${sg(v34)} · costa ${sg(v12)}`, W - 10, 46 * s, { tam: 12 * s, alin: "right", sombra: true });
  if (e.id === "2026" && im === nMeses() - 1) rot("en curso · preliminar", W - 10, 62 * s, { tam: 11 * s, alin: "right", color: "#fbbf24", sombra: true });
  $("#calor-mes").max = nMeses() - 1; $("#calor-mes").value = est.t;
  $("#calor-fecha").textContent = `${MESL[m - 1]} ${a}`;
  pintarSerie();
}
function rot(txt, x, y, o = {}) {
  ctx.font = `${o.peso || 500} ${o.tam || 11}px ${FUENTE}`; ctx.textAlign = o.alin || "left";
  ctx.strokeStyle = "#06121dcc"; ctx.lineWidth = o.sombra ? 4 : 3; ctx.lineJoin = "round"; ctx.strokeText(txt, x, y);
  ctx.fillStyle = o.color || "#f1f5f9"; ctx.fillText(txt, x, y);
}

// mini serie: Pacífico central y costa del Perú a lo largo del evento, con el mes actual marcado
const SM = { ml: 30, mr: 10, mt: 12, mb: 18 };
function calcularSeries() {
  series = anom.eventos.map((e) => e.cuadros.map((q) => [promedioCaja(q, 190, 240, -5, 5), promedioCaja(q, 270, 280, -10, 0)]));
}
function pintarSerie() {
  if (!SW) return;
  const d = series[est.ev], n = d.length, { ml, mr, mt, mb } = SM, maxV = 7, minV = -2;
  const X = (i) => ml + (i / Math.max(1, n - 1)) * (SW - ml - mr), Y = (v) => mt + ((maxV - v) / (maxV - minV)) * (SH - mt - mb);
  sctx.clearRect(0, 0, SW, SH);
  sctx.font = `10px ${FUENTE}`; sctx.fillStyle = "#93a7b8"; sctx.textAlign = "right"; sctx.lineWidth = 1;
  for (const v of [0, 2, 4, 6]) { sctx.strokeStyle = v === 0 ? "#ffffff44" : "#1c3549"; sctx.beginPath(); sctx.moveTo(ml, Y(v)); sctx.lineTo(SW - mr, Y(v)); sctx.stroke(); sctx.fillText(`${v > 0 ? "+" : ""}${v}`, ml - 5, Y(v) + 3); }
  sctx.textAlign = "center";
  evento().meses.forEach((mm, i) => { const [a, m] = mm.split("-").map(Number); if (m === 1 || m === 7) sctx.fillText(`${MESL[m - 1]} ${String(a).slice(2)}`, X(i), SH - 4); });
  [[0, "#fb923c", "Pacífico central (Niño 3.4)"], [1, "#f472b6", "Costa del Perú (Niño 1+2)"]].forEach(([j, col, txt], idx) => {
    sctx.beginPath(); d.forEach((p, i) => (i ? sctx.lineTo(X(i), Y(p[j])) : sctx.moveTo(X(i), Y(p[j])))); sctx.strokeStyle = col; sctx.lineWidth = 2; sctx.stroke();
    sctx.fillStyle = col; sctx.textAlign = "left"; sctx.font = `600 10px ${FUENTE}`; sctx.fillText(txt, ml + 6 + idx * (SW < 520 ? 140 : 180), mt);
  });
  const x = X(est.t); sctx.strokeStyle = "#fff"; sctx.lineWidth = 1.5; sctx.beginPath(); sctx.moveTo(x, mt + 4); sctx.lineTo(x, SH - mb); sctx.stroke();
}

function leyenda() {
  const pal = est.modo === "anom" ? PAL_ANOM : PAL_ABS, a = pal[0][0], b = pal[pal.length - 1][0];
  const paradas = Array.from({ length: 11 }, (_, i) => { const v = a + ((b - a) * i) / 10, [r, g, bl] = colorDe(v, pal); return `rgb(${r},${g},${bl}) ${i * 10}%`; });
  const marcas = est.modo === "anom" ? [-3, 0, 2, 4, 6] : [18, 22, 26, 28, 31];
  $("#calor-ley").innerHTML = `<div class="barra" style="background:linear-gradient(90deg,${paradas.join(",")})"></div>
    <div class="marcas">${marcas.map((v) => `<span style="left:${((v - a) / (b - a)) * 100}%">${v > 0 && est.modo === "anom" ? "+" : ""}${v}</span>`).join("")}</div>
    <p>${est.modo === "anom" ? "Anomalía de temperatura del mar (°C) respecto del promedio 1991-2020" : "Temperatura del mar (°C). Línea blanca: 28 °C, cerca del umbral a partir del cual el mar alimenta lluvias intensas"}. Punto amarillo: centro de la masa caliente y su recorrido.</p>`;
  $("#calor-texto").innerHTML = TEXTOS[evento().id] || "";
}
const TEXTOS = {
  "1982-83": "<b>1982-83.</b> Llegó sin aviso. El agua caliente se extiende desde el centro del Pacífico hasta la costa y frente al Perú supera los +6 °C en el otoño de 1983: lluvias en el norte y sequía en el sur.",
  "1997-98": "<b>1997-98.</b> El calor cruza el océano entre abril y noviembre de 1997 y se acumula frente a Ecuador y el Perú, con más de +5 °C. Fue el primer Niño pronosticado con meses de anticipación.",
  "2015-16": "<b>2015-16.</b> Tan intenso como 1997 en el Pacífico central, pero el calor se quedó más lejos de la costa: el norte del Perú tuvo lluvias moderadas. Por eso intensidad en el índice no es lo mismo que daño.",
  "2023-24": "<b>2023-24.</b> Empezó por la costa: en marzo y abril de 2023 el mar frente a Piura se calentó primero (Niño costero, ciclón Yaku) y después el calor se extendió hacia el oeste.",
  "2026": "<b>2026, en curso.</b> El calor frente al Perú ya supera lo visto en 1983 y 1998 en esta rejilla, y el Pacífico central está en +3 °C. Los últimos meses son preliminares.",
};

let raf = 0, reloj = 0, tPrev = 0, alFin = null;
function terminar() { pausar(); const f = alFin; alFin = null; f?.(); }
function cuadroAnim(ts) {
  if (!est.corriendo) return;
  const dt = tPrev ? Math.min(ts - tPrev, 100) : 16; tPrev = ts;
  est.t = Math.min(nMeses() - 1, est.t + dt / MS_MES);
  pintar();
  if (est.t >= nMeses() - 1) return terminar();
  raf = requestAnimationFrame(cuadroAnim);
}
function reproducir(alTerminar) {
  pausar(); alFin = alTerminar || null;
  if (est.t >= nMeses() - 1) est.t = 0;
  est.corriendo = true; $("#calor-play").textContent = "❚❚ Pausar";
  if (quieto) { // sin animación continua: avanzar mes a mes
    est.t = Math.floor(est.t); pintar();
    reloj = setInterval(() => { if (est.t >= nMeses() - 1) return terminar(); est.t += 1; pintar(); }, 1400);
    return;
  }
  tPrev = 0; raf = requestAnimationFrame(cuadroAnim);
}
function pausar() { cancelAnimationFrame(raf); clearInterval(reloj); est.corriendo = false; $("#calor-play").textContent = "▶ Reproducir"; }

async function cargar() {
  if (est.cargado) return;
  $("#calor-estado").textContent = "Cargando datos de NOAA…";
  [anom, abso, mundo] = await Promise.all(["sst_eventos", "sst_absoluta", "mundo"].map((n) => fetch(`data/${n}.json`).then((r) => r.json())));
  rej = anom.rejilla; hoja.width = rej.nlon; hoja.height = rej.nlat; calcularSeries();
  $("#calor-ev").innerHTML = anom.eventos.map((e, i) => `<button data-i="${i}">${e.id === "2026" ? "2026 (en curso)" : e.id}</button>`).join("");
  const q = new URLSearchParams(location.search).get("calor"), iq = anom.eventos.findIndex((e) => e.id === q);
  est.ev = iq >= 0 ? iq : 1; est.cargado = true; $("#calor-estado").textContent = "";
  if (iq >= 0) { // enlace directo: abrir en el mes de mayor calor del evento
    let mx = -1e9;
    anom.eventos[iq].cuadros.forEach((qq, i) => { const m = Math.max(...qq.filter((v) => v !== null)); if (m > mx) { mx = m; est.t = i; } });
  }
  marcar(); leyenda(); medir(); pintar();
  if (!quieto && iq < 0) reproducir();
}
function marcar() {
  document.querySelectorAll("#calor-ev button").forEach((b) => b.classList.toggle("on", +b.dataset.i === est.ev));
  document.querySelectorAll("#calor-modo button").forEach((b) => b.classList.toggle("on", b.dataset.modo === est.modo));
}
function medir() {
  const dpr = Math.min(devicePixelRatio || 1, 2.5);
  const r = caja.getBoundingClientRect(); W = r.width; H = r.height; c.width = Math.round(W * dpr); c.height = Math.round(H * dpr); ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  const r2 = cs.parentElement.getBoundingClientRect(); SW = r2.width; SH = r2.height; cs.width = Math.round(SW * dpr); cs.height = Math.round(SH * dpr); sctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}

$("#calor-ev").onclick = (e) => { const i = e.target.dataset?.i; if (i === undefined) return; pausar(); est.ev = +i; est.t = 0; marcar(); leyenda(); reproducir(); };
$("#calor-modo").onclick = (e) => { const m = e.target.dataset?.modo; if (!m) return; est.modo = m; marcar(); leyenda(); pintar(); };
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
    a.download = `el-nino-${evento().id}-pacifico.` + (tipo.includes("mp4") ? "mp4" : "webm"); a.click();
    b.textContent = "● Grabar video"; b.classList.remove("grabando");
  };
  b.textContent = "Grabando…"; b.classList.add("grabando"); pausar(); est.t = 0;
  rec.start(); reproducir(() => setTimeout(() => rec.stop(), 1200));
};

new ResizeObserver(() => { if (est.cargado) { medir(); pintar(); } }).observe(caja);
new IntersectionObserver((e, io) => { if (e[0].isIntersecting) { cargar(); io.disconnect(); } }, { rootMargin: "400px" }).observe(caja);
