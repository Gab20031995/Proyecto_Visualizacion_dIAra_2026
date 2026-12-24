/* Utilidades compartidas por todas las páginas de dIAra
   Se carga antes que el resto de scripts en todas las páginas.
   JavaScript sin frameworks ni compilación: se escribe en ES5 con funciones globales, para que funcione en cualquier
   navegador y se pueda editar directo. Contenido:
     $ / $$         atajos de querySelector / querySelectorAll
     esc()          escapa texto antes de insertarlo como HTML (OBLIGATORIO para todo dato que venga de la API)
     toast()        aviso flotante breve
     api()          llamada a la API con la cookie de sesión
     graficoAvance  gráfico SVG de avance previsto vs. observado (marcoPct, lineaPct y finalesPct: estilo común)
     tooltip        globo propio e instantáneo para todos los gráficos SVG (toma el texto de sus <title>)
     claseEstado    clase de color para el texto de estado de una obra */
var $ = function (s, r) { return (r || document).querySelector(s) };
var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)) };
var CON_SERVIDOR = location.protocol.indexOf("http") === 0;  /* false si se abre con doble clic */

/* Evita inyección de HTML (XSS): nombres, textos de aportes, etc. siempre pasan por esc() antes de ir a innerHTML */
function esc(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c] }) }

/* Requiere un elemento <div id="toast"> en la página */
function toast(t) { var e = $("#toast"); e.textContent = t; e.classList.add("on"); clearTimeout(toast.t); toast.t = setTimeout(function () { e.classList.remove("on") }, 2800) }

/* Llamada a la API. Envía la cookie de sesión; si es 401 en el panel, vuelve al login. */
/* Uso: api("/api/..."), api(ruta, { json: {...} }) (POST con JSON), api(ruta, { method: "PATCH", json: {...} }),
   api(ruta, { method: "POST", body: formData }) (archivos). Devuelve una promesa con el JSON de respuesta;
   si la respuesta no es 2xx, la promesa se rechaza con Error(mensaje del servidor en "detail"). */
function api(ruta, opciones) {
  opciones = opciones || {};
  if (opciones.json) { opciones.method = opciones.method || "POST"; opciones.headers = { "Content-Type": "application/json" }; opciones.body = JSON.stringify(opciones.json) }
  return fetch(ruta, { method: opciones.method || "GET", headers: opciones.headers, body: opciones.body, credentials: "same-origin" })
    .then(function (r) {
      /* Sesión vencida dentro de un panel: al login. El Error("sesion") lo ignoran los .catch de las páginas */
      if (r.status === 401 && /^\/(auditor|admin|proyecto|contratista)/.test(location.pathname)) { location.href = "/login"; throw new Error("sesion") }
      return r.json().catch(function () { return {} }).then(function (j) { if (!r.ok) throw new Error(j.detail || "Error " + r.status); return j })
    })
}

/* ---------- Gráficos de avance (0-100 %) sobre fechas ----------
   Estilo común (revisión con el profesor, dic. 2026; guía de visualización): guías finas, sólidas y tenues cada 25 %;
   líneas de 2 px con uniones redondeadas; el último punto de cada serie lleva un punto con anillo del color de la
   tarjeta y su valor escrito al lado (etiqueta directa: no hace falta ir a la leyenda); el texto usa los colores de
   texto, nunca el de la serie. Cada día tiene una columna invisible con su tooltip (ver tooltip más abajo).
   Lienzo de 480x220: X reparte los días entre 40 y 384 (a la derecha quedan las etiquetas finales); Y lleva 0-100 % a 180-20.
   marcoPct(fechas, tip): {X, Y, fondo (guías + ejes), columnas (tooltips por día; van al final, encima de todo)}
   lineaPct(m, valores, color, guion): polilínea; los null cortan la línea en tramos
   finalesPct(m, [{i, v, color, texto}]): puntos finales con su etiqueta, separadas si quedan muy juntas */
