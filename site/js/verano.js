// Verano 2027 en la costa del Perú: temperatura real del mar (Niño 1+2), estimada por análogos. Datos: data/verano.json (etl/verano.py).
const $ = (s) => document.querySelector(s);
if ($("#c-verano")) {
  const V = await fetch("data/verano.json").then((r) => r.json());
  const M = V.meta, F = V.futuro, U = M.umbral;
  const f1 = (v) => v.toLocaleString("es-PE", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const FUENTE = "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif";
  const COL = { "1982-83": "#a78bfa", "1997-98": "#f0abfc", "2016-17": "#93a7b8" };
  const marzo = F.find((f) => f.mes.endsWith("-03")), enero = F.find((f) => f.mes.endsWith("-01")), feb = F.find((f) => f.mes.endsWith("-02"));
  const [u0, u1] = M.meses_sobre_umbral_jun_jun["2026-27"];
  const inv = M.invierno_2026, nov = M.noviembre_2026;

  const t = (k, v, d, c) => `<div class="tarjeta" style="--c:${c}"><div class="k">${k}</div><div class="v">${v}</div><div class="d">${d}</div></div>`;
  $("#verano-stats").innerHTML =
    t("Casi no hubo invierno", `${f1(inv.n12)} <small>°C</small>`, `en ${inv.mes}, el mes más frío de 2026; lo normal es ${f1(inv.normal_mes)} °C. Más caliente que un enero normal (${f1(inv.normal_enero)} °C)`, "#fb923c") +
    t("Noviembre 2026", `${f1(nov.n12)} <small>°C</small>`, `+${f1(nov.anom)} °C sobre lo normal (promedio de ${nov.semanas} semanas, provisional)`, "#ef4444") +
    t("Enero-febrero 2027", `${f1(Math.min(enero.rapido, feb.rapido))}–${f1(Math.max(enero.extra, feb.extra))} <small>°C</small>`, `lo normal es ${f1(enero.normal)}–${f1(feb.normal)} °C; en 2017 fue 25.6 y 27.2`, "#ef4444") +
    t("Marzo 2027", `${f1(marzo.rapido)}–${f1(marzo.extra)} <small>°C</small>`, `el récord medido es ${f1(M.record.n12)} °C (marzo de ${M.record.mes[0]})`, "#f0abfc") +
    t(`Meses con el mar a ${U} °C o más`, `${u0}–${u1}`, `entre junio y junio. En 2017 fueron ${M.meses_sobre_umbral_jun_jun["2016-17"]}; en 1997-98, ${M.meses_sobre_umbral_jun_jun["1997-98"]}`, "#f0abfc");

  const filas = F.map((f) => `<tr><td>${f.nombre}</td><td>${f1(f.normal)} °C</td><td>${f1(f.rapido)} °C</td><td>${f1(f.extra)} °C</td></tr>`).join("");
  $("#t-verano").innerHTML = `<caption>Temperatura real del mar frente a la costa norte (región Niño 1+2), estimada por análogos</caption><tr><th>Mes</th><th>Normal</th><th>Si se apaga rápido (como 2016 y 2024)</th><th>Si sigue como 1983 y 1998</th></tr>${filas}`;

  const c = $("#c-verano"), ctx = c.getContext("2d");
  let W = 0, H = 0;
  const serie2026 = [...V.obs_2026, null, null, null, null, null, null, null]; // jun..nov medido
  const normal = [23.18, 21.83, 20.86, 20.58, 20.87, 21.62, ...F.map((f) => f.normal)];
  function pintar() {
    const dpr = Math.min(devicePixelRatio || 1, 2.5);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
    const ml = 34, mr = 10, mt = 26, mb = 24, y0 = 19, y1 = 31, n = V.eje.length;
    const X = (i) => ml + (i / (n - 1)) * (W - ml - mr), Y = (v) => mt + ((y1 - v) / (y1 - y0)) * (H - mt - mb);
    const txt = (s, x, y, col = "#93a7b8", tam = 11, al = "left", peso = 400) => { ctx.font = `${peso} ${tam}px ${FUENTE}`; ctx.fillStyle = col; ctx.textAlign = al; ctx.fillText(s, x, y); };
    for (let v = 20; v <= 30; v += 2) { ctx.strokeStyle = "#1c3549"; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(ml, Y(v)); ctx.lineTo(W - mr, Y(v)); ctx.stroke(); txt(`${v}°`, ml - 5, Y(v) + 4, "#93a7b8", 10.5, "right"); }
    V.eje.forEach((m, i) => txt(m, X(i), H - 7, "#93a7b8", 10.5, "center"));
    // umbral de lluvias
    ctx.setLineDash([6, 4]); ctx.strokeStyle = "#fbbf24"; ctx.lineWidth = 1.4; ctx.beginPath(); ctx.moveTo(ml, Y(U)); ctx.lineTo(W - mr, Y(U)); ctx.stroke();
    ctx.setLineDash([2, 4]); ctx.strokeStyle = "#5d7a92"; ctx.beginPath(); normal.forEach((v, i) => (i ? ctx.lineTo(X(i), Y(v)) : ctx.moveTo(X(i), Y(v)))); ctx.stroke(); ctx.setLineDash([]);
    txt(`${U} °C: lluvias intensas en la costa norte`, ml + 6, Y(U) - 5, "#fbbf24", 10.5, "left", 600);
    txt("normal", X(2), Y(normal[2]) + 14, "#5d7a92", 10.5, "center");
    // análogos
    for (const [et, s] of Object.entries(V.historia)) {
      ctx.strokeStyle = COL[et]; ctx.lineWidth = 1.6; ctx.globalAlpha = 0.85; ctx.beginPath(); s.forEach((v, i) => (i ? ctx.lineTo(X(i), Y(v)) : ctx.moveTo(X(i), Y(v)))); ctx.stroke(); ctx.globalAlpha = 1;
    }
    // banda 2027: de «se apaga rápido» a «como los extraordinarios»
    const i0 = 5, bajo = [V.obs_2026[5], ...F.map((f) => Math.min(f.rapido, f.extra))], alto = [V.obs_2026[5], ...F.map((f) => Math.max(f.rapido, f.extra))];
    ctx.fillStyle = "rgba(239,68,68,0.28)"; ctx.beginPath();
    alto.forEach((v, j) => (j ? ctx.lineTo(X(i0 + j), Y(v)) : ctx.moveTo(X(i0 + j), Y(v))));
    for (let j = bajo.length - 1; j >= 0; j--) ctx.lineTo(X(i0 + j), Y(bajo[j]));
    ctx.fill();
    for (const [arr, col] of [[bajo, "#fca5a5"], [alto, "#ef4444"]]) { ctx.setLineDash([5, 4]); ctx.strokeStyle = col; ctx.lineWidth = 2; ctx.beginPath(); arr.forEach((v, j) => (j ? ctx.lineTo(X(i0 + j), Y(v)) : ctx.moveTo(X(i0 + j), Y(v)))); ctx.stroke(); }
    ctx.setLineDash([]);
    ctx.strokeStyle = "#fb923c"; ctx.lineWidth = 3; ctx.beginPath(); serie2026.forEach((v, i) => { if (v != null) (i ? ctx.lineTo(X(i), Y(v)) : ctx.moveTo(X(i), Y(v))); }); ctx.stroke();
    ctx.fillStyle = "#fb923c"; ctx.beginPath(); ctx.arc(X(5), Y(V.obs_2026[5]), 4, 0, 7); ctx.fill();
    txt("unimauro.github.io", W - mr, H - 30, "#93a7b8", 9.5, "right");
    // leyenda
    let x = ml + 2;
    for (const [s, col] of [["2026 medido", "#fb923c"], ["2027 estimado", "#ef4444"], ...Object.keys(V.historia).map((k) => [k, COL[k]])]) { txt(s, x, 14, col, 11, "left", 700); ctx.font = `700 11px ${FUENTE}`; x += ctx.measureText(s).width + 14; }
  }
  new ResizeObserver(() => { const r = c.parentElement.getBoundingClientRect(), dpr = Math.min(devicePixelRatio || 1, 2.5); W = r.width; H = r.height; c.width = Math.round(W * dpr); c.height = Math.round(H * dpr); pintar(); }).observe(c.parentElement);
}
