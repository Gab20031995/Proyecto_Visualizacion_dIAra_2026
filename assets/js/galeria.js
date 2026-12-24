/* Fotos de las obras en orden al azar, para el carrusel de la portada (index.html) y el fondo del ingreso (login.html).

   De dónde salen (todas ya aptas para el público):
     - /api/galeria (backend/routes/publico.py): una muestra de los cuadros del time-lapse público de cada obra real,
       en su versión pública (reducida a 960 px y sin metadatos).
     - window.EVOLUCION (assets/js/evolucion.js): las fotos de Limoncito elegidas a mano para el relato de la portada.
   Si la API no responde, se usan solo las de EVOLUCION.

   Uso:  cargarGaleria(function (fotos) { ... })   fotos = [{url, obra, lugar, fecha, hora, titulo}] mezcladas al azar
         fechaLarga("2026-04-10") -> "10 de abril de 2026" */
var MESES_LARGOS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
function fechaLarga(f) { var p = String(f).split("-"); return +p[2] + " de " + MESES_LARGOS[+p[1] - 1] + " de " + p[0] }

/* Mezcla de Fisher-Yates: cada orden es igual de probable */
function mezclar(a) {
  for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)), t = a[i]; a[i] = a[j]; a[j] = t }
  return a;
}

function cargarGaleria(listo) {
  var E = window.EVOLUCION, curadas = E ? E.cuadros.map(function (c) {
    return { url: E.carpeta + c.fecha + ".jpg", obra: E.obra, lugar: E.lugar, fecha: c.fecha, hora: null, titulo: c.titulo };
  }) : [];
  fetch("datos/galeria.json").then(function (r) { return r.ok ? r.json() : [] }).catch(function () { return [] })
    .then(function (api) { listo(mezclar(curadas.concat(api || []))) });
}
