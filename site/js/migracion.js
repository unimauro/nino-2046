// Sección «¿Habrá que planificar ciudades nuevas?»: migración climática, reasentamiento y el agua de Lima.
// Datos: data/migracion.json (docs/migracion.md). Cada cifra con su fuente y estado.
const $ = (s) => document.querySelector(s);
if ($("#mig-cont")) {
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const D = await fetch("data/migracion.json").then((r) => r.json());
  const ins = (e) => (e && e !== "verificado" ? ` <span class="insig ${esc(e)}">${esc(e === "sin_dato" ? "sin dato" : e)}</span>` : "");
  const fte = (x) => (x.url ? ` <a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(x.fuente || "fuente")}</a>` : x.fuente ? ` <small>(${esc(x.fuente)})</small>` : "") + ins(x.estado);
  const usar = (x) => x.estado !== "no_usar" && !/no usar/i.test((x.nota || "") + (x.resultado || ""));
  const L = D.lima_agua || {};
  $("#mig-cont").innerHTML = `
    <div class="mig-bloque"><h3>Lo que dicen las proyecciones</h3><ul class="linea">${D.cifras.filter(usar).map((c) => `<li>${esc(c.texto)}${fte(c)}</li>`).join("")}</ul></div>
    <div class="mig-bloque lima"><p class="escala-pre">Me preguntan</p><h3>${esc(L.pregunta || "¿Lima se quedará sin agua?")}</h3><p class="titular">${esc(L.respuesta_corta || "")}</p>
      <ul class="linea">${(L.cifras || []).filter(usar).map((c) => `<li>${esc(c.texto)}${fte(c)}</li>`).join("")}</ul></div>
    <div class="mig-bloque"><h3>Lo que ya pasó en el Perú: reubicaciones</h3><div class="mig-casos">${D.casos.filter(usar).map((c) => `<article><h4>${esc(c.lugar)} <small>${esc(c.anio || "")}</small></h4><p>${esc(c.que_paso)}</p>${c.familias ? `<p><b>${Number(c.familias).toLocaleString("es-PE")}</b> familias</p>` : ""}<p class="mig-res"><b>Resultado:</b> ${esc(c.resultado)}</p><p class="nota">${fte(c)}</p></article>`).join("")}</div></div>
    <div class="mig-bloque"><h3>Qué habría que planificar</h3><ol class="linea">${D.que_planificar.filter(usar).map((q) => `<li><b>${esc(q.accion)}</b> ${esc(q.por_que || "")}${fte(q)}</li>`).join("")}</ol></div>
    <details class="r-como"><summary>Marco legal y lecciones internacionales</summary>
      <ul class="linea">${D.marco_legal.map((m) => `<li><b>${esc(m.norma)}</b>: ${esc(m.que_dice)}${fte(m)}</li>`).join("")}</ul>
      <ul class="linea">${D.lecciones.map((l) => `<li>${esc(l.texto)}${fte(l)}</li>`).join("")}</ul></details>
    ${(D.meta.advertencias || []).length ? `<p class="nota"><b>Cómo leer estas cifras:</b> ${D.meta.advertencias.map(esc).join(" ")}</p>` : ""}`;
}
