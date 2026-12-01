// Página "Impacto en el Perú": producción, educación, empleo e ingreso. Datos: site/data/impacto_socio.json.
const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const num = (v) => (v == null ? "s/d" : typeof v === "number" ? v.toLocaleString("es-PE") : esc(v));
const insignia = (e) => `<span class="insig ${esc(e)}">${esc(e === "sin_dato" ? "sin dato" : e)}</span>`;
const ICONO = { productivo: "Producción", educacion: "Educación", empleo: "Empleo", ingreso: "PBI e ingreso" };

let datos = null, actual = null;
try {
  datos = await fetch("data/impacto_socio.json").then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); });
} catch {
  $("#imp-cont").innerHTML = `<p class="ver bajo">Esta página está en preparación: se están reuniendo y verificando las cifras de impacto en la producción, la educación, el empleo y el ingreso. Mientras tanto, el impacto económico por escenario está en <a href="index.html#catastrofe">la simulación catastrófica</a>.</p>`;
}

function mostrar(id) {
  actual = id;
  const d = datos.dimensiones.find((x) => x.id === id);
  document.querySelectorAll("#imp-dim button").forEach((b) => b.classList.toggle("on", b.dataset.id === id));
  const filas = (d.indicadores || []).map((i) => `<tr><td>${esc(i.evento)}</td><td>${esc(i.indicador)}${i.nota ? `<br><small>${esc(i.nota)}</small>` : ""}</td><td class="n">${num(i.valor)} ${esc(i.unidad || "")}</td><td>${insignia(i.estado)}</td><td>${i.url ? `<a href="${esc(i.url)}" target="_blank" rel="noopener">${esc(i.fuente)}</a>` : esc(i.fuente)}</td></tr>`).join("");
  const elas = (d.elasticidades || []).map((e) => typeof e === "string" ? `<li>${esc(e)}</li>`
    : `<li><b>${esc(e.nombre || e.descripcion || "")}</b>${e.valor != null ? `: ${num(e.valor)} ${esc(e.unidad || "")}` : ""} ${insignia(e.estado)}${e.nota ? ` — ${esc(e.nota)}` : ""}${e.url ? ` <a href="${esc(e.url)}" target="_blank" rel="noopener">${esc(e.fuente || "fuente")}</a>` : e.fuente ? ` (${esc(e.fuente)})` : ""}</li>`).join("");
  $("#imp-cont").innerHTML = `
    <h3>${esc(d.titulo || ICONO[id] || id)}</h3>
    ${(d.frases || []).length ? `<ul class="frases">${d.frases.map((f) => `<li>${esc(f)}</li>`).join("")}</ul>` : ""}
    <div class="tabla-caja"><table class="tabla-imp"><tr><th>Evento</th><th>Indicador</th><th>Valor</th><th>Estado</th><th>Fuente</th></tr>${filas}</table></div>
    ${elas ? `<p class="nota"><b>Para proyectar por escenario:</b></p><ul class="nota">${elas}</ul>` : ""}`;
}
if (datos) {
  $("#imp-dim").innerHTML = datos.dimensiones.map((d) => `<button data-id="${esc(d.id)}">${esc(ICONO[d.id] || d.titulo || d.id)}</button>`).join("");
  $("#imp-dim").onclick = (e) => { const id = e.target.dataset?.id; if (id) mostrar(id); };
  mostrar(datos.dimensiones[0].id);
  const adv = datos.meta?.advertencias || [];
  if (adv.length) $("#imp-esc-socio").innerHTML = `<p class="nota"><b>Cómo leer estas cifras:</b></p><ul class="nota">${adv.map((a) => `<li>${esc(a)}</li>`).join("")}</ul><p class="nota">Detalle de fuentes y vacíos: <a href="https://github.com/unimauro/nino-2046/blob/main/docs/impacto_socio.md">docs/impacto_socio.md</a>.</p>`;
}
