/* Landing pública: proyectos, detalle de obra, buscador y formularios ciudadanos. El relato "foto a foto" de la
   portada está aparte, en assets/js/relato.js (datos en assets/js/evolucion.js).
   Estilo de los textos (rediseño nov. 2026): sin emojis decorativos; frases cortas para la ciudadanía.
   Con servidor usa datos reales (/api/resumen); abierta con doble clic usa estos datos de ejemplo. */
/* Página: frontend/index.html. API pública: routes/publico.py (no requiere sesión).
   Formato de cada obra (claves cortas, así las entrega /api/resumen):
     id, n (nombre), u (ubicación), i (institución), e (estado administrativo: En ejecución, Suspendido...),
     d (ausente si la obra aún no tiene cámara) = { obs (avance general observado, %; null si aún no se mide), f (fecha de los datos) }
     foto (ausente si no hay) = { url, fecha, hora }: última foto en versión pública (sin detecciones de la IA);
       sobre ella se reproduce SOLO el time-lapse del último día (GET /api/timelapse/{id}, ver "Time-lapse")
   Las obras de demostración (datos sintéticos) no llegan: el servidor no las publica (routes/publico.py).
   Por diseño NO se publica el análisis de auditoría (estado atrasada/al día, brecha, previsto, alertas): ver
   backend/routes/publico.py. No agregar esos datos aquí sin revisar esa regla. */
var projects = [
  { id: "P-001", n: "Escuela Limoncito", u: "Cieneguita, Limón", i: "MEP", e: "En ejecución", d: { obs: null, f: "02-07-2026" } }
];

/* Con servidor el acceso es /login (ruta del backend); sin servidor, login.html directo */
if (CON_SERVIDOR) $$("#ir-login, #ir-login2").forEach(function (a) { a.href = "/login" });

/* Estado administrativo de la obra (no el resultado de la auditoría) */
var CLASE_E = { "Planificado": "b-b", "En ejecución": "b-g", "Suspendido": "b-o", "Finalizado": "b-n", "Cancelado": "b-r" };
function badge(p) { return '<span class="badge ' + (CLASE_E[p.e] || "b-n") + '">' + esc(p.e || "—") + "</span>" + (p.d ? "" : ' <span class="badge b-n">Sin cámara aún</span>') }

/* Última foto de la obra (o un aviso si aún no hay); la fecha y hora van sobre la imagen.
   Con servidor, si hay foto, el contenedor lleva data-pid: ahí se reproduce solo el time-lapse (ver "Time-lapse"). */
function foto(p) {
  return '<div class="foto-obra"' + (p.foto && CON_SERVIDOR ? ' data-pid="' + esc(p.id) + '"' : "") + ">" +
    (p.foto ? '<img loading="lazy" src="' + esc(p.foto.url) + '" alt="Última foto de la obra ' + esc(p.n) + '"><span class="hora">' +
    esc(p.foto.fecha.split("-").reverse().join("/")) + " · " + esc(p.foto.hora) + "</span>" +
    (CON_SERVIDOR ? '<button class="tl-btn" aria-label="Pausar o reproducir el time-lapse del último día de ' + esc(p.n) + '">Time-lapse</button><div class="tl-barra"><i></i></div>' : "")
    : '<span class="vacia">Aún sin fotos de la cámara</span>') + "</div>";
}

/* ---------- Time-lapse del último día con fotos (automático) ---------- */
/* GET /api/timelapse/{id} -> {fecha, fotos: [{hora, url}]} (solo ese día, versión pública: routes/publico.py).
   Cada foto de obra (.foto-obra[data-pid]) tiene su propio reproductor (cont._tl): cambia el cuadro cada TL_MS,
   muestra la hora y una barra de progreso, y al terminar espera TL_PAUSA_FINAL y vuelve a empezar.
     - Arranca SOLO cuando la foto entra en pantalla y se pausa al salir (IntersectionObserver): no se descargan fotos
       de obras que nadie está mirando (importante con datos móviles).
     - Los cuadros se cargan de a uno: mientras se ve uno, se pide el siguiente.
     - El botón pausa o reanuda. Si la persona lo pausó, no vuelve a arrancar solo aunque la tarjeta salga y entre.
     - Con "reducir movimiento" activado en el sistema no arranca solo: queda el botón para reproducirlo. */
