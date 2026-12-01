// Sección «Plan de mitigación»: por departamento → ciudades → distritos más afectados, 2027 y 2028 en adelante.
// Datos: data/mitigacion.json (etl/mitigacion.py, docs/mitigacion.md). Cada cifra con su fuente y estado.
const $ = (s) => document.querySelector(s);
if ($("#mit-cont")) {
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const D = await fetch("data/mitigacion.json").then((r) => r.json());
  const FU = Object.fromEntries((D.meta.fuentes || []).map((f) => [f.id, f]));
  const urlOk = (u) => /^https:\/\//.test(u || "");
  const ins = (e) => (e && e !== "verificado" ? ` <span class="insig ${esc(String(e).replace(/\s/g, "_"))}">${esc(e === "sin_dato" ? "sin dato" : e)}</span>` : "");
  const fte = (x) => {
    if (!x) return "";
    const f = FU[x.fuente_id], nom = x.fuente || f?.nombre || "fuente", u = x.url || f?.url;
    return (urlOk(u) ? ` <a class="mit-f" href="${esc(u)}" target="_blank" rel="noopener" title="${esc(nom)}">fuente</a>` : nom ? ` <small>(${esc(nom)})</small>` : "") + ins(x.estado);
  };
  const NIV = { "muy alto": 3, alto: 2, vigilar: 1, medio: 1, bajo: 0, sin_dato: -1 };
  const chip = (n) => `<span class="mit-niv n${NIV[n] ?? 0}">${esc(n === "sin_dato" ? "sin dato" : n)}</span>`;
  const fmt = (v) => Number(v).toLocaleString("es-PE");
  const accion = (a) => `<li><b>${esc(a.accion)}</b><br><small>${a.quien ? `Quién: ${esc(a.quien)}` : ""}${a.cuando ? ` · Cuándo: ${esc(a.cuando)}` : ""}${a.costo_ref?.texto ? ` · Costo de referencia: ${esc(a.costo_ref.texto)}${ins(a.costo_ref.estado)}` : ""}</small>${fte(a)}</li>`;
  const deps = D.departamentos.filter((d) => d.prioridad).concat(D.departamentos.filter((d) => !d.prioridad));
  const N = D.nacional;
  $("#mit-nacional").innerHTML = `
    <div class="mig-bloque"><h3>Lo que dice el pronóstico oficial</h3><ul class="linea">${(N.pronostico_oficial || []).map((x) => `<li>${esc(x.texto)}${fte(x)}</li>`).join("")}</ul></div>
    <details class="r-como"><summary>Acciones nacionales: 2027 y 2028 en adelante</summary>
      <h4>2027 (${esc(D.meta.plazos["2027"])})</h4><ul class="linea">${(N.acciones_2027 || []).map(accion).join("")}</ul>
      <h4>2028 en adelante (${esc(D.meta.plazos["2028_mas"])})</h4><ul class="linea">${(N.acciones_2028_mas || []).map(accion).join("")}</ul>
      ${(N.contexto_adicional || []).length ? `<h4>Contexto</h4><ul class="linea">${N.contexto_adicional.map((x) => `<li>${esc(x.texto)}${fte(x)}</li>`).join("")}</ul>` : ""}
    </details>`;
  $("#mit-deps").innerHTML = `<label for="mit-sel">Departamento: </label><select id="mit-sel">${deps.map((d) => `<option value="${esc(d.id)}">${esc(d.nombre)}${d.prioridad ? "" : " (sin plan detallado)"}</option>`).join("")}</select>`;
  const RIES = [["agua", "💧 Agua"], ["alimentos", "🌾 Alimentos"], ["salud", "🩺 Salud"], ["calor", "🌡️ Calor"], ["energia", "⚡ Energía"]];
  function pintar(id) {
    const d = deps.find((x) => x.id === id) || deps[0];
    const cm = d.cenepred_muy_alto || {}, cuenta = Object.entries(cm).filter(([, v]) => v.distritos_muy_alto).map(([k, v]) => `<b>${v.distritos_muy_alto}</b> por ${esc(k)}`).join(" · ");
    const r17 = d.referencia_2017;
    $("#mit-dep").innerHTML = `
      <h3>${esc(d.nombre)}</h3>
      <p class="nota">${cuenta ? `Distritos en riesgo muy alto según CENEPRED: ${cuenta}.` : "Sin distritos en riesgo muy alto en los escenarios de CENEPRED."}${r17 && r17.damnificados ? ` En 2017: ${fmt(r17.damnificados)} damnificados y ${fmt(r17.afectados)} afectados (INDECI).` : ""}</p>
      <div class="mig-bloque"><h4>Peligros para 2027</h4><ul class="linea">${(d.peligros_2027 || []).map((p) => `<li>${chip(p.nivel_max)} <b>${esc(p.peligro)}</b>${p.meses_alto ? ` · ${esc(p.meses_alto)}` : ""}${p.cifra ? `<br><small>${esc(p.cifra)}</small>` : ""}${fte(p)}</li>`).join("") || "<li>Sin peligro alto identificado.</li>"}</ul></div>
      ${(d.ciudades || []).map((c) => `<div class="mig-bloque mit-ciudad"><h4>${esc(c.nombre)}</h4>
        ${c.riesgos ? `<div class="mit-ries">${RIES.filter(([k]) => c.riesgos[k]).map(([k, n]) => `<div><span>${n} ${chip(c.riesgos[k].nivel)}</span><p>${esc(c.riesgos[k].texto)}${fte(c.riesgos[k])}</p></div>`).join("")}</div>` : ""}
        ${(c.distritos_mas_afectados || []).length ? `<div class="tabla-caja"><table class="mit-tab"><caption>Distritos más afectados (CENEPRED × población; orden propio)</caption><tr><th>Distrito</th><th>Población 2020</th><th>Pobreza</th><th>Peligros en riesgo muy alto o alto</th></tr>${c.distritos_mas_afectados.map((x) => `<tr><td>${esc(x.nombre)}</td><td>${fmt(x.poblacion)}</td><td>${x.pobreza_pct != null ? x.pobreza_pct + " %" : "—"}</td><td>${(x.peligros || []).map((p) => `${chip(p.nivel)} ${esc(p.peligro)}`).join("<br>")}</td></tr>`).join("")}</table></div>` : ""}
        ${c.nota_distritos ? `<p class="nota">${esc(c.nota_distritos)}</p>` : ""}</div>`).join("")}
      <div class="mit-plazos">
        <div class="mig-bloque"><h4>Qué hacer en 2027</h4><ol class="linea">${(d.acciones_2027 || []).map(accion).join("") || "<li>Sin acciones específicas: ver las nacionales.</li>"}</ol></div>
        <div class="mig-bloque"><h4>De 2028 en adelante</h4><ol class="linea">${(d.acciones_2028_mas || []).map(accion).join("") || "<li>Sin acciones específicas: ver las nacionales.</li>"}</ol></div>
      </div>
      <p class="nota"><a href="impacto.html?riesgo=distrito&region=${encodeURIComponent(d.id)}#riesgo">Ver ${esc(d.nombre)} en el mapa de riesgo por distrito →</a></p>`;
    const u = new URL(location); u.searchParams.set("dep", d.id); history.replaceState(null, "", u);
  }
  const ini = new URLSearchParams(location.search).get("dep");
  const sel = $("#mit-sel");
  if (ini && deps.some((d) => d.id === ini)) sel.value = ini;
  sel.onchange = () => pintar(sel.value);
  pintar(sel.value);
  $("#mit-adv").innerHTML = `<b>Cómo leer este plan:</b> ${(D.meta.advertencias || []).map(esc).join(" ")} Estados: ${Object.entries(D.meta.estados || {}).map(([k, v]) => `<b>${esc(k)}</b>: ${esc(v)}`).join(" · ")}.`;
}
