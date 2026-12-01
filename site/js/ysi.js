// "¿Y si…?": qué temperatura real implicaría una anomalía dada, en qué mes, y si alguna vez se midió algo así.
import { crearRng, simular, media3, eventos } from "./modelo.js";
const $ = (s) => document.querySelector(s);
const FUENTE = "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif";
const MESL = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "setiembre", "octubre", "noviembre", "diciembre"];
const MESC = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "set", "oct", "nov", "dic"];

const [obs, mod] = await Promise.all(["data/observado.json", "data/modelo.json"].map((u) => fetch(u).then((r) => r.json())));
const CL = obs.clima;
const est = { reg: "n12", mes: 9, anom: 5.3 };
const REG = {
  n12: { nombre: "la costa norte del Perú (Niño 1+2)", umbral: [27, "umbral aproximado de lluvias intensas en la costa norte"], cerca: "frente a Piura y Tumbes" },
  n34: { nombre: "el Pacífico central (Niño 3.4)", umbral: [28, "umbral aproximado de convección profunda"], cerca: "en el Pacífico central" },
};
const sg = (v) => `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(1)}`;
const fecha = (k) => { const [a, m] = k.split("-").map(Number); return `${MESC[m - 1]} ${a}`; };

// frecuencia con que el modelo produce un pico ≥ X en el Pacífico central (60 000 años por nivel de energía)
const cache = new Map();
function picosLargos(k) {
  if (!cache.has(k)) { const A = 60000, x = media3(simular(mod.parametros, k, A * 12, 0, 0, 0, crearRng(31))); cache.set(k, { A, picos: eventos(x, 0).map((e) => e.pico) }); }
  return cache.get(k);
}
function frecuencia(X) {
  const filas = [["Promedio 1950-2025", 1], ["Como las últimas décadas", mod.escala_ruido["1.5"]], ["Si sigue subiendo", mod.escala_ruido["2.0"]], ["Energía triplicada (irreal)", 3]];
  return filas.map(([n, k]) => { const { A, picos } = picosLargos(k), c = picos.filter((p) => p >= X).length; return [n, c ? A / c : null, A]; });
}

