// Asistente de preguntas: responde desde site/data/faq.json, sin servidor, sin LLM y sin enviar nada a terceros.
// La lógica (búsqueda y filtros contra jailbreak, inyección y abuso) está en asistente-motor.js y se prueba en tests/adversarial.mjs.
import { crearIndice, responder as motor, crearLimitador, esc, MAX_PREGUNTA } from "./asistente-motor.js";

const boton = document.createElement("button");
boton.className = "asis-boton"; boton.type = "button"; boton.textContent = "💬 Pregúntale a la página"; boton.setAttribute("aria-expanded", "false");
const panel = document.createElement("section");
panel.className = "asis-panel"; panel.hidden = true; panel.setAttribute("aria-label", "Asistente de preguntas sobre El Niño");
panel.innerHTML = `<header><b>Asistente sobre El Niño</b><button type="button" class="asis-cerrar" aria-label="Cerrar">✕</button></header>
  <div class="asis-msgs" aria-live="polite"></div>
  <div class="asis-sug"></div>
  <form class="asis-form"><input type="text" placeholder="Escribe tu pregunta…" aria-label="Tu pregunta" maxlength="${MAX_PREGUNTA}"><button type="submit">Enviar</button></form>
  <p class="asis-pie">Responde con lo que dice esta página y sus fuentes. No es un pronóstico oficial: para alertas, ENFEN, SENAMHI e INDECI.</p>`;
document.body.append(boton, panel);
const msgs = panel.querySelector(".asis-msgs"), sug = panel.querySelector(".asis-sug"), input = panel.querySelector("input");

let base = null, indice = [];
const permitir = crearLimitador();
async function cargar() {
  if (base) return;
  try { base = await fetch("data/faq.json").then((r) => { if (!r.ok) throw 0; return r.json(); }); }
  catch { base = { entradas: [] }; }
  indice = crearIndice(base);
}
function agregar(html, quien) { const d = document.createElement("div"); d.className = `asis-msg ${quien}`; d.innerHTML = html; msgs.append(d); msgs.scrollTop = msgs.scrollHeight; }
function responder(q) {
  q = String(q).slice(0, MAX_PREGUNTA);
  agregar(esc(q), "yo");
  const r = motor(indice, q, permitir);
  if (r.tipo === "vacia") return;
  agregar(r.html, "bot");
  mostrarSug(r.sugerencias);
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
