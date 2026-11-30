// Mapa de zonas de impacto: mundo, Latinoamérica y Perú. Datos: etl/zonas.py (ver docs/zonas.md).
const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const num = (v) => (v == null ? "s/d" : v.toLocaleString("es-PE"));
const FUENTE = "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif";
const C_TIPO = { lluvia_extrema: "#38bdf8", sequia: "#f59e0b", incendios: "#ef4444", calor: "#f472b6", pesca: "#a78bfa" };
const C_IMP = { lluvia_inundacion: "#38bdf8", huaicos: "#fb7185", sequia_heladas: "#f59e0b", senal_debil: "#3b5166" };
const VISTAS = { mundo: [-168, -56, 180, 74], latam: [-118, -57, -32, 34], peru: [-82.2, -18.8, -68, 0.4] };

const [mundo, zm, zp] = await Promise.all(["mundo", "zonas_mundo", "zonas_peru"].map((n) => fetch(`data/${n}.json`).then((r) => r.json())));
const est = { vista: "mundo", zona: "costa_norte_peru_ecuador", dep: "PIURA", caja: [...VISTAS.mundo] };
const lienzo = $("#c-mapa"), ctx = lienzo.getContext("2d");
let W = 0, H = 0, proy = null;

function proyeccion() {
  const [x0, y0, x1, y1] = est.caja, k = Math.cos((((y0 + y1) / 2) * Math.PI) / 180);
  const s = Math.min(W / ((x1 - x0) * k), H / (y1 - y0)), ox = (W - (x1 - x0) * k * s) / 2, oy = (H - (y1 - y0) * s) / 2;
  return { kx: k * s, ky: s, xy: ([lon, lat]) => [ox + (lon - x0) * k * s, oy + (y1 - lat) * s], inv: (px, py) => [x0 + (px - ox) / (k * s), y1 - (py - oy) / s] };
}
function trazar(anillo) {
  ctx.beginPath();
  anillo.forEach((p, i) => { const [x, y] = proy.xy(p); i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); });
  ctx.closePath();
}
function dentro([x, y], anillo) {
  let d = false;
  for (let i = 0, j = anillo.length - 1; i < anillo.length; j = i++) {
    const [xi, yi] = anillo[i], [xj, yj] = anillo[j];
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) d = !d;
  }
  return d;
}
const zonasVisibles = () => zm.zonas.filter((z) => est.vista === "mundo" || z.ambito === "latam");

