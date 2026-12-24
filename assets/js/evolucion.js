/* Contenido del relato "foto a foto" de la portada (index.html, sección #relato). Lo dibuja assets/js/relato.js.

   POR QUÉ SON FOTOS ELEGIDAS A MANO: el sistema solo publica de forma automática la ÚLTIMA foto de cada obra, porque el
   historial es parte del expediente de auditoría (backend/routes/publico.py). Estas imágenes son una selección que el
   equipo revisa antes de publicarla: reducidas a 1200 px y sin metadatos (EXIF/GPS). También las usa assets/js/galeria.js
   (carrusel de la portada y fondo del ingreso), mezcladas con fotos de /api/galeria.

   CÓMO AGREGAR O CAMBIAR UN CUADRO:
     1. Guardar la foto en assets/img/evolucion/<obra>/AAAA-MM-DD.jpg (1200 px de ancho, sin metadatos).
     2. Agregar un objeto a `cuadros` con la fecha, un título corto y un texto que diga SOLO lo que se ve en la foto.
   Los textos son para la ciudadanía: frases cortas, sin siglas internas y sin conclusiones de auditoría (si la obra
   está atrasada o no lo decide la Contraloría después de revisar; ver la regla en routes/publico.py). */
var EVOLUCION = {
  obra: "Escuela Limoncito",
  lugar: "Cieneguita, Limón",
  carpeta: "assets/img/evolucion/limoncito/",
  cuadros: [
    /* Septiembre-octubre 2025 no tiene cuadro: las fotos salían casi blancas (exposición mal configurada) y en pantalla
       parecían una imagen rota. Se cuenta en el texto del primer paso. */
    { fecha: "2025-11-13", titulo: "Ya se ve la obra, pero borrosa",
      texto: "La cámara se instaló en septiembre, pero sus primeras fotos salían casi blancas por un error de configuración. En noviembre ya se ven las columnas y la estructura del primer nivel, aunque la humedad empaña el lente y la imagen pierde detalle." },
    { fecha: "2025-12-10", titulo: "Gente trabajando sobre la losa",
      texto: "Aun con el lente empañado se distinguen personas sobre la losa. Ver gente en el sitio es una de las señales que usa dIAra para saber si hay actividad." },
    { fecha: "2026-02-11", titulo: "La cámara se limpia y cambia de lugar",
      texto: "El 11 de febrero la imagen se vuelve nítida y muestra otro ángulo. Desde aquí se sigue el segundo nivel en construcción, con el acero y la malla de seguridad." },
    { fecha: "2026-03-13", titulo: "Un techo sobre el patio",
      texto: "En marzo la estructura del techo ya cubre el patio central y hay maquinaria trabajando abajo." },
    { fecha: "2026-04-10", titulo: "El edificio toma forma",
      texto: "En abril se ven los pasillos de los tres niveles alrededor del patio y el techo terminado." },
    { fecha: "2026-05-12", titulo: "El trabajo se mueve adentro",
      texto: "En mayo aparecen andamios y gran parte del trabajo pasa al interior, bajo techo. Ahí la inteligencia artificial tiene más dificultad para ver a las personas." },
    { fecha: "2026-06-10", titulo: "Andamios y maquinaria liviana",
      texto: "En junio siguen los andamios en el patio y una máquina para mover materiales." },
    { fecha: "2026-07-02", titulo: "La última foto",
      texto: "Esta es la última foto que llegó. Desde entonces la cámara no envía imágenes: por eso dIAra avisa cuando una cámara deja de funcionar, para que nadie confunda una cámara apagada con una obra detenida." }
  ]
};