var TL_MS = 450, TL_PAUSA_FINAL = 1500, TL_DATOS = {}, TL_PEDIDOS = {};
var TL_AUTO = !matchMedia("(prefers-reduced-motion: reduce)").matches;
function tlDatos(pid) {   /* una sola petición por obra aunque varias fotos (tarjeta y detalle) la pidan a la vez */
  if (TL_DATOS[pid]) return Promise.resolve(TL_DATOS[pid]);
  return TL_PEDIDOS[pid] = TL_PEDIDOS[pid] || fetch("/api/timelapse/" + encodeURIComponent(pid))
    .then(function (r) { return r.ok ? r.json() : { fotos: [] } }).catch(function () { return { fotos: [] } })
    .then(function (d) { TL_DATOS[pid] = d; return d });
}
function tlBoton(cont, texto) { var b = $(".tl-btn", cont); if (b) b.textContent = texto }
function tlCuadro(cont) {
  var r = cont._tl;
  if (!r || !document.body.contains(cont)) return;   /* la tarjeta se volvió a pintar (buscador, recarga de datos) */
  var d = TL_DATOS[cont.dataset.pid], f = d.fotos[r.i], ultimo = r.i === d.fotos.length - 1;
  $("img", cont).src = f.url;
  $(".hora", cont).textContent = d.fecha.split("-").reverse().join("/") + " · " + f.hora;
  $(".tl-barra i", cont).style.width = (100 * (r.i + 1) / d.fotos.length) + "%";
  r.i = ultimo ? 0 : r.i + 1;
  new Image().src = d.fotos[r.i].url;   /* precarga solo el cuadro siguiente */
  r.t = setTimeout(function () { tlCuadro(cont) }, ultimo ? TL_PAUSA_FINAL : TL_MS);
}
function tlPlay(cont) {
  var r = cont._tl = cont._tl || { i: 0, t: null, usuario: false };
  if (r.t) return;
  tlDatos(cont.dataset.pid).then(function (d) {
    if (d.fotos.length < 2) { tlBoton(cont, "Una foto ese día"); $(".tl-btn", cont).disabled = true; return }
    if (r.t || r.usuario) return;
    cont.classList.add("tl-on"); tlBoton(cont, "Pausar");
    $(".tl-btn", cont).title = d.fotos.length + " fotos del " + d.fecha.split("-").reverse().join("/");
    tlCuadro(cont);
  });
}
function tlPausa(cont, porUsuario) {
  var r = cont._tl; if (!r) return;
  clearTimeout(r.t); r.t = null; r.usuario = porUsuario;
  cont.classList.remove("tl-on"); tlBoton(cont, "Reproducir");
}
/* Botones: un solo listener para todos (las tarjetas y el detalle se vuelven a pintar). stopPropagation: el clic no
   abre el detalle de la obra. */
document.addEventListener("click", function (e) {
  var b = e.target.closest && e.target.closest(".tl-btn");
  if (!b) return;
  e.preventDefault(); e.stopPropagation();
  var cont = b.parentNode;
  if (cont._tl && cont._tl.t) tlPausa(cont, true);
  else { if (cont._tl) cont._tl.usuario = false; tlPlay(cont) }
});
/* Arranque y pausa según lo que está en pantalla. Se llama después de pintar las tarjetas y al abrir el detalle. */
var TL_OBS = "IntersectionObserver" in window && new IntersectionObserver(function (es) {
  es.forEach(function (e) {
    var c = e.target;
    if (e.isIntersecting) { if (TL_AUTO && !(c._tl && c._tl.usuario)) tlPlay(c) }
    else if (c._tl && c._tl.t) tlPausa(c, false);
  });
}, { threshold: 0.4 });
function tlObservar(raiz) { if (TL_OBS) $$(".foto-obra[data-pid]", raiz).forEach(function (c) { TL_OBS.observe(c) }) }

