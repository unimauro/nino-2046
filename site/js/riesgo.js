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
  const est = { mes: 1, peligro: "todos", dep: "PIURA" };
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
    const [x0, y0, x1, y1] = [-81.6, -18.6, -68.4, 0.2], k = Math.cos((-9 * Math.PI) / 180);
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
    for (const d of deps) {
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
    ctx.fillText(est.mes < 0 ? "dic 2026 – nov 2027" : etMes(M.meses[est.mes]), W - 10, 22);
    ctx.font = `500 10px ${FUENTE}`; ctx.fillStyle = "#334155"; ctx.fillText("Síntesis propia · no es pronóstico oficial · unimauro.github.io", W - 10, H - 8);
    document.querySelectorAll("#riesgo-meses button").forEach((b) => b.classList.toggle("on", +b.dataset.m === est.mes));
    document.querySelectorAll("#riesgo-peligros button").forEach((b) => b.classList.toggle("on", b.dataset.p === est.peligro));
    ficha();
  }

  function ficha() {
    const d = deps.find((x) => x.id === est.dep); if (!d) return;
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
    $("#riesgo-ficha").innerHTML = `<h3>${esc(d.nombre)}</h3>
      <p class="r-dato">Población: <b>${num(d.poblacion?.valor)}</b> <small>(censo ${d.poblacion?.anio ?? ""})</small>${d17 ? ` · En 2017: <b>${num(d17.damnificados)}</b> damnificados y <b>${num(d17.afectados)}</b> afectados` : ""}${d.exposicion_quebradas ? ` · <b>${num(d.exposicion_quebradas.poblacion)}</b> personas viven junto a quebradas activables` : ""}</p>
      ${mar}
      ${activos.length ? activos.map(([id, p]) => `<div class="r-peligro"><p><i style="background:${p.color}"></i><b>${esc(p.nombre)}</b> <small>${esc(p.estado)}</small></p>${barra(id)}${acciones(id)}</div>`).join("") : `<p class="r-dato">Sin una señal clara de El Niño para esta temporada en esta síntesis. Eso no significa que no haya riesgo: revisa los avisos de SENAMHI e INDECI.</p>`}
      ${pesca ? `<div class="r-peligro"><p><i style="background:#14b8a6"></i><b>${esc(pesca.nombre)}</b></p>${planDe(pesca, false)}</div>` : ""}`;
  }

  c.addEventListener("click", (e) => {
    const r = c.getBoundingClientRect(), p = proy.inv(e.clientX - r.left, e.clientY - r.top);
    const d = deps.find((x) => x.poligonos.some((pol) => dentro(p, pol)));
    if (d) { est.dep = d.id; pintar(); }
  });
  $("#riesgo-meses").onclick = (e) => { const m = e.target.closest("button")?.dataset.m; if (m !== undefined) { est.mes = +m; pintar(); } };
  $("#riesgo-peligros").onclick = (e) => { const p = e.target.closest("button")?.dataset.p; if (p) { est.peligro = p; pintar(); } };
  $("#riesgo-dep").innerHTML = deps.map((d) => `<option value="${d.id}">${esc(d.nombre)}</option>`).join("");
  $("#riesgo-dep").value = est.dep; $("#riesgo-dep").onchange = (e) => { est.dep = e.target.value; pintar(); };
  if (plan?.lecciones?.length) $("#riesgo-lecciones").innerHTML = `<h3>Lecciones de 1998, 2017 y 2023</h3><ul class="linea">${plan.lecciones.map((l) => `<li>${esc(l.texto)}${l.url ? ` <a href="${esc(l.url)}" target="_blank" rel="noopener">${esc(l.fuente || "fuente")}</a>` : ""}</li>`).join("")}</ul>`;
  $("#riesgo-reglas").innerHTML = Object.values(P).map((p) => `<li><b>${esc(p.nombre)}</b> (${esc(p.estado)}): ${esc(p.regla)}</li>`).join("");
  new ResizeObserver(() => { const r = caja.getBoundingClientRect(), dpr = Math.min(devicePixelRatio || 1, 2.5); W = r.width; H = r.height; c.width = Math.round(W * dpr); c.height = Math.round(H * dpr); pintar(); }).observe(caja);
}
