/* Portada pública (index.html): relato "foto a foto" que cambia al bajar (scrollytelling) y aparición suave de secciones.
   Datos: assets/js/evolucion.js (variable EVOLUCION). No usa librerías: IntersectionObserver del navegador.

   Cómo funciona el relato:
     - A la izquierda (arriba en el celular) una foto fija (position: sticky) con todas las imágenes apiladas; solo la
       del paso activo es visible (clase "on", transición de opacidad en landing.css).
     - A la derecha, un paso por foto. Cuando un paso cruza la mitad de la pantalla, pasa a ser el activo.
     - Debajo de la foto, una línea de tiempo con un punto por foto, ubicado según su FECHA (posición sobre una escala
       común: así se ven también los meses sin fotos entre un cuadro y otro). Clic en un punto o en la tira de miniaturas
       de la portada: lleva a ese paso.
   Accesibilidad: con "reducir movimiento" activado en el sistema no hay transiciones (landing.css); el contenido se lee
   igual. Toda la información está en el texto de cada paso: la animación acompaña, no esconde nada. */
(function () {
  var html = document.documentElement;
  html.classList.add("anim");   /* las animaciones de aparición (.aparece) solo se activan si este script corre */

  /* Altura real del encabezado (en celular ocupa dos líneas): la foto fija se ubica debajo de él */
  function medir() { var h = document.querySelector("header"); if (h) html.style.setProperty("--cab", h.offsetHeight + "px") }
  addEventListener("resize", medir); medir();

  var MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];
  function fechaLarga(f) { var p = f.split("-"); return +p[2] + " " + MESES[+p[1] - 1] + " " + p[0] }
  function ms(f) { return Date.parse(f + "T12:00:00") }

  var E = window.EVOLUCION, sec = document.getElementById("relato");
  if (!E || !sec) return;
  var C = E.cuadros, t0 = ms(C[0].fecha), t1 = ms(C[C.length - 1].fecha);
  var pos = function (f) { return (100 * (ms(f) - t0) / (t1 - t0)).toFixed(2) + "%" };

  /* ---------- foto fija, línea de tiempo y pasos ---------- */
  var marco = sec.querySelector(".marco"), pasos = sec.querySelector(".relato-pasos"), eje = sec.querySelector(".eje");
  marco.innerHTML = C.map(function (c, i) {
    return '<img src="' + E.carpeta + c.fecha + '.jpg" alt="' + E.obra + ", " + fechaLarga(c.fecha) + ": " + c.titulo + '"' +
      (i < 2 ? "" : ' loading="lazy"') + (i === 0 ? ' class="on"' : "") + ">";
  }).join("") + '<span class="fecha-foto" aria-hidden="true">' + fechaLarga(C[0].fecha) + "</span>";
  /* Extremos con mes y año; un punto por foto en su fecha real */
  eje.innerHTML = '<span class="eje-linea"></span>' + C.map(function (c, i) {
    return '<button type="button" class="eje-punto' + (i === 0 ? " on" : "") + '" style="left:' + pos(c.fecha) + '" data-i="' + i + '" aria-label="Ir a ' + fechaLarga(c.fecha) + '"></button>';
  }).join("") + '<span class="eje-ext" style="left:0">' + fechaLarga(C[0].fecha).slice(-8) + '</span><span class="eje-ext fin" style="right:0">' + fechaLarga(C[C.length - 1].fecha).slice(-8) + "</span>";
  pasos.innerHTML = C.map(function (c, i) {
    return '<li data-i="' + i + '"><div class="caja"><time datetime="' + c.fecha + '">' + fechaLarga(c.fecha) + "</time><h3>" + c.titulo + "</h3><p>" + c.texto + "</p></div></li>";
  }).join("");

  var imgs = marco.querySelectorAll("img"), puntos = eje.querySelectorAll(".eje-punto"), items = pasos.querySelectorAll("li"), rotulo = marco.querySelector(".fecha-foto");
  var actual = 0;
  function activar(i) {
    if (i === actual) return;
    imgs[actual].classList.remove("on"); puntos[actual].classList.remove("on"); items[actual].classList.remove("on");
    actual = i;
    imgs[i].classList.add("on"); puntos[i].classList.add("on"); items[i].classList.add("on");
    rotulo.textContent = fechaLarga(C[i].fecha);
  }
  items[0].classList.add("on");
  /* Línea de activación: en escritorio, el medio de la pantalla. En celular la foto fija tapa la mitad de arriba, así
     que la línea va más abajo (al 68 %), donde el texto del paso se ve. Debe coincidir con el diseño de landing.css. */
  var movil = matchMedia("(max-width: 900px)").matches, LINEA = movil ? 0.68 : 0.5;
  var cajas = pasos.querySelectorAll(".caja");
  function irA(i) {   /* lleva el recuadro del paso a la línea de activación */
    var r = cajas[i].getBoundingClientRect(), y = scrollY + r.top - innerHeight * LINEA + (movil ? 24 : r.height / 2);
    scrollTo({ top: y, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  }
  puntos.forEach(function (p) { p.onclick = function () { irA(+p.dataset.i) } });

  /* Un paso es el activo cuando su recuadro cruza la línea de activación */
  if ("IntersectionObserver" in window) {
    var arriba = Math.round(LINEA * 100) - 1, abajo = 100 - arriba - 2;
    var obs = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) activar(+e.target.parentNode.dataset.i) });
    }, { rootMargin: "-" + arriba + "% 0px -" + abajo + "% 0px" });
    cajas.forEach(function (c) { obs.observe(c) });
  }

  /* ---------- tira de miniaturas de la portada: un adelanto del relato ---------- */
  var tira = document.getElementById("tira");
  if (tira) {
    tira.innerHTML = C.map(function (c, i) {
      return '<button type="button" data-i="' + i + '" aria-label="Ver ' + fechaLarga(c.fecha) + '"><img src="' + E.carpeta + c.fecha + '.jpg" alt="" loading="lazy"><span>' +
        MESES[+c.fecha.slice(5, 7) - 1] + " " + c.fecha.slice(2, 4) + "</span></button>";
    }).join("");
    tira.querySelectorAll("button").forEach(function (b) { b.onclick = function () { irA(+b.dataset.i) } });
  }

  /* ---------- aparición suave de bloques al entrar en pantalla (una sola vez) ---------- */
  var bloques = document.querySelectorAll(".aparece");
  if ("IntersectionObserver" in window) {
    var vis = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add("visto"); vis.unobserve(e.target) } });
    }, { rootMargin: "0px 0px -8% 0px" });
    bloques.forEach(function (b) { vis.observe(b) });
  } else bloques.forEach(function (b) { b.classList.add("visto") });
})();