/* Avance general con su barra; d.obs null = la obra tiene cámara pero la IA todavía no mide su avance */
function avance(d) {
  if (d.obs == null) return '<div class="mu">Avance general: <b>en medición</b> (cámara activa)</div>';
  return '<div class="mu">Avance general observado: <b>' + d.obs + '%</b></div><div class="bar"><i style="width:' + Math.min(100, d.obs) + '%"></i></div>';
}

/* Pinta las tarjetas de obras y llena los selectores de obra de los formularios (solo obras con datos) */
function pintar() {
  $("#projs").innerHTML = projects.map(function (p, k) {
    var d = p.d;
    return '<div class="card obra">' + foto(p) + '<h3>' + esc(p.n) + '</h3><div class="mu">' + esc(p.u) + " · " + esc(p.i) + '</div><p style="margin:10px 0">' + badge(p) + "</p>" +
      (d ? avance(d) : "") +
      '<p style="margin:12px 0 0"><button ' + (d ? "" : "disabled ") + 'data-k="' + k + '" class="ver">Ver detalle</button></p></div>'
  }).join("");
  $$(".obras").forEach(function (s) { s.innerHTML = projects.filter(function (p) { return p.d }).map(function (p) { return '<option value="' + esc(p.id) + '">' + esc(p.n) + "</option>" }).join("") });
  $$(".ver").forEach(function (b) { b.onclick = function () { ver(+b.dataset.k) } });
  tlObservar($("#projs"));   /* time-lapse automático de cada tarjeta al entrar en pantalla */
}

/* Detalle de obra (modal) */
/* k: posición de la obra en `projects`. Muestra el avance general y los aportes ciudadanos ya aprobados */
function ver(k) {
  var p = projects[k], d = p.d;
  $("#mbody").innerHTML = foto(p) + "<h2>" + esc(p.n) + '</h2><p class="mu" style="margin:0 0 8px">Datos al ' + esc(d.f) + " · estimación de apoyo basada en IA; no sustituye la inspección técnica.</p>" +
    "<p>" + badge(p) + "</p>" +
    '<div style="margin:8px 0 4px">' + avance(d) + "</div>" +
    '<p class="mu" style="margin:10px 0 0">La Contraloría analiza estos datos junto con el cronograma, la bitácora y el clima. Las conclusiones (por ejemplo, si una obra está atrasada) se publican una vez concluida su revisión.</p>' +
    '<h3 style="margin-top:16px">Aportes de la comunidad</h3><div id="maps" class="mu">' + (CON_SERVIDOR ? "Cargando…" : "Disponible al abrir el sitio desde el servidor.") + "</div>" +
    '<p style="margin:14px 0 0"><button class="pri" id="mclose">Cerrar</button> <a class="btn" href="#participar" id="mpart">Aportar o suscribirme</a></p>';
  $("#modal").classList.add("on");
  tlObservar($("#mbody"));   /* el detalle también reproduce su time-lapse solo */
  $("#mclose").onclick = $("#mpart").onclick = function () { $("#modal").classList.remove("on") };
  if (CON_SERVIDOR) api("/api/aportes?proyecto=" + encodeURIComponent(p.id)).then(function (l) {
    $("#maps").innerHTML = l.length ? l.map(function (a) {
      return '<div class="card aporte" style="color:var(--tx)"><b>' + esc(a.tipo) + '</b> <span class="mu">· ' + esc(a.fecha) + " · " + esc(a.nombre) + "</span><div>" + esc(a.texto) + "</div>" +
        (a.foto ? '<img src="' + esc(a.foto) + '" alt="Foto aportada por la comunidad">' : "") + "</div>"
    }).join("") : "Aún no hay aportes revisados."
  }).catch(function () { $("#maps").textContent = "No se pudieron cargar los aportes." });
}
/* La landing no usa panel.js: cierra su ventana emergente aquí (clic fuera o Escape) */
$("#modal").onclick = function (e) { if (e.target === this) this.classList.remove("on") };
document.addEventListener("keydown", function (e) { if (e.key === "Escape") $("#modal").classList.remove("on") });

