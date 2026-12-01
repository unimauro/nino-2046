// Asistente de preguntas: responde desde site/data/faq.json, sin servidor y sin enviar nada a terceros.
const norm = (s) => String(s || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9+.%\s-]/g, " ");
const VACIAS = new Set("el la los las un una unos unas de del al a y o u en con por para que como cual cuales cuando donde quien es son fue ser hay mas menos muy se lo le les me mi su sus esta este esto eso esa ese ya no si pero sobre entre".split(" "));
const toks = (s) => norm(s).split(/\s+/).filter((t) => t.length > 1 && !VACIAS.has(t));
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

const boton = document.createElement("button");
boton.className = "asis-boton"; boton.type = "button"; boton.textContent = "💬 Pregúntale a la página"; boton.setAttribute("aria-expanded", "false");
const panel = document.createElement("section");
panel.className = "asis-panel"; panel.hidden = true; panel.setAttribute("aria-label", "Asistente de preguntas sobre El Niño");
panel.innerHTML = `<header><b>Asistente sobre El Niño</b><button type="button" class="asis-cerrar" aria-label="Cerrar">✕</button></header>
  <div class="asis-msgs" aria-live="polite"></div>
  <div class="asis-sug"></div>
  <form class="asis-form"><input type="text" placeholder="Escribe tu pregunta…" aria-label="Tu pregunta" maxlength="200"><button type="submit">Enviar</button></form>
  <p class="asis-pie">Responde con lo que dice esta página y sus fuentes. No es un pronóstico oficial: para alertas, ENFEN, SENAMHI e INDECI.</p>`;
document.body.append(boton, panel);
const msgs = panel.querySelector(".asis-msgs"), sug = panel.querySelector(".asis-sug"), input = panel.querySelector("input");

let base = null, indice = [];
async function cargar() {
  if (base) return;
  try { base = await fetch("data/faq.json").then((r) => { if (!r.ok) throw 0; return r.json(); }); }
  catch { base = { entradas: [] }; }
  indice = base.entradas.map((e) => ({ e, clave: new Set(toks((e.palabras || []).join(" "))), preg: new Set(toks([e.pregunta, ...(e.variantes || [])].join(" "))), resp: new Set(toks(e.respuesta)) }));
}
function buscar(q) {
  const t = toks(q); if (!t.length) return [];
  return indice.map((x) => {
    let s = 0;
    for (const w of t) {
      if (x.clave.has(w)) s += 3; else if ([...x.clave].some((k) => k.startsWith(w) || w.startsWith(k))) s += 1.5;
      if (x.preg.has(w)) s += 2;
      if (x.resp.has(w)) s += 0.5;
    }
    return { e: x.e, s: s / Math.sqrt(t.length) };
  }).filter((r) => r.s > 1.2).sort((a, b) => b.s - a.s);
}
function agregar(html, quien) { const d = document.createElement("div"); d.className = `asis-msg ${quien}`; d.innerHTML = html; msgs.append(d); msgs.scrollTop = msgs.scrollHeight; }
function responder(q) {
  agregar(esc(q), "yo");
  const r = buscar(q);
  if (!base.entradas.length) { agregar("La base de preguntas todavía se está preparando. Mientras tanto, revisa las secciones de la página.", "bot"); return; }
  if (!r.length) { agregar("No encontré eso en esta página. Prueba con palabras como <i>2026</i>, <i>cada cuánto</i>, <i>Piura</i>, <i>escenario catastrófico</i> o <i>de dónde salen los datos</i>.", "bot"); return; }
  const e = r[0].e;
  agregar(`${esc(e.respuesta)}${e.fuente ? `<small>Fuente: ${esc(e.fuente)}</small>` : ""}${e.enlace ? `<a href="${esc(e.enlace)}">Ver en la página →</a>` : ""}`, "bot");
  mostrarSug(r.slice(1, 4).map((x) => x.e.pregunta));
}
function mostrarSug(lista) {
  sug.innerHTML = lista.map((p) => `<button type="button">${esc(p)}</button>`).join("");
}
sug.onclick = (ev) => { const b = ev.target.closest("button"); if (b) responder(b.textContent); };
panel.querySelector("form").onsubmit = (ev) => { ev.preventDefault(); const q = input.value.trim(); if (q) { input.value = ""; responder(q); } };
async function abrir(si) {
  panel.hidden = !si; boton.setAttribute("aria-expanded", String(si));
  if (si) {
    await cargar();
    if (!msgs.children.length) {
      agregar("Hola. Pregúntame sobre El Niño 2026-27, cada cuánto vuelve, los escenarios simulados o el impacto en el Perú.", "bot");
      mostrarSug(base.entradas.slice(0, 4).map((e) => e.pregunta));
    }
    input.focus();
  }
}
boton.onclick = () => abrir(panel.hidden);
panel.querySelector(".asis-cerrar").onclick = () => { abrir(false); boton.focus(); };
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !panel.hidden) { abrir(false); boton.focus(); } });
