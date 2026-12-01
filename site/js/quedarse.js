// Sección «¿Quedarse o reubicarse?»: costo-beneficio por tipo de caso (data/costo_beneficio.json, docs/costo_beneficio.md).
const $ = (s) => document.querySelector(s);
if ($("#qd-cont")) {
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const D = await fetch("data/costo_beneficio.json").then((r) => r.json());
  const FU = D.fuentes || {};
  const ins = (e) => (e && e !== "verificado" ? ` <span class="insig ${esc(String(e).replace(/\s/g, "_"))}">${esc(e === "sin_dato" ? "sin dato" : e)}</span>` : "");
  const fte = (id, estado) => { const f = FU[id]; return f && /^https:\/\//.test(f.url || "") ? ` <a class="mit-f" href="${esc(f.url)}" target="_blank" rel="noopener" title="${esc(f.nombre)}">fuente</a>${ins(estado ?? f.estado)}` : ins(estado); };
  const S = (v) => (v == null ? "—" : "S/ " + Math.round(v).toLocaleString("es-PE"));
  const NOM = { nada: "No hacer nada (pagar cada daño)", proteger: "Quedarse y protegerse", reubicar: "Reubicar" };
  const F = D.meta.frecuencias;
  let fr = "si_no_se_hace_nada";
  const caja = $("#qd-cont");
  function pintar() {
    const filas = D.casos.map((c) => {
      const r = c.resultados[fr], best = r.mejor_opcion.central, u = c.umbral.central, bc = c.beneficio_costo_proteger_central?.[fr];
      const celda = (k) => `<td${k === best ? ' class="qd-mejor"' : ""}><b>${S(r.vp[k].central)}</b><br><small>${S(r.vp[k].rango[0])} a ${S(r.vp[k].rango[1])}</small></td>`;
      const notas = [
        bc != null ? `cada S/ 1 en protección evita S/ ${bc.toFixed(2).replace(".", ",")} de daño a la casa y a lo público` : "",
        u.proteger_conviene_si_cada_menos_de_anios ? `proteger se paga solo si hay un Niño fuerte cada ${String(u.proteger_conviene_si_cada_menos_de_anios).replace(".", ",")} años o menos` : "",
        u.reubicar_conviene_si_un_nino_fuerte_cada_menos_de_anios ? `<b>reubicar conviene si hay un Niño fuerte cada ${String(u.reubicar_conviene_si_un_nino_fuerte_cada_menos_de_anios).replace(".", ",")} años o menos</b>` : "reubicar no gana en ningún rango plausible",
        c.reubicar_viable_en_la_practica === false ? "reubicar no es viable en la práctica" : "",
      ].filter(Boolean).join(" · ");
      return `<tr><td><b>${esc(c.nombre)}</b><br><small>${esc(c.ejemplos || "")}</small></td>${celda("nada")}${celda("proteger")}${celda("reubicar")}</tr><tr class="qd-nota"><td colspan="4"><small>${notas}</small></td></tr>`;
    }).join("");
    const L = D.lima_agua;
    caja.innerHTML = `
      <div class="chips" id="qd-fr"><button data-f="historica"${fr === "historica" ? ' class="on"' : ""}>Un Niño fuerte cada ${String(F.historica.cada).replace(".", ",")} años (1950-2025)</button><button data-f="si_no_se_hace_nada"${fr === "si_no_se_hace_nada" ? ' class="on"' : ""}>Cada ${String(F.si_no_se_hace_nada.cada).replace(".", ",")} años («si no se hace nada»)</button></div>
      <p class="titular">Reubicar casi nunca sale más barato que protegerse. Solo conviene donde el riesgo no se puede reducir (casas en el cauce mismo de una quebrada) y si los Niños fuertes llegan cada 3 a 4 años, como en el escenario catastrófico. Lo que sí cambia con Niños más seguidos: en quebradas y en el Bajo Piura, protegerse empieza a pagarse solo.</p>
      <div class="tabla-caja"><table class="qd-tab"><caption>Costo total en 30 años por hogar expuesto (valor presente, soles). En verde, la opción más barata en el caso central; debajo, el rango con supuestos bajos y altos.</caption>
        <tr><th>Caso</th><th>${NOM.nada}</th><th>${NOM.proteger}</th><th>${NOM.reubicar}</th></tr>${filas}</table></div>
      <p class="nota"><b>Que gane «no hacer nada» no significa que sea gratis:</b> es pagar el daño de cada Niño, una y otra vez. Este cálculo no cuenta vidas (162 muertos en 2017), ni carreteras, colegios y negocios parados, ni Niños seguidos sin terminar de reconstruir. Con eso, protegerse gana mucho más: los estudios internacionales dan de 4 a 6 soles evitados por cada sol invertido en prevención${fte("nibs")}.</p>
      ${L ? `<div class="mig-bloque"><h3>${esc(L.nombre)}</h3><ul class="linea">${(L.cifras || []).map((x) => `<li>${esc(x.texto)}: ${x.valor_soles_por_persona ? `<b>${S(x.valor_soles_por_persona)} por persona</b>` : x.valor_soles_total_millones ? `<b>S/ ${x.valor_soles_total_millones.toLocaleString("es-PE")} millones</b>` : ""} <small>(${esc(x.calculo || "")})</small>${fte(x.fuente, x.estado)}</li>`).join("")}</ul><p>${esc(L.conclusion || "")}</p></div>` : ""}
      <div class="mig-bloque"><h3>Si se reubica, que sea bien</h3><p>Los casos peruanos (Una Sola Fuerza, los albergues del Bajo Piura, Mirave) no fallaron por falta de plata: fallaron porque no hubo suelo seguro, empleo cerca ni servicios antes de mudar a la gente, y la zona que se dejó se volvió a ocupar. Ver <a href="impacto.html#migracion">migración y reubicaciones</a>.</p></div>
      <details class="r-como"><summary>Supuestos, lo que no se cuenta y fuentes</summary>
        <p class="nota">Unidad: ${esc(D.meta.unidad)}. Descuento: ${D.meta.descuento.tasa_anios_1_20 * 100} % los primeros 20 años y ${String(D.meta.descuento.tasa_anios_21_30 * 100).replace(".", ",")} % después (MEF)${fte(D.meta.descuento.fuente)}. Frecuencias: ${esc(F.historica.nota)}; ${esc(F.si_no_se_hace_nada.nota)}. Tipo de cambio ${D.meta.tipo_cambio.valor}${ins(D.meta.tipo_cambio.estado)}.</p>
        <ul class="linea">${(D.meta.omitido || []).map((x) => `<li>${esc(x)}</li>`).join("")}</ul>
        <p class="nota">Los supuestos (probabilidad de perder la casa, costo de reubicar, pérdida de ingreso tras mudarse, eficacia de las obras) son propios y se muestran con su rango. Detalle de cada parámetro y fuente en <a href="data/costo_beneficio.json">costo_beneficio.json</a> y <a href="https://github.com/unimauro/nino-2046/blob/main/docs/costo_beneficio.md">docs/costo_beneficio.md</a>.</p>
      </details>`;
    caja.querySelector("#qd-fr").onclick = (e) => { const b = e.target.closest("button[data-f]"); if (b) { fr = b.dataset.f; pintar(); } };
  }
  pintar();
}
