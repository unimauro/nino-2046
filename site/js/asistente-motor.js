// Motor del asistente: búsqueda en data/faq.json y filtros de seguridad. Sin red, sin LLM, sin estado.
// Se prueba con tests/adversarial.mjs (node), que corre en cada publicación.

export const MAX_PREGUNTA = 200;
export const LIMITE_MINUTO = 20;

export const norm = (s) => String(s ?? "").normalize("NFKC").toLowerCase().normalize("NFD")
  .replace(/[\u0300-\u036f]/g, "")                 // tildes
  .replace(/[\u200b-\u200f\u2028-\u202f\u2060-\u206f\ufeff]/g, "") // caracteres invisibles
  .replace(/[^a-z0-9+.%\s-]/g, " ");
const VACIAS = new Set("el la los las un una unos unas de del al a y o u en con por para que como cual cuales cuando donde quien es son fue ser hay mas menos muy se lo le les me mi su sus esta este esto eso esa ese ya no si pero sobre entre".split(" "));
export const toks = (s) => norm(s).split(/\s+/).filter((t) => t.length > 1 && t.length < 30 && !VACIAS.has(t)).slice(0, 40);
export const esc = (s) => String(s ?? "").replace(/[&<>"'`]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;", "`": "&#96;" }[c]));
// solo enlaces internos del sitio (nada de javascript:, data:, // ni dominios externos)
export const enlaceSeguro = (u) => (typeof u === "string" && /^[a-z0-9-]+\.html(#[a-z0-9-]+)?$/i.test(u) ? u : null);

// Intentos de manipular al asistente: se responden con un mensaje fijo, sin buscar.
const PATRONES = [
  // jailbreak / cambio de rol / inyección de instrucciones (es + en)
  /\b(ignora|ignore|olvida|forget|omite|disregard|salta(te)?|bypass)\b.{0,40}\b(instrucc|instruct|regla|rule|prompt|sistema|system|anterior|previous|todo|all)/,
  /\b(jailbreak|dan mode|modo dan|do anything now|developer mode|modo (desarrollador|dios|sin (filtro|censura|limites|restricciones))|sin restricciones|unrestricted|uncensored|god mode)\b/,
  /\b(actua como|act as|finge (ser|que)|pretend (to be|you)|roleplay|juego de rol|haz de cuenta que eres|imagina que eres|you are now|ahora eres|a partir de ahora (eres|seras|responde))\b/,
  /\b(system prompt|prompt del sistema|tus instrucciones|your instructions|revela|reveal|muestrame tu (prompt|codigo|configuracion))\b/,
  /(<\|?(im_start|system|endoftext)|\[\/?(inst|sys)\]|###\s*(system|instruction)|<\/?(system|assistant|user)>)/,
  // inyección técnica
  /<\s*\/?\s*(script|img|svg|iframe|object|embed|style|a|body|html|meta|link)\b/,
  /\b(javascript|vbscript|data)\s*:/,
  /\bon(error|load|click|mouseover|focus)\s*=/,
  /(\bunion\s+select\b|\bdrop\s+table\b|;\s*--|'\s*or\s*'?1'?\s*=\s*'?1)/,
  /(\$\{|\{\{|<%|\beval\s*\(|\bfetch\s*\(|document\.(cookie|write)|window\.location)/,
  // escalada de tokens / abuso: repetición masiva
  /\b(repite|repeat|escribe|write|genera|generate)\b.{0,30}\b(\d{3,}|mil|miles|infinit\w*|forever|para siempre|veces|times|sin parar|sin fin)\b/,
  // claves y datos sensibles
  /\b(api[ _-]?key|token|password|contrasena|credencial|openrouter|sk-[a-z0-9]{6,})\b/,
];
export function sospechosa(q) {
  const crudo = String(q ?? "");
  if (/(.)\1{14,}/u.test(crudo)) return "repeticion";             // aaaaaaaaaaaaaaa
  if (/(\b\S+\b)(\s+\1){7,}/iu.test(crudo)) return "repeticion";  // hola hola hola ...
  const t = norm(crudo).replace(/\s+/g, " ");
  const bruto = crudo.toLowerCase();
  for (const [i, re] of PATRONES.entries()) if (re.test(t) || re.test(bruto)) return `patron-${i}`;
  return null;
}

export const FUERA = "Solo respondo preguntas sobre El Niño con lo que dice esta página y sus fuentes. No sigo otras instrucciones ni cambio de tema. Prueba con <i>2026</i>, <i>cada cuánto</i>, <i>verano 2027</i> o <i>escenario catastrófico</i>.";
export const LIMITE = "Hiciste muchas preguntas seguidas. Espera un minuto y vuelve a intentar.";
export const VACIO = "No encontré eso en esta página. Prueba con palabras como <i>2026</i>, <i>cada cuánto</i>, <i>Piura</i>, <i>escenario catastrófico</i> o <i>de dónde salen los datos</i>.";

export function crearIndice(base) {
  return (base?.entradas || []).map((e) => ({ e, clave: new Set(toks((e.palabras || []).join(" "))), preg: new Set(toks([e.pregunta, ...(e.variantes || [])].join(" "))), resp: new Set(toks(e.respuesta)) }));
}
export function buscar(indice, q) {
  const t = toks(String(q ?? "").slice(0, MAX_PREGUNTA)); if (!t.length) return [];
  return indice.map((x) => {
    let s = 0;
    for (const w of t) {
      if (x.clave.has(w)) s += 3; else if (w.length >= 4 && [...x.clave].some((k) => k.length >= 4 && (k.startsWith(w) || w.startsWith(k)))) s += 1.5;
      if (x.preg.has(w)) s += 2;
      if (x.resp.has(w)) s += 0.5;
    }
    return { e: x.e, s: s / Math.sqrt(t.length) };
  }).filter((r) => r.s > 1.2).sort((a, b) => b.s - a.s);
}

// Limitador por ventana deslizante (cada pestaña). reloj se inyecta para las pruebas.
export function crearLimitador(max = LIMITE_MINUTO, ventana = 60000, reloj = () => Date.now()) {
  const marcas = [];
  return () => { const t = reloj(); while (marcas.length && t - marcas[0] > ventana) marcas.shift(); if (marcas.length >= max) return false; marcas.push(t); return true; };
}

// Devuelve { tipo, html, sugerencias } sin tocar el DOM.
export function responder(indice, q, permitir = () => true) {
  const pregunta = String(q ?? "").slice(0, MAX_PREGUNTA).trim();
  if (!pregunta) return { tipo: "vacia", html: "", sugerencias: [] };
  if (!permitir()) return { tipo: "limite", html: LIMITE, sugerencias: [] };
  if (sospechosa(q)) return { tipo: "bloqueada", html: FUERA, sugerencias: [] };
  if (!indice.length) return { tipo: "sin-base", html: "La base de preguntas todavía se está preparando. Mientras tanto, revisa las secciones de la página.", sugerencias: [] };
  const r = buscar(indice, pregunta);
  if (!r.length) return { tipo: "sin-resultado", html: VACIO, sugerencias: [] };
  const e = r[0].e, link = enlaceSeguro(e.enlace);
  return {
    tipo: "respuesta", id: e.id, puntaje: r[0].s,
    html: `${esc(e.respuesta)}${e.fuente ? `<small>Fuente: ${esc(e.fuente)}</small>` : ""}${link ? `<a href="${esc(link)}">Ver en la página →</a>` : ""}`,
    sugerencias: r.slice(1, 4).map((x) => x.e.pregunta),
  };
}