function pintar() {
  if (!W) return;
  ctx.clearRect(0, 0, W, H);
  proy = proyeccion();
  const peru = est.vista === "peru";
  for (const p of mundo.paises) for (const a of p.poligonos) {
    trazar(a); ctx.fillStyle = peru && p.iso3 === "PER" ? "#0c1e2e" : "#1d3a50"; ctx.fill();
    ctx.strokeStyle = "#35566e"; ctx.lineWidth = 0.6; ctx.stroke();
  }
  if (peru) {
    for (const d of zp.departamentos) for (const a of d.poligonos) {
      trazar(a); ctx.globalAlpha = d.id === est.dep ? 0.95 : 0.6; ctx.fillStyle = C_IMP[d.impacto_principal]; ctx.fill(); ctx.globalAlpha = 1;
      ctx.strokeStyle = d.id === est.dep ? "#fff" : "#06121d"; ctx.lineWidth = d.id === est.dep ? 2 : 0.8; ctx.stroke();
    }
    for (const d of zp.departamentos) {
      const t = (d.danos_2017.damnificados ?? 0) + (d.danos_2017.afectados ?? 0);
      if (!t) continue;
      const [x, y] = proy.xy(d.centro), r = Math.sqrt(t / 470000) * Math.min(W, H) * 0.055;
      ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fillStyle = "#ffffff2e"; ctx.fill(); ctx.strokeStyle = "#fff"; ctx.lineWidth = 1.2; ctx.stroke();
    }
    const cerca = est.caja[2] - est.caja[0] < 9 || W > 700;
    ctx.textAlign = "center";
    for (const d of zp.departamentos) if (cerca || d.id === est.dep) {
      const [x, y] = proy.xy(d.centro); ctx.font = `${d.id === est.dep ? 700 : 500} 11px ${FUENTE}`;
      ctx.strokeStyle = "#06121d"; ctx.lineWidth = 3; ctx.strokeText(d.nombre, x, y + 4); ctx.fillStyle = "#fff"; ctx.fillText(d.nombre, x, y + 4);
    }
    ctx.font = `11px ${FUENTE}`; ctx.fillStyle = "#93a7b8"; ctx.textAlign = "left";
    ctx.fillText("○ personas damnificadas o afectadas en 2017 (INDECI)", 10, H - 10);
  } else {
    const zs = zonasVisibles();
    for (const z of zs) {
      const sel = z.id === est.zona;
      trazar(z.poligono); ctx.globalAlpha = sel ? 0.7 : 0.38; ctx.fillStyle = C_TIPO[z.tipo]; ctx.fill(); ctx.globalAlpha = 1;
      ctx.strokeStyle = sel ? "#fff" : C_TIPO[z.tipo]; ctx.lineWidth = sel ? 2 : 1; ctx.stroke();
    }
    zs.forEach((z, i) => {
      const [x, y] = proy.xy(z.centro), sel = z.id === est.zona, r = sel ? 10 : 8;
      ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fillStyle = sel ? "#fff" : "#06121dcc"; ctx.fill(); ctx.strokeStyle = C_TIPO[z.tipo]; ctx.lineWidth = 1.5; ctx.stroke();
      ctx.font = `600 ${sel ? 11 : 10}px ${FUENTE}`; ctx.fillStyle = sel ? "#06121d" : "#e8eef4"; ctx.textAlign = "center"; ctx.fillText(i + 1, x, y + 3.5);
      if (sel || est.caja[2] - est.caja[0] < 70) {
        ctx.font = `600 11px ${FUENTE}`; ctx.textAlign = "left"; ctx.strokeStyle = "#06121d"; ctx.lineWidth = 3;
        ctx.strokeText(z.nombre, x + r + 4, y + 4); ctx.fillStyle = "#fff"; ctx.fillText(z.nombre, x + r + 4, y + 4);
      }
    });
  }
}

const insignia = (estado) => `<span class="insig ${esc(estado)}">${esc(estado === "sin_dato" ? "sin dato" : estado)}</span>`;
const fuente = (e) => (e.url ? `<a href="${esc(e.url)}" target="_blank" rel="noopener">${esc(e.fuente)}</a>` : esc(e.fuente));

