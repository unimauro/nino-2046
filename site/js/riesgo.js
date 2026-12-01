// Mapa de riesgo 2026-27 por departamento (y por distrito cuando exista data/riesgo_distritos.json).
// Datos: data/riesgo_regiones.json (etl/riesgo_regiones.py) y data/plan_ayuda.json (qué ayuda planificar).
const $ = (s) => document.querySelector(s);
const caja = $("#riesgo-caja");
if (caja) {
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const num = (v) => (v == null ? "s/d" : Math.round(v).toLocaleString("es-PE"));
  const FUENTE = "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif";
  const NIVEL_COL = ["#cbd5e1", "#fde68a", "#fb923c", "#dc2626"];
  const MESL = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "set", "oct", "nov", "dic"];
  const [R, plan] = await Promise.all([fetch("data/riesgo_regiones.json").then((r) => r.json()), fetch("data/plan_ayuda.json").then((r) => (r.ok ? r.json() : null)).catch(() => null)]);
  const M = R.meta, P = M.peligros, deps = R.departamentos;
  const est = { mes: 1, peligro: "todos", dep: "PIURA", vista: "dep", pd: "lluvias_fen", dist: null, caja: null };
  const PERU = [-81.6, -18.6, -68.4, 0.2];
  // vista por distrito: escenarios de riesgo de CENEPRED (se carga solo al pedirla)
  const PD = { lluvias_fen: { nombre: "Lluvias de El Niño", col: 6 }, verano27: { nombre: "Lluvias ene-mar 2027", col: -1 }, sequia: { nombre: "Sequía / déficit hídrico", col: 7 }, heladas: { nombre: "Heladas y friaje", col: 8 } };
  let DIST = null, GEO = null;
  const nivelDist = (f) => (est.pd === "verano27" ? Math.max(f[9], f[10]) : f[PD[est.pd].col]);
  const COL_D = (n) => (n < 0 ? "#e5e7eb" : ["#dbeafe", "#fde68a", "#fb923c", "#dc2626"][n]);
  const c = $("#c-riesgo"), ctx = c.getContext("2d");
  let W = 0, H = 0, proy = null;
  const etMes = (m) => `${MESL[+m.slice(5) - 1]} ${m.slice(2, 4)}`;

  $("#riesgo-meses").innerHTML = `<button data-m="-1">Toda la temporada</button>` + M.meses.map((m, i) => `<button data-m="${i}">${etMes(m)}</button>`).join("");
  $("#riesgo-peligros").innerHTML = `<button data-p="todos">Todos</button>` + Object.entries(P).map(([id, p]) => `<button data-p="${id}"><i style="background:${p.color}"></i>${esc(p.nombre)}</button>`).join("");
  $("#riesgo-ley").innerHTML = M.niveles.map((n, i) => `<span><i style="background:${NIVEL_COL[i]}"></i>${n}</span>`).join("");

  const nivel = (d) => {
    const ps = est.peligro === "todos" ? Object.keys(P) : [est.peligro];
    const meses = est.mes < 0 ? M.meses.map((_, i) => i) : [est.mes];
    return Math.max(0, ...ps.flatMap((p) => meses.map((k) => d.niveles[p][k])));
  };
  function proyeccion() {
    const [x0, y0, x1, y1] = est.caja || PERU, k = Math.cos((((y0 + y1) / 2) * Math.PI) / 180);
    const s = Math.min(W / ((x1 - x0) * k), H / (y1 - y0)), ox = (W - (x1 - x0) * k * s) / 2, oy = (H - (y1 - y0) * s) / 2;
    return { xy: ([lon, lat]) => [ox + (lon - x0) * k * s, oy + (y1 - lat) * s], inv: (px, py) => [x0 + (px - ox) / (k * s), y1 - (py - oy) / s] };
  }
  const trazar = (an) => { ctx.beginPath(); an.forEach((p, i) => { const [x, y] = proy.xy(p); i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); }); ctx.closePath(); };
  const dentro = ([x, y], an) => { let d = false; for (let i = 0, j = an.length - 1; i < an.length; j = i++) { const [xi, yi] = an[i], [xj, yj] = an[j]; if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) d = !d; } return d; };

  function pintar() {
    if (!W) return;
    const dpr = Math.min(devicePixelRatio || 1, 2.5);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H); proy = proyeccion();
    ctx.fillStyle = "#bfe3f0"; ctx.fillRect(0, 0, W, H);
    if (est.vista === "dist" && DIST) {
      for (const g of GEO) { const f = DIST.get(g.ubigeo); const n = f ? nivelDist(f) : -1; for (const pol of g.poligonos) { trazar(pol); ctx.fillStyle = COL_D(n); ctx.fill(); ctx.strokeStyle = g.ubigeo === est.dist ? "#0f172a" : "#ffffff99"; ctx.lineWidth = g.ubigeo === est.dist ? 2 : 0.4; ctx.stroke(); } }
      for (const d of deps) for (const pol of d.poligonos) { trazar(pol); ctx.strokeStyle = "#334155"; ctx.lineWidth = 0.9; ctx.stroke(); }
    } else for (const d of deps) {
      const n = nivel(d);
      for (const pol of d.poligonos) { trazar(pol); ctx.fillStyle = NIVEL_COL[n]; ctx.fill(); ctx.strokeStyle = d.id === est.dep ? "#0f172a" : "#ffffff"; ctx.lineWidth = d.id === est.dep ? 2.4 : 0.9; ctx.stroke(); }
    }
    ctx.font = `600 ${W < 520 ? 9.5 : 11}px ${FUENTE}`; ctx.textAlign = "center";
    for (const d of deps) {
      const [x, y] = proy.xy(d.centro), n = nivel(d);
      if (d.id === "CALLAO") continue;
      ctx.lineWidth = 3; ctx.strokeStyle = "#ffffffcc"; ctx.strokeText(d.nombre, x, y); ctx.fillStyle = n >= 3 ? "#7f1d1d" : "#0f172a"; ctx.fillText(d.nombre, x, y);
    }
    ctx.textAlign = "right"; ctx.font = `700 ${W < 520 ? 12 : 15}px ${FUENTE}`; ctx.fillStyle = "#0f172a";
    ctx.fillText(est.vista === "dist" ? `CENEPRED · ${PD[est.pd].nombre}` : est.mes < 0 ? "dic 2026 – nov 2027" : etMes(M.meses[est.mes]), W - 10, 22);
    ctx.font = `500 10px ${FUENTE}`; ctx.fillStyle = "#334155"; ctx.fillText("Síntesis propia · no es pronóstico oficial · unimauro.github.io", W - 10, H - 8);
    document.querySelectorAll("#riesgo-meses button").forEach((b) => b.classList.toggle("on", +b.dataset.m === est.mes));
    document.querySelectorAll("#riesgo-peligros button").forEach((b) => b.classList.toggle("on", b.dataset.p === est.peligro));
    document.querySelectorAll("#riesgo-pd button").forEach((b) => b.classList.toggle("on", b.dataset.pd === est.pd));
    document.querySelectorAll("#riesgo-vista button").forEach((b) => b.classList.toggle("on", b.dataset.v === est.vista));
    $("#riesgo-meses").hidden = $("#riesgo-peligros").hidden = est.vista === "dist";
    $("#riesgo-pd").hidden = est.vista !== "dist";
    $("#riesgo-zoom").textContent = est.caja ? "Ver todo el Perú" : "Acercar a la región";
    $("#riesgo-ley").innerHTML = est.vista === "dist" ? [["bajo", 0], ["medio", 1], ["alto", 2], ["muy alto", 3], ["sin dato / no evaluado", -1]].map(([n, v]) => `<span><i style="background:${COL_D(v)}"></i>${n}</span>`).join("") : M.niveles.map((n, i) => `<span><i style="background:${NIVEL_COL[i]}"></i>${n}</span>`).join("");
    ficha(); if (est.vista === "dist" && DIST) listaDist();
  }

  function ficha() {
    const d = deps.find((x) => x.id === est.dep); if (!d) return;
    const fd = est.vista === "dist" && DIST && est.dist ? DIST.get(est.dist) : null;
    const NOMN = ["bajo", "medio", "alto", "muy alto"];
    const fichaDist = fd ? `<div class="r-dist"><h3>${esc(fd[1])} <small>· ${esc(fd[2])}, ${esc(d.nombre)}</small></h3>
      <p class="r-dato">Población (2020): <b>${num(fd[4])}</b>${fd[5] != null ? ` · Pobreza monetaria: <b>${fd[5].toLocaleString("es-PE")} %</b> <small>(2018)</small>` : ""}</p>
      <ul class="r-niv">${[["Lluvias de El Niño", fd[6]], ["Lluvias ene-mar 2027", Math.max(fd[9], fd[10])], ["Sequía / déficit hídrico", fd[7]], ["Heladas y friaje", fd[8]]].map(([n, v]) => `<li><i style="background:${COL_D(v)}"></i>${n}: <b>${v < 0 ? "sin dato / no evaluado" : NOMN[v]}</b></li>`).join("")}</ul>
      <p class="r-dato"><small>Escenarios de riesgo de CENEPRED (2026; heladas 2024). Un escenario de riesgo no es un pronóstico de daño.</small></p></div>` : "";
    const activos = Object.entries(P).filter(([id]) => d.niveles[id].some((v) => v > 0));
    const barra = (id) => `<div class="r-meses">${d.niveles[id].map((v, k) => `<span title="${etMes(M.meses[k])}: ${M.niveles[v]}" style="background:${NIVEL_COL[v]}"${k === est.mes ? ' class="hoy"' : ""}></span>`).join("")}</div>`;
    const pl = (id) => plan?.peligros?.find((p) => p.id === id || p.id?.startsWith(id.split("_")[0]));
    const fte = (a) => (a.url ? ` <a href="${esc(a.url)}" target="_blank" rel="noopener">${esc(a.fuente || "fuente")}</a>` : a.fuente ? ` <small>(${esc(a.fuente)})</small>` : "") + (a.estado && a.estado !== "verificado" ? ` <span class="insig ${esc(a.estado)}">${esc(a.estado === "sin_dato" ? "sin dato" : a.estado)}</span>` : "");
    const planDe = (p, abierto) => {
      if (!p) return "";
      const lista = (t, xs) => (xs?.length ? `<p class="r-fase">${t}</p><ul>${xs.map((a) => `<li>${esc(a.accion)}${a.responsable ? ` <small>· ${esc(a.responsable)}</small>` : ""}${fte(a)}</li>`).join("")}</ul>` : "");
      const prog = p.programas?.length ? `<p class="r-fase">Programas y cifras</p><ul>${p.programas.map((g) => `<li><b>${esc(g.nombre)}</b>: ${esc(g.que_hace)}${g.cifra ? ` <b>${esc(g.cifra)}</b>` : ""}${fte(g)}</li>`).join("")}</ul>` : "";
      return `<details class="r-plan"${abierto ? " open" : ""}><summary>Qué ayuda planificar${p.meses ? ` · ${esc(p.meses)}` : ""}</summary>${lista("Antes", p.antes)}${lista("Durante", p.durante)}${lista("Después", p.despues)}${prog}</details>`;
    };
    const acciones = (id) => planDe(pl(id), false);
    const norm = (t) => String(t).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toUpperCase();
    const pesca = plan?.peligros?.find((p) => p.id === "pesca_empleo" && p.regiones?.some((r) => norm(r) === norm(d.nombre)));
    const tm = d.temperatura_mar;
    const mar = tm ? `<p class="r-dato">Mar frente a la costa${est.mes >= 0 ? ` en ${etMes(M.meses[est.mes])}` : ", pico"}: <b>${est.mes >= 0 ? `${tm.rapido[est.mes] ?? "—"} a ${tm.extra[est.mes] ?? "—"} °C` : `${Math.max(...tm.rapido.filter(Number.isFinite))} a ${Math.max(...tm.extra.filter(Number.isFinite))} °C`}</b> <small>(si se apaga rápido / como 1983-98)</small></p>` : "";
    const d17 = d.danos_2017;
    $("#riesgo-ficha").innerHTML = `${fichaDist}<h3>${esc(d.nombre)}${fd ? " <small>(región)</small>" : ""}</h3>
      <p class="r-dato">Población: <b>${num(d.poblacion?.valor)}</b> <small>(censo ${d.poblacion?.anio ?? ""})</small>${d17 ? ` · En 2017: <b>${num(d17.damnificados)}</b> damnificados y <b>${num(d17.afectados)}</b> afectados` : ""}${d.exposicion_quebradas?.poblacion > 0 ? ` · <b>${num(d.exposicion_quebradas.poblacion)}</b> personas viven junto a quebradas activables` : ""}</p>
      ${mar}
      ${activos.length ? activos.map(([id, p]) => `<div class="r-peligro"><p><i style="background:${p.color}"></i><b>${esc(p.nombre)}</b> <small>${esc(p.estado)}</small></p>${barra(id)}${acciones(id)}</div>`).join("") : `<p class="r-dato">Sin una señal clara de El Niño para esta temporada en esta síntesis. Eso no significa que no haya riesgo: revisa los avisos de SENAMHI e INDECI.</p>`}
      ${pesca ? `<div class="r-peligro"><p><i style="background:#14b8a6"></i><b>${esc(pesca.nombre)}</b></p>${planDe(pesca, false)}</div>` : ""}`;
  }

  c.addEventListener("click", (e) => {
    const r = c.getBoundingClientRect(), p = proy.inv(e.clientX - r.left, e.clientY - r.top);
    const d = deps.find((x) => x.poligonos.some((pol) => dentro(p, pol)));
    if (d) est.dep = d.id;
    if (est.vista === "dist" && GEO) { const g = GEO.find((x) => x.caja[0] <= p[0] && p[0] <= x.caja[2] && x.caja[1] <= p[1] && p[1] <= x.caja[3] && x.poligonos.some((pol) => dentro(p, pol))); if (g) est.dist = g.ubigeo; }
    pintar();
  });
  const cajaDe = (pols) => { let a = 999, b = 999, cc = -999, dd = -999; for (const pol of pols) for (const [x, y] of pol) { a = Math.min(a, x); b = Math.min(b, y); cc = Math.max(cc, x); dd = Math.max(dd, y); } return [a, b, cc, dd]; };
  async function cargarDist() {
    if (DIST) return;
    $("#riesgo-estado").textContent = "Cargando 1,890 distritos…";
    const [m, g] = await Promise.all([fetch("data/riesgo_distritos_min.json").then((r) => r.json()), fetch("data/distritos_geo.json").then((r) => r.json())]);
    DIST = new Map(m.d.map((f) => [f[0], f])); GEO = g.distritos.map((x) => ({ ...x, caja: cajaDe(x.poligonos) }));
    $("#riesgo-estado").textContent = "";
  }
  function listaDist() {
    const dep = est.caja ? deps.find((x) => x.id === est.dep) : null;
    const filas = [...DIST.values()].filter((f) => nivelDist(f) === 3 && (!dep || f[3] === dep.id)).sort((a, b) => (b[4] || 0) - (a[4] || 0));
    const total = filas.reduce((s2, f) => s2 + (f[4] || 0), 0);
    $("#riesgo-lista").innerHTML = `<p class="r-dato"><b>${filas.length}</b> distritos con riesgo <b>muy alto</b> de ${PD[est.pd].nombre.replace(/^L/, "l").replace(/^S/, "s").replace(/^H/, "h")}${dep ? ` en ${esc(dep.nombre)}` : " en el Perú"}, donde viven <b>${num(total)}</b> personas (2020). Los de más población:</p>
      <div class="tabla-caja"><table class="tabla-imp"><tr><th>Distrito</th><th>Provincia</th><th>Región</th><th>Población</th><th>Pobreza</th></tr>${filas.slice(0, 15).map((f) => `<tr><td>${esc(f[1])}</td><td>${esc(f[2])}</td><td>${esc(deps.find((x) => x.id === f[3])?.nombre || f[3])}</td><td class="n">${num(f[4])}</td><td class="n">${f[5] != null ? f[5].toLocaleString("es-PE") + " %" : "s/d"}</td></tr>`).join("")}</table></div>`;
  }
  $("#riesgo-vista").onclick = async (e) => { const v = e.target.closest("button")?.dataset.v; if (!v) return; if (v === "dist") await cargarDist(); est.vista = v; if (v === "dep") { $("#riesgo-lista").innerHTML = ""; est.dist = null; } pintar(); };
  $("#riesgo-pd").onclick = (e) => { const v = e.target.closest("button")?.dataset.pd; if (v) { est.pd = v; pintar(); } };
  $("#riesgo-zoom").onclick = () => { if (est.caja) est.caja = null; else { const d = deps.find((x) => x.id === est.dep); const [a, b, cc, dd] = cajaDe(d.poligonos), mx = (cc - a) * 0.08, my = (dd - b) * 0.08; est.caja = [a - mx, b - my, cc + mx, dd + my]; } pintar(); };
  $("#riesgo-pd").innerHTML = Object.entries(PD).map(([id, p]) => `<button data-pd="${id}">${esc(p.nombre)}</button>`).join("");
  $("#riesgo-meses").onclick = (e) => { const m = e.target.closest("button")?.dataset.m; if (m !== undefined) { est.mes = +m; pintar(); } };
  $("#riesgo-peligros").onclick = (e) => { const p = e.target.closest("button")?.dataset.p; if (p) { est.peligro = p; pintar(); } };
  $("#riesgo-dep").innerHTML = deps.map((d) => `<option value="${d.id}">${esc(d.nombre)}</option>`).join("");
  $("#riesgo-dep").value = est.dep; $("#riesgo-dep").onchange = (e) => { est.dep = e.target.value; est.dist = null; if (est.caja) { est.caja = null; $("#riesgo-zoom").click(); } else pintar(); };
  if (plan?.lecciones?.length) $("#riesgo-lecciones").innerHTML = `<h3>Lecciones de 1998, 2017 y 2023</h3><ul class="linea">${plan.lecciones.map((l) => `<li>${esc(l.texto)}${l.url ? ` <a href="${esc(l.url)}" target="_blank" rel="noopener">${esc(l.fuente || "fuente")}</a>` : ""}</li>`).join("")}</ul>`;
  $("#riesgo-reglas").innerHTML = Object.values(P).map((p) => `<li><b>${esc(p.nombre)}</b> (${esc(p.estado)}): ${esc(p.regla)}</li>`).join("");
  { // enlaces directos: ?riesgo=distrito&region=LIMA&peligro=sequia
    const qs = new URLSearchParams(location.search), reg = (qs.get("region") || "").toUpperCase();
    if (deps.some((x) => x.id === reg)) { est.dep = reg; $("#riesgo-dep").value = reg; }
    if (PD[qs.get("peligro")]) est.pd = qs.get("peligro");
    if (qs.get("riesgo") === "distrito") { await cargarDist(); est.vista = "dist"; if (reg) { const d = deps.find((x) => x.id === est.dep); const [a2, b2, c2, d2] = cajaDe(d.poligonos); est.caja = [a2 - 0.2, b2 - 0.2, c2 + 0.2, d2 + 0.2]; } }
  }
  new ResizeObserver(() => { const r = caja.getBoundingClientRect(), dpr = Math.min(devicePixelRatio || 1, 2.5); W = r.width; H = r.height; c.width = Math.round(W * dpr); c.height = Math.round(H * dpr); pintar(); }).observe(caja);
}