function fechaCorta(f) { return f.slice(8, 10) + "/" + f.slice(5, 7) }
function marcoPct(fechas, tip) {
  var n = fechas.length, x0 = 40, x1 = 384, paso = n > 1 ? (x1 - x0) / (n - 1) : 0;
  var X = function (i) { return x0 + paso * i }, Y = function (v) { return 180 - 1.6 * v };
  var guias = [0, 25, 50, 75, 100].map(function (v) {
    return '<line class="guia" x1="' + x0 + '" x2="' + x1 + '" y1="' + Y(v) + '" y2="' + Y(v) + '"/><text x="' + (x0 - 6) + '" y="' + (Y(v) + 3.5) + '" text-anchor="end">' + v + "%</text>" }).join("");
  var et = [[0, "start"], [Math.floor((n - 1) / 2), "middle"], [n - 1, "end"]].map(function (p) {
    return '<text x="' + X(p[0]) + '" y="198" text-anchor="' + p[1] + '">' + fechaCorta(fechas[p[0]]) + "</text>" }).join("");
  var ancho = Math.max(paso, 2);
  var columnas = tip ? fechas.map(function (f, i) {
    return '<rect class="dia-hit" x="' + (X(i) - ancho / 2).toFixed(1) + '" y="20" width="' + ancho.toFixed(1) + '" height="160" fill="transparent"><title>' + esc(tip(i)) + "</title></rect>" }).join("") : "";
  return { X: X, Y: Y, x1: x1, fondo: guias + et, columnas: columnas };
}
function lineaPct(m, valores, color, guion) {
  var tramos = [[]];
  valores.forEach(function (v, i) { if (v == null) { if (tramos[tramos.length - 1].length) tramos.push([]) } else tramos[tramos.length - 1].push(m.X(i).toFixed(1) + "," + m.Y(v).toFixed(1)) });
  return tramos.filter(function (t) { return t.length > 1 }).map(function (t) {
    return '<polyline class="serie" stroke="' + color + '"' + (guion ? ' stroke-dasharray="6 4"' : "") + ' points="' + t.join(" ") + '"/>' }).join("");
}
function finalesPct(m, F) {
  F = F.filter(function (f) { return f.v != null }).map(function (f) { return { x: m.X(f.i), y: m.Y(f.v), ye: m.Y(f.v) + 4, color: f.color, texto: f.texto } });
  F.sort(function (a, b) { return a.ye - b.ye });
  for (var k = 1; k < F.length; k++) if (F[k].ye - F[k - 1].ye < 13) F[k].ye = F[k - 1].ye + 13;   /* dos etiquetas casi a la misma altura */
  return F.map(function (f) {
    return '<circle class="fin" cx="' + f.x.toFixed(1) + '" cy="' + f.y.toFixed(1) + '" r="4.5" fill="' + f.color + '"/>' +
      '<text class="et-fin" x="' + (m.x1 + 9) + '" y="' + f.ye.toFixed(1) + '">' + esc(f.texto) + "</text>" }).join("");
}

/* Avance previsto vs. observado (Resumen del panel). serie = [{f, prev, obs}]. La brecha va en el título del gráfico
   (título-hallazgo); aquí solo se marca con un tramo rojo entre los dos puntos finales. */