function ficha() {
  const caja = $("#zona-ficha");
  if (est.vista === "peru") {
    const d = zp.departamentos.find((x) => x.id === est.dep), g = d.danos_2017, q = d.exposicion_quebradas, v = d.danos_1997_98;
    const filas = [];
    filas.push(g.damnificados == null
      ? `<li><b>Niño costero 2017:</b> el informe preliminar del INDECI no tabula este departamento. Sin dato no significa cero. ${insignia("sin_dato")}</li>`
      : `<li><b>Niño costero 2017:</b> ${num(g.damnificados)} damnificados y ${num(g.afectados)} afectados (${num(g.pct_poblacion_damnificada_afectada)} % de la población censada), ${num(g.fallecidos)} fallecidos, ${num(g.viviendas_destruidas_inhabitables)} viviendas destruidas o inhabitables. ${insignia(g.estado)}</li>`);
    if (v.damnificados?.valor != null) filas.push(`<li><b>1997-98:</b> ${num(v.damnificados.valor)} damnificados. ${insignia(v.damnificados.estado)}</li>`);
    if (v.viviendas_impactadas_inundacion?.valor != null) filas.push(`<li><b>1997-98:</b> ${num(v.viviendas_impactadas_inundacion.valor)} viviendas impactadas por inundación (IGP). ${insignia(v.viviendas_impactadas_inundacion.estado)}</li>`);
    filas.push(q.ccpp
      ? `<li><b>Hoy (aviso SENAMHI del ${esc(zp.meta.exposicion_quebradas.fecha_aviso)}):</b> ${num(q.poblacion)} personas y ${num(q.viviendas)} viviendas en ${num(q.ccpp)} centros poblados con aviso de activación de quebradas; ${num(q.por_nivel["4"]?.ccpp ?? 0)} en el nivel más alto. ${insignia(q.estado)}</li>`
      : `<li><b>Hoy:</b> sin centros poblados en el aviso de quebradas del ${esc(zp.meta.exposicion_quebradas.fecha_aviso)}. Eso no significa ausencia de riesgo.</li>`);
    caja.innerHTML = `<h3>${esc(d.nombre)}</h3>
      <p class="etqs"><span class="etq" style="--c:${C_IMP[d.impacto_principal]}">${esc(zp.meta.impactos[d.impacto_principal])}</span><span class="etq">Población 2017: ${num(d.poblacion.valor)}</span></p>
      <p>${esc(d.impacto_descripcion)} ${insignia(d.impacto_estado)}</p><ul>${filas.join("")}</ul>`;
  } else {
    const z = zm.zonas.find((x) => x.id === est.zona), e = z.ejemplo;
    caja.innerHTML = `<h3>${esc(z.nombre)}</h3>
      <p class="etqs">${z.tipos.map((t) => `<span class="etq" style="--c:${C_TIPO[t]}">${esc(zm.meta.tipos[t])}</span>`).join("")}<span class="etq">${esc(z.temporada)}</span><span class="etq">señal ${esc(z.senal)}</span></p>
      <p>${esc(z.descripcion)}</p>
      <ul><li><b>${esc(e.evento)} (${esc(e.anio)}):</b> ${esc(e.dato)} ${insignia(e.estado)}<br><small>${fuente(e)}${e.nota ? " · " + esc(e.nota) : ""}</small></li>
      ${(z.ejemplos_extra || []).slice(0, 2).map((x) => `<li><b>${esc(x.evento)} (${esc(x.anio)}):</b> ${esc(x.dato)} ${insignia(x.estado)}<br><small>${fuente(x)}</small></li>`).join("")}</ul>`;
  }
}
function lista() {
  const peru = est.vista === "peru";
  $("#zona-lista").innerHTML = peru
    ? zp.departamentos.map((d) => `<button data-id="${esc(d.id)}" class="${d.id === est.dep ? "on" : ""}">${esc(d.nombre)}</button>`).join("")
    : zonasVisibles().map((z, i) => `<button data-id="${esc(z.id)}" class="${z.id === est.zona ? "on" : ""}">${i + 1}. ${esc(z.nombre)}</button>`).join("");
  const tipos = peru ? Object.entries(zp.meta.impactos).map(([k, v]) => [C_IMP[k], v]) : Object.entries(zm.meta.tipos).map(([k, v]) => [C_TIPO[k], v]);
  $("#zona-leyenda").innerHTML = tipos.map(([c, n]) => `<span><i class="p" style="background:${c}"></i>${esc(n)}</span>`).join("");
  $("#zona-nota").textContent = peru
    ? zp.meta.impacto_nota + " Daños de 2017: informe preliminar del INDECI (corte 4 de julio de 2017), que solo tabula 13 departamentos."
    : zm.meta.descripcion + " " + zm.meta.advertencia;
}
function todo() {
  if (est.vista !== "peru" && !zonasVisibles().some((z) => z.id === est.zona)) est.zona = "costa_norte_peru_ecuador";
  document.querySelectorAll("#conm-mapa button").forEach((b) => b.classList.toggle("on", b.dataset.vista === est.vista));
  pintar(); ficha(); lista();
}

