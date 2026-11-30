// Corte animado del Pacífico ecuatorial: de un año normal a El Niño, paso a paso.
// Es un esquema: las temperaturas son valores típicos redondeados, no mediciones.
const $ = (s) => document.querySelector(s);
const FUENTE = "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif";
const quieto = matchMedia("(prefers-reduced-motion: reduce)").matches;
const PASOS = [
  { n: 0, t: "Año normal", d: "Los vientos alisios soplan de este a oeste y apilan el agua caliente junto a Indonesia, donde llueve. Frente al Perú aflora agua fría y rica en nutrientes: mar con anchoveta y costa seca." },
  { n: 0.3, t: "Los alisios se debilitan", d: "Los vientos aflojan y a veces soplan al revés en el Pacífico occidental. El agua caliente apilada al oeste ya no tiene quién la sostenga." },
  { n: 0.6, t: "Una onda cruza el océano", d: "El agua caliente viaja hacia el este como una onda bajo la superficie (onda Kelvin). Tarda entre dos y tres meses en cruzar el Pacífico y va hundiendo la termoclina a su paso." },
  { n: 0.85, t: "El agua caliente llega al Perú", d: "La termoclina se aplana y el afloramiento deja de traer agua fría. El mar frente a Piura se calienta varios grados y la anchoveta se aleja o se profundiza." },
  { n: 1, t: "Llueve en el desierto", d: "La zona de lluvias se muda al Pacífico central y oriental. Sobre el mar caliente de la costa norte se forman tormentas: lluvias intensas, ríos desbordados y huaicos. En Indonesia y Australia, sequía." },
];
const c = $("#c-oceano"), ctx = c.getContext("2d");
const est = { n: 0, meta: 0, paso: 0, auto: false, visible: false, t: 0 };
let W = 0, H = 0;
const mezcla = (a, b, k) => a + (b - a) * k;
const rnd = (i) => { const x = Math.sin(i * 127.1) * 43758.5453; return x - Math.floor(x); };

function colorTemp(T) { // 18 °C azul → 30 °C rojo
  const P = [[18, [20, 70, 130]], [22, [28, 120, 150]], [25, [70, 160, 140]], [27, [240, 180, 70]], [29, [240, 120, 50]], [31, [225, 60, 50]]];
  for (let i = 1; i < P.length; i++) if (T <= P[i][0]) {
    const k = Math.max(0, (T - P[i - 1][0]) / (P[i][0] - P[i - 1][0])), a = P[i - 1][1], b = P[i][1];
    return `rgb(${a.map((v, j) => Math.round(mezcla(v, b[j], k))).join(",")})`;
  }
  return "rgb(225,60,50)";
}
// u: 0 = Indonesia, 1 = Perú
const sst = (u, n) => mezcla(mezcla(29.8, 21, u ** 1.6), mezcla(29, 26.5, u ** 1.2), n);
function termo(u, n, t) { // profundidad relativa de la termoclina (0 superficie, 1 fondo)
  let p = mezcla(mezcla(0.66, 0.14, u), mezcla(0.5, 0.42, u), n);
  if (n > 0.32 && n < 0.9) { const pos = ((t * 0.00012) % 1.3) - 0.15; p += 0.13 * Math.exp(-(((u - pos) / 0.09) ** 2)) * Math.sin(Math.PI * Math.min(1, (n - 0.32) / 0.2)); }
  return p;
}

function nube(x, y, s, lluvia, t) {
  ctx.fillStyle = "#cbd5e1";
  for (const [dx, dy, r] of [[-22, 6, 16], [0, 0, 22], [24, 5, 17], [8, 10, 20], [-8, 10, 18]]) { ctx.beginPath(); ctx.arc(x + dx * s, y + dy * s, r * s, 0, 7); ctx.fill(); }
  if (lluvia <= 0.05) return;
  ctx.strokeStyle = "#7dd3fc"; ctx.lineWidth = 1.6 * s; ctx.globalAlpha = Math.min(1, lluvia);
  for (let i = 0; i < Math.round(14 * lluvia); i++) {
    const fx = x + (rnd(i + 3) - 0.5) * 80 * s, f = (t * 0.0012 + rnd(i)) % 1, fy = y + 26 * s + f * 60 * s;
    ctx.beginPath(); ctx.moveTo(fx, fy); ctx.lineTo(fx - 3 * s, fy + 9 * s); ctx.stroke();
  }
  ctx.globalAlpha = 1;
}
function pez(x, y, s, a) {
  ctx.globalAlpha = a; ctx.fillStyle = "#e2e8f0";
  ctx.beginPath(); ctx.ellipse(x, y, 7 * s, 2.6 * s, 0, 0, 7); ctx.fill();
  ctx.beginPath(); ctx.moveTo(x + 6 * s, y); ctx.lineTo(x + 11 * s, y - 3 * s); ctx.lineTo(x + 11 * s, y + 3 * s); ctx.closePath(); ctx.fill();
  ctx.globalAlpha = 1;
}

