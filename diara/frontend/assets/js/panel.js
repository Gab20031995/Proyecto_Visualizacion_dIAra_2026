/* Utilidades compartidas por los paneles (auditor y administración). Requiere common.js */
/* La usan auditor.html, proyecto.html, admin.html y contratista.html. Al cargarse ya enlaza el botón #salir, la ventana #modal y la tecla
   Escape, así que esas páginas deben tener elementos con esos id. */
var DOW = ["dom", "lun", "mar", "mié", "jue", "vie", "sáb"];
var MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
/* "2026-10-24" -> "24/10/2026" (se trabaja con texto para no depender de la zona horaria del navegador) */
function fmtFecha(f) { var p = String(f).slice(0, 10).split("-"); return p[2] + "/" + p[1] + "/" + p[0] }
/* "T12:00" evita que, según la zona horaria, la fecha caiga en el día anterior */
function diaSemana(f) { return DOW[new Date(f + "T12:00").getDay()] }
/* Tarjeta de indicador. tono: "mal" (rojo), "bien" (verde) o vacío; ayuda: texto al pasar el mouse */
function kpi(t, v, tono, ayuda) { return '<div class="card kpi' + (tono ? " " + tono : "") + '"' + (ayuda ? ' title="' + esc(ayuda) + '"' : "") + "><b>" + esc(v) + '</b><span class="mu">' + esc(t) + "</span></div>" }

/* Altura real del encabezado (en móvil puede ocupar dos líneas) para ubicar el menú pegajoso */
/* Se guarda en la variable CSS --cab (panel.css la usa para .subnav y para el margen de scroll de las secciones) */
function medirCabecera() { document.body.style.setProperty("--cab", $("header").offsetHeight + "px") }
addEventListener("resize", medirCabecera); medirCabecera();

/* Ventana emergente */
/* abrirModal(html): agrega un botón "Cerrar". abrirModal(html, true): sin botón (el html trae los suyos;
   cualquier elemento con el atributo data-cerrar cierra la ventana). También cierra con clic fuera o Escape. */
function abrirModal(html, sinCerrar) {
  $("#mbody").innerHTML = html + (sinCerrar ? "" : '<p style="margin:14px 0 0"><button class="pri" data-cerrar>Cerrar</button></p>');
  $("#modal").classList.add("on");
  $$("[data-cerrar]", $("#mbody")).forEach(function (b) { b.onclick = cerrarModal });
}
function cerrarModal() { $("#modal").classList.remove("on") }
$("#modal").onclick = function (e) { if (e.target === this) cerrarModal() };
document.addEventListener("keydown", function (e) { if (e.key === "Escape") cerrarModal() });

/* Botón de tema (claro / oscuro), junto a "Salir" en todos los paneles.
   dIAra arranca SIEMPRE en claro, como el sitio de la CGR; el oscuro es opcional y se recuerda en este navegador
   (localStorage "diara.tema" = "oscuro"). El <head> de cada panel lo aplica antes de pintar; aquí solo se alterna.
   El ícono muestra a qué tema se pasa (luna = pasar a oscuro, sol = volver a claro); el texto va en aria-label/title. */
function botonTema() {
  var b = document.createElement("button"), raiz = document.documentElement;
  b.type = "button"; b.id = "tema"; b.className = "sm tema";
  var LUNA = '<svg viewBox="0 0 20 20" width="16" height="16" aria-hidden="true"><path d="M15.5 12.6A6.5 6.5 0 0 1 7.4 4.5a6.5 6.5 0 1 0 8.1 8.1z" fill="currentColor"/></svg>',
      SOL = '<svg viewBox="0 0 20 20" width="16" height="16" aria-hidden="true"><circle cx="10" cy="10" r="3.6" fill="currentColor"/><path d="M10 1.8v2.4M10 15.8v2.4M1.8 10h2.4M15.8 10h2.4M4.2 4.2l1.7 1.7M14.1 14.1l1.7 1.7M4.2 15.8l1.7-1.7M14.1 5.9l1.7-1.7" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>';
  function pintar() {
    var osc = raiz.getAttribute("data-theme") === "dark", t = osc ? "Cambiar a tema claro" : "Cambiar a tema oscuro";
    b.innerHTML = osc ? SOL : LUNA; b.title = t; b.setAttribute("aria-label", t); b.setAttribute("aria-pressed", osc ? "true" : "false");
  }
  b.onclick = function () {
    var osc = raiz.getAttribute("data-theme") !== "dark";
    if (osc) raiz.setAttribute("data-theme", "dark"); else raiz.removeAttribute("data-theme");
    try { if (osc) localStorage.setItem("diara.tema", "oscuro"); else localStorage.removeItem("diara.tema") } catch (e) {}
    pintar();
    /* Los gráficos SVG usan variables CSS: cambian solos. Las páginas que necesiten repintar algo escuchan este evento. */
    dispatchEvent(new Event("diara:tema"));
  };
  pintar(); $("#salir").parentNode.insertBefore(b, $("#salir"));
}
botonTema();

/* Salir */
$("#salir").onclick = function () { api("/api/logout", { method: "POST" }).then(function () { location.href = "/login" }) };