function graficoAvance(serie) {
  /* Datos reales sin medición de avance (prev/obs en null): mensaje en lugar del gráfico */
  serie = serie.filter(function (r) { return r.prev != null && r.obs != null });
  if (serie.length < 2) return '<p class="vacio-msg">El avance físico aún no se mide en esta obra: la IA actual cuenta personas, maquinaria y vehículos en las fotos. ' +
    "Medir el avance requiere entrenar el modelo con fotos etiquetadas de la obra.</p>";
  var n = serie.length, u = serie[n - 1];
  var m = marcoPct(serie.map(function (r) { return r.f }), function (i) {
    var r = serie[i]; return fechaCorta(r.f) + ": previsto " + r.prev + " % · observado " + r.obs + " % (brecha " + Math.round((r.obs - r.prev) * 10) / 10 + " pts)" });
  return '<svg class="chart graf-pct" viewBox="0 0 480 220" role="img" aria-label="Avance previsto frente a observado. Al ' + fechaCorta(u.f) + ": previsto " + u.prev + " %, observado " + u.obs + ' %">' + m.fondo +
    '<line x1="' + m.X(n - 1) + '" y1="' + m.Y(u.prev) + '" x2="' + m.X(n - 1) + '" y2="' + m.Y(u.obs) + '" stroke="var(--al)" stroke-width="2"/>' +
    lineaPct(m, serie.map(function (r) { return r.prev }), "var(--pr)") + lineaPct(m, serie.map(function (r) { return r.obs }), "var(--wa)", true) +
    finalesPct(m, [{ i: n - 1, v: u.prev, color: "var(--pr)", texto: "Previsto " + Math.round(u.prev) + " %" }, { i: n - 1, v: u.obs, color: "var(--wa)", texto: "Observado " + Math.round(u.obs) + " %" }]) +
    m.columnas + "</svg>" +
    '<div class="leg"><span><i class="ln" style="border-color:var(--pr)"></i>Previsto (cronograma)</span><span><i class="ln guion" style="border-color:var(--wa)"></i>Observado (IA)</span>' +
    '<span><i class="ln" style="border-color:var(--al)"></i>Brecha al último registro</span></div>'
}

/* ---------- Tooltip de los gráficos ----------
   Reemplaza el globo nativo de <title> (tarda en aparecer, se ve distinto en cada navegador y no se nota) por uno propio
   que aparece al instante junto al puntero. Vale para TODOS los gráficos SVG sin tocarlos: al pasar por un elemento con
   <title>, su texto pasa a data-tip (y a aria-label) y el <title> se quita para que el navegador no muestre el suyo. */
(function () {
  var tip = null;
  function conTexto(el) {
    for (var e = el; e && e.getAttribute; e = e.parentNode) {
      if (e.hasAttribute("data-tip")) return e;
      var t = null;
      for (var k = 0; k < e.childNodes.length; k++) if (e.childNodes[k].nodeName === "title") { t = e.childNodes[k]; break }
      if (t) { e.setAttribute("data-tip", t.textContent); e.setAttribute("aria-label", t.textContent); e.removeChild(t); return e }
      if (e.nodeName === "svg") return null;
    }
    return null;
  }
  function ocultar() { if (tip) tip.hidden = true }
  document.addEventListener("mousemove", function (ev) {
    var e = ev.target && ev.target.closest && ev.target.closest("svg") ? conTexto(ev.target) : null;
    if (!e) return ocultar();
    if (!tip) { tip = document.createElement("div"); tip.className = "tip-graf"; tip.setAttribute("role", "tooltip"); document.body.appendChild(tip) }
    tip.textContent = e.getAttribute("data-tip"); tip.hidden = false;
    var w = tip.offsetWidth, h = tip.offsetHeight, x = ev.clientX + 14, y = ev.clientY + 16;
    if (x + w > innerWidth - 8) x = ev.clientX - w - 14;
    if (y + h > innerHeight - 8) y = ev.clientY - h - 12;
    tip.style.left = Math.max(8, x) + "px"; tip.style.top = Math.max(8, y) + "px";
  }, { passive: true });
  addEventListener("scroll", ocultar, { passive: true });
})();

/* El backend devuelve el estado con un emoji al inicio ("🔴 Atrasada", "🟠 Con retraso leve", "🟢 Según lo previsto") */
/* Texto del estado sin el emoji inicial (el color ya lo da el badge con claseEstado) */
function textoEstado(e) { return String(e == null ? "" : e).replace(/^[^A-Za-zÁÉÍÓÚÑáéíóúñ¿]+/, "") }
function claseEstado(e) { return e.indexOf("🔴") === 0 ? "b-r" : e.indexOf("🟠") === 0 ? "b-o" : e.indexOf("⚪") === 0 ? "b-n" : "b-g" }  /* ⚪ = avance sin medición */