/* Buscador */
/* Filtra por nombre o ubicación mientras se escribe; elegir una obra con datos abre su detalle */
var q = $("#q"), dd = $("#dd");
function buscar(f) {
  var l = projects.map(function (p, k) { return [p, k] }).filter(function (x) { return (x[0].n + x[0].u).toLowerCase().indexOf(f.toLowerCase()) > -1 });
  dd.innerHTML = (f ? "" : "<div style='cursor:default'><small>PROYECTOS ACTIVOS</small></div>") +
    (l.map(function (x) { return "<div data-k='" + x[1] + "'><span>" + esc(x[0].n) + "</span><small>" + esc(x[0].u) + "</small></div>" }).join("") || "<div><small>Sin resultados</small></div>");
  dd.classList.add("on");
  $$("[data-k]", dd).forEach(function (r) {
    r.onclick = function () {
      var p = projects[+r.dataset.k]; q.value = p.n; dd.classList.remove("on");
      if (p.d) ver(+r.dataset.k); else { location.hash = "proyectos"; toast("Esta obra aún no tiene datos") }
    }
  })
}
q.onfocus = q.oninput = function () { buscar(q.value) };
document.addEventListener("click", function (e) { if (!e.target.closest(".search")) dd.classList.remove("on") });  /* clic fuera: cierra la lista */

/* Pestañas ciudadanas */
$$(".tabs2 button").forEach(function (b) {
  b.onclick = function () {
    $$(".tabs2 button").forEach(function (x) { x.classList.toggle("on", x === b) });
    $("#sub").classList.toggle("hide", b.dataset.t !== "sub"); $("#ap").classList.toggle("hide", b.dataset.t !== "ap")
  }
});

/* Envíos: con servidor se guardan; sin servidor se simulan */
/* Se envía FormData (multipart) porque el aporte puede incluir una foto. El servidor valida todo de nuevo. */
function enviar(ruta, datos, ok, form) {
  if (!CON_SERVIDOR) { toast(ok + " (simulado: aún sin servidor)"); form.reset(); return }
  api(ruta, { method: "POST", body: datos }).then(function () { toast(ok); form.reset() }).catch(function (e) { toast(e.message || "No se pudo enviar. Intente de nuevo.") })
}
$("#sub").onsubmit = function (e) {
  e.preventDefault(); var f = new FormData();
  f.append("proyecto", $("#s-o").value); f.append("nombre", $("#s-n").value); f.append("canal", $("#s-c").value); f.append("contacto", $("#s-d").value);
  enviar("/suscripciones", f, "Suscripción registrada", this)
};
$("#ap").onsubmit = function (e) {
  e.preventDefault(); var fl = $("#a-f").files[0];
  if (!$("#a-x").value.trim() && !fl) { toast("Escriba un comentario o adjunte una foto"); return }
  if (fl && fl.size > 5e6) { toast("La foto supera 5 MB"); return }  /* mismo límite que el servidor; aquí solo evita subir en vano */
  var f = new FormData(); f.append("proyecto", $("#a-o").value); f.append("tipo", $("#a-t").value); f.append("texto", $("#a-x").value); f.append("nombre", $("#a-n").value);
  if (fl) f.append("foto", fl);
  enviar("/aportes", f, "Aporte recibido; quedará pendiente de revisión", this)
};

/* Arranque: se pintan primero los datos de ejemplo y, si hay servidor, se reemplazan por los reales */
pintar();
if (CON_SERVIDOR) api("/api/resumen").then(function (j) { projects = j.proyectos; $("#nal").textContent = j.monitoreadas; pintar() }).catch(function () { toast("No se pudieron cargar los datos de las obras") });
else $("#nal").textContent = "1";