const c = $("#c-ysi"), ctx = c.getContext("2d");
let W = 0, H = 0;
function pintar() {
  if (!W) return;
  const R = CL[est.reg], M = REG[est.reg], clim = R.clim[est.mes], abs = clim + est.anom, rec = R.record_abs[0];
  const ml = 14, mr = 14, T0 = 18, T1 = 38, X = (t) => ml + ((Math.min(T1, Math.max(T0, t)) - T0) / (T1 - T0)) * (W - ml - mr), yb = H * 0.52, hb = 18;
  ctx.clearRect(0, 0, W, H);
  // barra de temperatura
  const g = ctx.createLinearGradient(X(T0), 0, X(T1), 0);
  g.addColorStop(0, "#1e4a7a"); g.addColorStop(0.3, "#3a8fb7"); g.addColorStop(0.45, "#e9c46a"); g.addColorStop(0.55, "#f4a261"); g.addColorStop(0.7, "#e63946"); g.addColorStop(1, "#7b2cbf");
  ctx.fillStyle = g; ctx.beginPath(); ctx.roundRect(X(T0), yb - hb / 2, X(T1) - X(T0), hb, 9); ctx.fill();
  // zona nunca medida
  ctx.fillStyle = "#06121daa"; ctx.fillRect(X(rec), yb - hb / 2, X(T1) - X(rec), hb);
  ctx.setLineDash([3, 3]); ctx.strokeStyle = "#fff"; ctx.lineWidth = 1.2; ctx.beginPath(); ctx.moveTo(X(rec), yb - 26); ctx.lineTo(X(rec), yb + 26); ctx.stroke(); ctx.setLineDash([]);
  txt(`récord medido: ${rec.toFixed(1)} °C (${fecha(R.record_abs[1])})`, X(rec) + 5, yb - 18, { tam: 11, color: "#fff" });
  txt("nunca medido →", X(rec) + 5, yb + 30, { tam: 10.5, color: "#cbd5e1" });
  // umbral de lluvias / convección
  ctx.strokeStyle = "#7dd3fc"; ctx.beginPath(); ctx.moveTo(X(M.umbral[0]), yb - 14); ctx.lineTo(X(M.umbral[0]), yb + 14); ctx.stroke();
  txt(`~${M.umbral[0]} °C`, X(M.umbral[0]), yb + 30, { tam: 10.5, color: "#7dd3fc", alin: "center" });
  // hitos históricos
  const hitos = Object.entries(R.hitos).sort((a, b) => a[1][0] - b[1][0]);
  hitos.forEach(([k, [t]], i) => {
    const x = X(t), y = yb - hb / 2 - 4 - (i % 2) * 0; ctx.fillStyle = "#e2e8f0"; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x - 4, y - 7); ctx.lineTo(x + 4, y - 7); ctx.closePath(); ctx.fill();
  });
  txt("▼ meses históricos (1983, 1997-98, 2015, 2017, 2023, 2026)", ml, 16, { tam: 10.5, color: "#cbd5e1" });
  // temperatura normal del mes y la elegida
  const xc = X(clim), xa = X(abs);
  ctx.strokeStyle = "#e2e8f0"; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(xc, yb); ctx.lineTo(xa, yb); ctx.stroke();
  ctx.beginPath(); ctx.arc(xc, yb, 6, 0, 7); ctx.fillStyle = "#0c1e2e"; ctx.fill(); ctx.strokeStyle = "#fff"; ctx.stroke();
  ctx.beginPath(); ctx.arc(xa, yb, 10, 0, 7); ctx.fillStyle = abs > rec ? "#f0abfc" : "#fff"; ctx.fill();
  txt(`normal en ${MESC[est.mes]}: ${clim.toFixed(1)} °C`, xc, yb + 52, { tam: 11, alin: xc < W * 0.25 ? "left" : "center", color: "#cbd5e1" });
  txt(`${abs.toFixed(1)} °C`, xa, H - 10, { tam: 20, peso: 700, alin: xa > W - 60 ? "right" : "center", color: abs > rec ? "#f0abfc" : "#fff" });
  for (let t = 20; t <= 36; t += 4) txt(`${t}°`, X(t), yb + 72, { tam: 10, alin: "center", color: "#64788a" });
}
function txt(s, x, y, o = {}) {
  ctx.font = `${o.peso || 500} ${o.tam || 11}px ${FUENTE}`; ctx.textAlign = o.alin || "left"; ctx.fillStyle = o.color || "#e8eef4"; ctx.fillText(s, x, y);
}