function pintar() {
  if (!W) return;
  const n = est.n, t = est.t, s = Math.max(0.7, Math.min(1.25, W / 760)), fs = Math.round(11 + 3 * s);
  const mar0 = H * 0.42, fondo = H - 6, xl = W * 0.09, xr = W * 0.9, alto = fondo - mar0;
  const U = (x) => (x - xl) / (xr - xl);
  ctx.clearRect(0, 0, W, H);
  const cielo = ctx.createLinearGradient(0, 0, 0, mar0); cielo.addColorStop(0, "#0a1a2a"); cielo.addColorStop(1, "#12304a");
  ctx.fillStyle = cielo; ctx.fillRect(0, 0, W, mar0);

  // mar: columnas con agua caliente sobre la termoclina y fría debajo
  const dx = 3;
  for (let x = xl; x < xr; x += dx) {
    const u = U(x), yt = mar0 + alto * termo(u, n, t), g = ctx.createLinearGradient(0, mar0, 0, fondo);
    const k = Math.min(0.98, (yt - mar0) / alto);
    g.addColorStop(0, colorTemp(sst(u, n))); g.addColorStop(k * 0.75, colorTemp(sst(u, n) - 2.5)); g.addColorStop(Math.min(1, k + 0.06), "#123c5e"); g.addColorStop(1, "#071a2c");
    ctx.fillStyle = g; ctx.fillRect(x, mar0, dx + 0.6, alto);
  }
  // termoclina
  ctx.setLineDash([4, 5]); ctx.strokeStyle = "#ffffffcc"; ctx.lineWidth = 1.6; ctx.beginPath();
  for (let x = xl; x <= xr; x += 6) { const y = mar0 + alto * termo(U(x), n, t); x === xl ? ctx.moveTo(x, y) : ctx.lineTo(x, y); }
  ctx.stroke(); ctx.setLineDash([]);
  // superficie con olas
  ctx.strokeStyle = "#ffffff55"; ctx.lineWidth = 1.2; ctx.beginPath();
  for (let x = xl; x <= xr; x += 5) { const y = mar0 + Math.sin(x * 0.05 + t * 0.002) * 1.6; x === xl ? ctx.moveTo(x, y) : ctx.lineTo(x, y); }
  ctx.stroke();

  // afloramiento y peces frente al Perú
  const fuerza = Math.max(0, 1 - n * 1.25);
  ctx.strokeStyle = "#bae6fd"; ctx.lineWidth = 2 * s;
  for (let i = 0; i < 5; i++) {
    const f = (t * 0.0005 + i / 5) % 1, x = xr - (8 + i * 9) * s, y = fondo - 10 - f * alto * 0.7;
    ctx.globalAlpha = fuerza * (1 - f) * 0.9; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x, y - 16 * s); ctx.lineTo(x - 4 * s, y - 10 * s); ctx.moveTo(x, y - 16 * s); ctx.lineTo(x + 4 * s, y - 10 * s); ctx.stroke();
  }
  ctx.globalAlpha = 1;
  for (let i = 0; i < 7; i++) {
    const x = xr - (30 + rnd(i) * 150) * s - Math.sin(t * 0.001 + i) * 8, y = mar0 + (14 + rnd(i + 9) * 40) * s + n * alto * 0.25;
    pez(x, y, s, Math.max(0, 1 - n * (1.1 + rnd(i) * 0.6)));
  }

  // tierra
  ctx.fillStyle = "#35503a"; ctx.beginPath(); ctx.moveTo(0, H); ctx.lineTo(0, mar0 - 14 * s); ctx.quadraticCurveTo(xl * 0.6, mar0 - 22 * s, xl, mar0 + 2); ctx.lineTo(xl, H); ctx.fill();
  ctx.fillStyle = "#6b5338"; ctx.beginPath(); ctx.moveTo(xr, H); ctx.lineTo(xr, mar0 + 2); ctx.lineTo(xr + (W - xr) * 0.35, mar0 - 6 * s); ctx.lineTo(xr + (W - xr) * 0.75, mar0 - 70 * s); ctx.lineTo(W, mar0 - 50 * s); ctx.lineTo(W, H); ctx.fill();

  // viento: rachas que cruzan de este a oeste (y al revés cuando El Niño avanza)
  const vel = mezcla(1, 0.12, n);
  for (let i = 0; i < 16; i++) {
    const fila = mar0 - (14 + (i % 4) * 13) * s, f = (rnd(i) + t * 0.00028 * vel * (0.7 + rnd(i + 5))) % 1;
    const alReves = n > 0.25 && i % 4 === 0, uu = alReves ? f * 0.45 : 1 - f, x = xl + uu * (xr - xl), largo = (26 + 34 * vel) * s * (alReves ? -1 : 1);
    ctx.globalAlpha = Math.sin(f * Math.PI) * (alReves ? Math.min(1, n * 1.4) * 0.9 : 0.25 + 0.6 * vel);
    ctx.strokeStyle = alReves ? "#fbbf24" : "#e2e8f0"; ctx.lineWidth = 1.6 * s; ctx.beginPath(); ctx.moveTo(x + largo, fila); ctx.lineTo(x, fila);
    ctx.lineTo(x + Math.sign(largo) * 6 * s, fila - 3 * s); ctx.moveTo(x, fila); ctx.lineTo(x + Math.sign(largo) * 6 * s, fila + 3 * s); ctx.stroke();
  }
  ctx.globalAlpha = 1;

  // lluvias: la nube principal viaja al este; otra se forma sobre la costa norte del Perú
  nube(mezcla(xl + (xr - xl) * 0.12, xl + (xr - xl) * 0.62, n), H * 0.12, s, 1, t);
  if (n > 0.7) nube(xr - 26 * s, H * 0.13, s * 0.85, (n - 0.7) / 0.3, t);

  // rótulos
  const rot = (txt, x, y, o = {}) => { ctx.font = `${o.peso || 500} ${o.tam || fs}px ${FUENTE}`; ctx.textAlign = o.alin || "left"; ctx.fillStyle = o.color || "#e8eef4"; ctx.fillText(txt, x, y); };
  rot("Indonesia", 6, mar0 - 28 * s, { peso: 600 }); rot("Perú", W - 6, mar0 - 78 * s, { alin: "right", peso: 600 });
  rot(n < 0.2 ? "← alisios fuertes" : n < 0.7 ? "alisios débiles" : "alisios muy débiles", W * 0.5, mar0 - 62 * s, { alin: "center" });
  rot(`${sst(0.05, n).toFixed(0)} °C`, xl + 8, mar0 + fs + 6, { peso: 700 });
  rot(`${sst(0.97, n).toFixed(0)} °C`, xr - 8, mar0 + fs + 6, { alin: "right", peso: 700 });
  rot("termoclina", xl + (xr - xl) * 0.42, mar0 + alto * termo(0.42, n, t) + fs + 6, { tam: fs - 1, color: "#ffffffcc" });
  rot("agua fría profunda", xl + (xr - xl) * 0.5, fondo - 8, { alin: "center", tam: fs - 1, color: "#93c5fd" });
  if (fuerza > 0.3) rot("afloramiento ↑", xr - 60 * s, fondo - 8, { alin: "right", tam: fs - 1, color: "#bae6fd" });
}