/* Menú que sigue el scroll: marca la sección visible y la mantiene a la vista en móvil */
/* Cada enlace de .subnav apunta a una sección por su id (href="#clima"). La sección "activa" es la última cuyo borde
   superior ya pasó 40px por debajo del menú; al llegar al final de la página se marca la última.
   Llamarla después de pintar el contenido (las alturas de las secciones deben ser las definitivas). */
function seguirScroll() {
  var links = $$(".subnav a"), secciones = links.map(function (a) { return $(a.getAttribute("href")) }).filter(Boolean), actual = null;
  function marcar() {
    var limite = $(".subnav").getBoundingClientRect().bottom + 40;
    secciones.forEach(function (s) { if (s.getBoundingClientRect().top <= limite) actual = s.id });
    if (innerHeight + scrollY >= document.documentElement.scrollHeight - 4) actual = secciones[secciones.length - 1].id;  /* al final */
    links.forEach(function (a) {
      var on = a.getAttribute("href") === "#" + (actual || secciones[0].id);
      /* En móvil el menú se desplaza horizontalmente: se centra el enlace activo */
      if (on && !a.classList.contains("on")) { var nav = a.parentNode; nav.scrollLeft = a.offsetLeft - nav.clientWidth / 2 + a.clientWidth / 2 }
      a.classList.toggle("on", on);
    });
  }
  addEventListener("scroll", marcar, { passive: true }); addEventListener("resize", marcar); marcar();
}

/* Barra apilada de actividad observada para las tarjetas (VIS-01, docs/cairo_aplicado_a_diara.md). La usan las obras
   cuyo avance físico no se mide. a = tarjeta.actividad (backend: metrics.actividad sin la serie). Muestra CONTEOS y no
   un porcentaje: con un solo día que se puede juzgar, "100 %" escondería que los demás quedaron sin evidencia. */
function barraActividad(a) {
  if (!a || !a.dias_habiles) return '<p class="mu" style="margin:0">Sin días hábiles con fotos aptas en los últimos 30 días del registro.</p>';
  var t = a.dias_habiles, seg = [[a.dias_activos, "var(--ok)", "con actividad visible"], [a.dias_quietos, "tx-al", "sin actividad visible"],   /* tx-al: rayas (VIS-07) */
                                 [a.dias_sin_evidencia, "var(--mu)", "sin evidencia"]];
  var titulo = seg.filter(function (s) { return s[0] }).map(function (s) { return s[0] + " " + s[2] }).join(" · ");
  return '<div class="act-barra" role="img" aria-label="' + esc(titulo) + '" title="' + esc(titulo) + '">' +
    seg.map(function (s) { return s[0] ? '<i' + (s[1].indexOf("tx-") === 0 ? ' class="' + s[1] + '" style="width:' + (100 * s[0] / t) + '%"' : ' style="width:' + (100 * s[0] / t) + "%;background:" + s[1] + '"') + "></i>" : "" }).join("") + "</div>" +
    '<div class="mu">Actividad visible ' + a.dias_activos + " de " + t + " días hábiles" + (a.dias_sin_evidencia ? " · " + a.dias_sin_evidencia + " sin evidencia" : "") + "</div>";   /* la fecha del dato la dice la línea de la cámara (o de vigencia) */
}

/* ---------- Vigencia de los datos y "Requiere atención" (Home del auditor y Administración) ----------
   p = tarjeta de /api/mis-proyectos o /api/admin/proyectos (backend: src/tablero.py). */
/* Línea que avisa que los indicadores de la tarjeta son viejos. Va ARRIBA de los indicadores: si el dato tiene
   148 días, eso es lo primero que hay que leer (Cairo: lo que se percibe primero no debe tranquilizar en falso). */
function lineaVigencia(p) {
  if (p.datos_vigentes) return "";
  return '<div class="vigencia">' + (p.datos_dias == null ? "Todavía no se ha recibido ninguna foto" :
    "Sin datos nuevos hace " + p.datos_dias + " días: los indicadores son del " + fmtFecha(p.camara.ultima_foto)) + "</div>";
}
/* Texto del enlace según la sección del panel a la que lleva cada motivo (tablero.atencion) */
var IR_A = { camara: "Ver cámara", bandeja: "Ver alertas", observaciones: "Ver observaciones" };
/* Una línea por obra con todos sus motivos (de más a menos grave); el punto y el enlace son los del motivo más grave.
   P = tarjetas; url(p, seccion) = enlace al panel. Las obras de ejemplo (datos sintéticos) no cuentan. */
function listaAtencion(P, url) {
  var L = P.filter(function (p) { return !p.ejemplo && p.atencion && p.atencion.length });
  return L.length ? L.map(function (p) {
    var m = p.atencion[0];
    return '<div class="aviso"><span class="pto ' + m.nivel + '" aria-hidden="true"></span><span><b>' + esc(p.nombre) + "</b>: " +
      p.atencion.map(function (x) { return esc(x.texto) }).join(" · ") + '</span><a class="link" href="' + url(p, m.seccion) + '">' + IR_A[m.seccion] + " →</a></div>"
  }).join("") : '<p class="vacio-msg">Nada pendiente por ahora.</p>';
}