function veredicto() {
  const R = CL[est.reg], M = REG[est.reg], clim = R.clim[est.mes], abs = clim + est.anom, rec = R.record_abs[0];
  const hitos = Object.entries(R.hitos).map(([k, [t, a]]) => ({ k, t, a })).sort((x, y) => Math.abs(x.t - abs) - Math.abs(y.t - abs));
  const parecidos = hitos.filter((h) => Math.abs(h.t - abs) <= 0.6).slice(0, 3);
  let nivel, texto;
  if (abs < M.umbral[0]) {
    nivel = "bajo";
    texto = `Un mar de ${abs.toFixed(1)} °C ${M.cerca} queda por debajo del ${M.umbral[1]} (~${M.umbral[0]} °C). Hay calor anómalo, con efectos en la pesca y el clima, pero no alcanza para las grandes lluvias. Así estaba la costa en octubre: anomalía récord, pero en el mes más frío del año. En noviembre el mar ya llegó a ~27.4 °C y pasó el umbral.`;
  } else if (abs <= rec) {
    nivel = "conocido";
    texto = `Ya pasó: ${parecidos.length ? parecidos.map((h) => `${fecha(h.k)} (${h.t.toFixed(1)} °C)`).join(", ") : "temperaturas parecidas se midieron en los grandes Niños"}. ${est.reg === "n12" ? "Con el mar a 28 °C en marzo frente a Piura hubo desastre cuatro veces: 1983, 1998, 2017 y 2023. En 2017, 1.7 millones de personas damnificadas o afectadas (INDECI)." : "Con el Pacífico central sobre 28 °C la zona de lluvias se muda al centro del océano: sequía en Indonesia y Australia, lluvias en la costa de Sudamérica."}`;
  } else if (abs <= rec + 1.5) {
    nivel = "nunca";
    texto = `<b>Nunca medido.</b> ${abs.toFixed(1)} °C supera el récord de ${rec.toFixed(1)} °C (${fecha(R.record_abs[1])}). No hay antecedente para estimar cuánta lluvia traería; sobre el umbral, un mar más caliente alimenta más lluvia, así que lo razonable es esperar más que en el peor caso conocido.`;
  } else {
    nivel = "fuera";
    texto = `<b>Muy por encima de todo lo medido.</b> ${abs.toFixed(1)} °C es ${(abs - rec).toFixed(1)} °C más que el récord de esta zona desde 1982. Desde que hay mediciones satelitales no se registró nada parecido, y el modelo de esta página no puede decir cómo se comportaría la atmósfera: sería territorio desconocido.`;
  }
  if (est.reg === "n12" && (est.mes < 1 || est.mes > 4)) texto += ` <i>Ojo: las grandes lluvias de la costa norte se concentran de febrero a abril, cuando el mar ya está caliente por la estación; en ${MESL[est.mes]} la misma anomalía pesa distinto.</i>`;
  $("#ysi-ver").innerHTML = `<p class="ver ${nivel}">${texto}</p>`;

  const f = frecuencia(est.anom), ext = est.reg === "n34";
  $("#ysi-mod").innerHTML = ext
    ? `<table><caption>¿Cada cuánto produce el modelo un Niño con pico de ${sg(est.anom)} °C o más en el Pacífico central? (60 000 años simulados por escenario)</caption><tr><th>Escenario</th><th>Uno cada…</th></tr>${f.map(([n, v, A]) => `<tr><td>${n}</td><td>${v === null ? `nunca en ${A.toLocaleString("es-PE")} años` : v < 1000 ? `${Math.round(v)} años` : `${Math.round(v).toLocaleString("es-PE")} años`}</td></tr>`).join("")}</table>`
    : `<p class="nota">El modelo de esta página simula el Pacífico central, no la costa. Para la costa solo se puede comparar con lo ya medido: la anomalía más alta registrada desde 1982 es ${sg(CL.n12.record_anom[0])} °C (${fecha(CL.n12.record_anom[1])}), y la temperatura real más alta, ${CL.n12.record_abs[0].toFixed(1)} °C (${fecha(CL.n12.record_abs[1])}). Estaciones junto a la orilla registran localmente valores mayores que este promedio regional.</p>`;
}
function todo() {
  document.querySelectorAll("#ysi-reg button").forEach((b) => b.classList.toggle("on", b.dataset.reg === est.reg));
  document.querySelectorAll("#ysi-mes button").forEach((b) => b.classList.toggle("on", +b.dataset.m === est.mes));
  $("#ysi-v").textContent = `${sg(est.anom)} °C`;
  pintar(); veredicto();
}

$("#ysi-mes").innerHTML = MESC.map((m, i) => `<button data-m="${i}">${m}</button>`).join("");
$("#ysi-reg").onclick = (e) => { const r = e.target.dataset?.reg; if (r) { est.reg = r; todo(); } };
$("#ysi-mes").onclick = (e) => { const m = e.target.dataset?.m; if (m !== undefined) { est.mes = +m; todo(); } };
$("#ysi-a").oninput = (e) => { est.anom = +e.target.value; todo(); };
document.querySelectorAll("#ysi-rap button").forEach((b) => (b.onclick = () => {
  const [r, m, a] = b.dataset.caso.split(","); est.reg = r; est.mes = +m; est.anom = +a; $("#ysi-a").value = a; todo();
}));
new ResizeObserver(() => {
  const r = c.parentElement.getBoundingClientRect(), dpr = Math.min(devicePixelRatio || 1, 2.5);
  W = r.width; H = r.height; c.width = Math.round(W * dpr); c.height = Math.round(H * dpr); ctx.setTransform(dpr, 0, 0, dpr, 0, 0); pintar();
}).observe(c.parentElement);
$("#ysi-a").value = est.anom;
todo();