function interfaz() {
  const p = PASOS[est.paso];
  document.querySelectorAll("#oc-pasos button").forEach((b, i) => b.classList.toggle("on", i === est.paso));
  $("#oc-texto").innerHTML = `<b>${est.paso + 1}. ${p.t}.</b> ${p.d}`;
  $("#oc-auto").textContent = est.auto ? "❚❚ Pausar" : "▶ Ver el proceso";
}
function irA(i) { est.paso = i; est.meta = PASOS[i].n; $("#oc-n").value = est.meta; interfaz(); if (quieto) { est.n = est.meta; pintar(); } }

$("#oc-pasos").innerHTML = PASOS.map((p, i) => `<button data-i="${i}">${i + 1}. ${p.t}</button>`).join("");
$("#oc-pasos").onclick = (e) => { const i = e.target.dataset?.i; if (i !== undefined) { est.auto = false; irA(+i); } };
$("#oc-n").oninput = (e) => {
  est.auto = false; est.meta = +e.target.value;
  est.paso = PASOS.reduce((m, p, i) => (Math.abs(p.n - est.meta) < Math.abs(PASOS[m].n - est.meta) ? i : m), 0); interfaz();
  if (quieto) { est.n = est.meta; pintar(); }
};
let relojAuto = 0;
$("#oc-auto").onclick = () => {
  est.auto = !est.auto; clearInterval(relojAuto);
  if (est.auto) { irA(0); relojAuto = setInterval(() => { if (!est.auto) return clearInterval(relojAuto); if (est.paso === PASOS.length - 1) { est.auto = false; clearInterval(relojAuto); interfaz(); } else irA(est.paso + 1); }, 4200); }
  interfaz();
};

new ResizeObserver(() => {
  const r = c.parentElement.getBoundingClientRect(), dpr = Math.min(devicePixelRatio || 1, 2.5);
  W = r.width; H = r.height; c.width = Math.round(W * dpr); c.height = Math.round(H * dpr); ctx.setTransform(dpr, 0, 0, dpr, 0, 0); pintar();
}).observe(c.parentElement);
new IntersectionObserver((e) => { est.visible = e[0].isIntersecting; }).observe(c);
function cuadro(t) {
  if (est.visible) { est.t = t; est.n += (est.meta - est.n) * 0.035; if (Math.abs(est.meta - est.n) < 0.001) est.n = est.meta; pintar(); }
  requestAnimationFrame(cuadro);
}
const pasoQ = +new URLSearchParams(location.search).get("paso");
irA(pasoQ >= 1 && pasoQ <= PASOS.length ? pasoQ - 1 : 0);
if (pasoQ) est.n = est.meta;
if (!quieto) requestAnimationFrame(cuadro);
