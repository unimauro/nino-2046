// Botón «Escuchar» en la barra superior (izquierda): narración de cada página con voz, sin mover el contenido.
// Audios: site/audio/<pagina>.mp3 (etl/narrar.py). Duraciones: site/audio/audios.json.
const pagina = (location.pathname.split("/").pop() || "index.html").replace(".html", "") || "index";
const arriba = document.querySelector(".arriba");
if (arriba) {
  const durs = await fetch("audio/audios.json").then((r) => r.json()).catch(() => ({}));
  if (durs[pagina]) {
    const mmss = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
    const b = document.createElement("button");
    b.type = "button"; b.className = "escuchar"; b.setAttribute("aria-label", "Escuchar el resumen de esta página");
    b.innerHTML = `<span class="ic" aria-hidden="true">▶</span><span class="tx">Escuchar</span><span class="t">${mmss(durs[pagina])}</span>`;
    const barra = document.createElement("div"); barra.className = "escuchar-prog"; barra.setAttribute("aria-hidden", "true");
    arriba.prepend(b); document.querySelector(".barra").append(barra);
    let a = null;
    const pintar = () => {
      const on = a && !a.paused;
      b.classList.toggle("on", !!on);
      b.querySelector(".ic").textContent = on ? "❚❚" : "▶";
      b.querySelector(".tx").textContent = on ? "Pausa" : a && a.currentTime > 0 && !a.ended ? "Seguir" : "Escuchar";
      b.querySelector(".t").textContent = a && a.currentTime > 0 && !a.ended ? `${mmss(a.currentTime)} / ${mmss(a.duration || durs[pagina])}` : mmss(durs[pagina]);
      barra.style.transform = `scaleX(${a && a.duration && !a.ended ? a.currentTime / a.duration : 0})`;
    };
    b.onclick = () => {
      if (!a) { a = new Audio(`audio/${pagina}.mp3`); a.preload = "auto"; ["play", "pause", "timeupdate", "ended"].forEach((e) => a.addEventListener(e, pintar)); }
      a.paused ? a.play() : a.pause();
    };
  }
}