$("#conm-mapa").onclick = (e) => { const v = e.target.dataset?.vista; if (v) { est.vista = v; est.caja = [...VISTAS[v]]; todo(); } };
function encuadrar(x0, y0, x1, y1) {
  const an = Math.min(Math.max(x1 - x0, 3), 348), al = Math.min(Math.max(y1 - y0, 2.4), 130);
  x0 = Math.min(Math.max(x0, -180), 180 - an); y0 = Math.min(Math.max(y0, -60), 80 - al);
  est.caja = [x0, y0, x0 + an, y0 + al]; pintar();
}
function zoomMapa(f, centro) {
  const [x0, y0, x1, y1] = est.caja, [cx, cy] = centro || [(x0 + x1) / 2, (y0 + y1) / 2];
  encuadrar(cx - (cx - x0) * f, cy - (cy - y0) * f, cx + (x1 - cx) * f, cy + (y1 - cy) * f);
}
$("#mapa-zoom").onclick = (e) => {
  const z = e.target.dataset?.z; if (z === undefined) return;
  if (z === "0") { est.caja = [...VISTAS[est.vista]]; pintar(); } else zoomMapa(+z);
};
$("#zona-lista").onclick = (e) => { const id = e.target.dataset?.id; if (id) { est.vista === "peru" ? (est.dep = id) : (est.zona = id); todo(); } };
const dedos = new Map(); let movido = 0;
const lonlat = (e) => { const r = lienzo.getBoundingClientRect(); return proy.inv(e.clientX - r.left, e.clientY - r.top); };
lienzo.addEventListener("pointerdown", (e) => { dedos.set(e.pointerId, [e.clientX, e.clientY]); movido = 0; lienzo.setPointerCapture(e.pointerId); });
lienzo.addEventListener("pointermove", (e) => {
  if (!dedos.has(e.pointerId)) return;
  const antes = [...dedos.values()]; dedos.set(e.pointerId, [e.clientX, e.clientY]); const ahora = [...dedos.values()];
  if (ahora.length === 2) {
    const d0 = Math.hypot(antes[0][0] - antes[1][0], antes[0][1] - antes[1][1]), d1 = Math.hypot(ahora[0][0] - ahora[1][0], ahora[0][1] - ahora[1][1]);
    if (d0 > 8 && d1 > 8) { movido = 99; zoomMapa(d0 / d1); }
  } else {
    const i = [...dedos.keys()].indexOf(e.pointerId), dx = ahora[i][0] - antes[i][0], dy = ahora[i][1] - antes[i][1];
    movido += Math.abs(dx) + Math.abs(dy);
    if (movido > 6) { const [x0, y0, x1, y1] = est.caja, a = dx / proy.kx, b = dy / proy.ky; encuadrar(x0 - a, y0 + b, x1 - a, y1 + b); }
  }
});
const soltar = (e) => dedos.delete(e.pointerId);
lienzo.addEventListener("pointerup", soltar); lienzo.addEventListener("pointercancel", soltar);
lienzo.addEventListener("dblclick", (e) => zoomMapa(0.5, lonlat(e)));
lienzo.addEventListener("wheel", (e) => { if (e.ctrlKey || e.metaKey) { e.preventDefault(); zoomMapa(Math.exp(e.deltaY * 0.01), lonlat(e)); } }, { passive: false });
lienzo.onclick = (e) => {
  if (movido > 6) return;
  const r = lienzo.getBoundingClientRect(), p = proy.inv(e.clientX - r.left, e.clientY - r.top);
  if (est.vista === "peru") {
    const d = zp.departamentos.find((x) => x.poligonos.some((a) => dentro(p, a)));
    if (d) { est.dep = d.id; todo(); }
  } else {
    const c = zonasVisibles().filter((z) => dentro(p, z.poligono)).sort((a, b) => (a.caja[2] - a.caja[0]) * (a.caja[3] - a.caja[1]) - (b.caja[2] - b.caja[0]) * (b.caja[3] - b.caja[1]))[0];
    if (c) { est.zona = c.id; todo(); }
  }
};
new ResizeObserver(() => {
  const r = lienzo.parentElement.getBoundingClientRect(), dpr = Math.min(devicePixelRatio || 1, 2.5);
  W = r.width; H = r.height; lienzo.width = Math.round(W * dpr); lienzo.height = Math.round(H * dpr); ctx.setTransform(dpr, 0, 0, dpr, 0, 0); pintar();
}).observe(lienzo.parentElement);
const qs = new URLSearchParams(location.search);
if (VISTAS[qs.get("vista")]) { est.vista = qs.get("vista"); est.caja = [...VISTAS[est.vista]]; }
if (zp.departamentos.some((d) => d.id === qs.get("dep"))) est.dep = qs.get("dep");
if (zm.zonas.some((z) => z.id === qs.get("zona"))) est.zona = qs.get("zona");
if (+qs.get("zoom") > 0) { const d = zp.departamentos.find((x) => x.id === est.dep), z = zm.zonas.find((x) => x.id === est.zona); zoomMapa(1 / +qs.get("zoom"), est.vista === "peru" ? d.centro : z.centro); }
todo();
