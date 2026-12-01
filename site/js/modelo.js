// Oscilador de recarga estocástico (Jin 1997), calibrado en etl/calibrar.py.
// Mismo modelo y misma regla de eventos que el ETL en Python.

export const CATS = ["debil", "moderado", "fuerte", "muy_fuerte"];
export const UMBRAL = { debil: 0.5, moderado: 1.0, fuerte: 1.5, muy_fuerte: 2.0 };
export const NOMBRE = {
  debil: "Débil", moderado: "Moderado", fuerte: "Fuerte", muy_fuerte: "Muy fuerte",
  extraordinario: "Extraordinario",
};
export const NIVEL = { debil: 0, moderado: 1, fuerte: 2, muy_fuerte: 3, extraordinario: 3 };

export function crearRng(semilla) {
  let a = semilla >>> 0;
  const u = () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  let guardado = null;
  const normal = () => {
    if (guardado !== null) { const v = guardado; guardado = null; return v; }
    let x, y, r2;
    do { x = 2 * u() - 1; y = 2 * u() - 1; r2 = x * x + y * y; } while (r2 >= 1 || r2 === 0);
    const f = Math.sqrt((-2 * Math.log(r2)) / r2);
    guardado = y * f;
    return x * f;
  };
  return { u, normal };
}

// p: {a,c,w,r,d,s,b}; k: multiplicador del forzamiento (1 = clima histórico).
// k puede ser un número o una función del mes simulado (escenarios que cambian con el tiempo).
export function simular(p, k, meses, mes0, T0, h0, rng, sub = 4) {
  const out = new Float32Array(meses);
  const dt = 1 / sub, raiz = Math.sqrt(dt), kf = typeof k === "function" ? k : () => k;
  let T = T0, h = h0;
  for (let m = 0; m < meses; m++) {
    const s = p.s * kf(m);
    const mes = (mes0 + m) % 12;
    const g = p.a + p.c * Math.cos((2 * Math.PI * (mes - 11)) / 12);
    for (let i = 0; i < sub; i++) {
      const dT = (g * T + p.w * h - p.d * T * T * T) * dt + s * (1 + p.b * Math.max(T, 0)) * rng.normal() * raiz;
      const dh = (-p.w * T - p.r * h) * dt;
      T += dT; h += dh;
    }
    out[m] = T;
  }
  return out;
}

export function media3(x) {
  const y = new Float32Array(x.length);
  y[0] = x[0]; y[x.length - 1] = x[x.length - 1];
  for (let i = 1; i < x.length - 1; i++) y[i] = (x[i - 1] + x[i] + x[i + 1]) / 3;
  return y;
}

export function categoria(pico) {
  return pico >= 2 ? "muy_fuerte" : pico >= 1.5 ? "fuerte" : pico >= 1 ? "moderado" : "debil";
}

// x: media trimestral; t0: año decimal del primer mes. Regla: >= 0.5 °C durante >= 5 meses.
export function eventos(x, t0, minMeses = 5) {
  const ev = [];
  let i = 0;
  const n = x.length;
  while (i < n) {
    if (x[i] >= 0.5) {
      let j = i, k = i;
      while (j + 1 < n && x[j + 1] >= 0.5) { j++; if (x[j] > x[k]) k = j; }
      if (j - i + 1 >= minMeses || i === 0) {
        ev.push({ inicio: t0 + i / 12, fin: t0 + (j + 1) / 12, pico_t: t0 + k / 12, pico: x[k], cat: categoria(x[k]), abierto: i === 0 });
      }
      i = j + 1;
    } else i++;
  }
  return ev;
}

export function mediana(v) {
  if (!v.length) return NaN;
  const s = [...v].sort((a, b) => a - b), m = s.length >> 1;
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
}

// Escenario "si la tendencia sigue": la variabilidad parte de la actual (+9 % sobre la calibración)
// y crece con la pendiente de la desviación estándar en ventanas de 30 años desde 1945, multiplicada
// por `factor` (1 = ritmo observado, 2 = acelerado). Devuelve k(m) para simular().
export function tendencia(obs, mod, t0, factor = 1) {
  const pts = obs.sd30.filter(([a]) => a >= 1945), n = pts.length;
  const mx = pts.reduce((s, p) => s + p[0], 0) / n, my = pts.reduce((s, p) => s + p[1], 0) / n;
  const pend = pts.reduce((s, p) => s + (p[0] - mx) * (p[1] - my), 0) / pts.reduce((s, p) => s + (p[0] - mx) ** 2, 0);
  const sd0 = mod.modelo_100k_anios.sd, sdEn = (a) => my + pend * (a - mx);
  const rEn = (a) => 1.09 + (factor * pend * Math.max(0, a - 2027)) / sd0;
  const kEn = (a) => Math.max(0.5, 1 + (rEn(a) - 1) / 0.65);
  const f = (m) => kEn(t0 + m / 12);
  Object.assign(f, { id: factor === 1 ? "tend" : `tend${factor}`, kEn, sdEn, rEn, pend, sd0 });
  return f;
}
