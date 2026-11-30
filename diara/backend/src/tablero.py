"""Resumen por proyecto para las tarjetas del Home del auditor, de Administración y del reporte (PDF y correo).

UNA sola función calcula los números de cada obra, así todas las vistas muestran lo mismo (antes el Home contaba
"1 alerta" y el aviso de al lado "4 sin atender": unas vistas contaban la cámara y otras no).

Familias de alertas que se suman en `avisos` (todas con el ciclo de vida de src/ciclo_alertas.py):
    A-xx  obra, lo que observa la IA (src/alerts.py)          C-xx  empresa ejecutora (src/contratista.py)
    K-xx  contratación, datos oficiales verificados          S-xx  salud de la cámara (src/salud_camara.py)
Las S-xx hablan de la evidencia, no del avance, pero también hay que atenderlas: cuentan en el total y en las altas.

Vigencia de los datos: `datos_dias` = días desde la última foto. Si pasa de UMBRALES["datos_vigentes_dias"], los
indicadores de la obra describen el pasado: las vistas los muestran en gris, con la antigüedad en primer plano, y
nunca en verde (Cairo: el color que se percibe primero no debe tranquilizar si el dato es viejo).

`atencion` = motivos por los que la obra requiere atención, de más a menos grave, cada uno con la sección del panel
a la que lleva. Las vistas muestran UNA línea por obra con todos sus motivos.

Caché (eficiencia): calcular una obra lleva ~0,3 s (registro diario, cruces, salud de la cámara). calculos() guarda
el resultado y lo reutiliza mientras no cambie nada de lo que lo alimenta: escrituras en la base de este proceso
(store.escrituras), el archivo de la base (lo que escriben otros procesos, como el ETL), el registro diario y la
carpeta de fotos de la obra, y la fecha (las alertas vencen y los días sin fotos crecen solos). Tope: 10 minutos."""
import copy, time
from datetime import date
from config import UMBRALES, DB_PATH
from src import metrics, store, imagenes, salud_camara, proyectos, ciclo_alertas, contratacion

FAMILIA = {"A": "obra", "C": "empresa", "K": "contratacion", "S": "camara"}   # primera letra del código
_cache, VIDA_CACHE_S = {}, 600


def _firma(*rutas):
    out = []
    for r in rutas:
        try: st = r.stat(); out.append((st.st_mtime_ns, st.st_size))
        except OSError: out.append(None)
    return tuple(out)


def _version(pid):
    """Todo lo que, si cambia, invalida los cálculos guardados de la obra."""
    carpeta = proyectos.carpeta(pid)
    return (store.escrituras, date.today().isoformat(),
            _firma(DB_PATH, DB_PATH.with_name(DB_PATH.name + "-wal"), carpeta / "diario.csv", carpeta / "camara"))


def calculos(p):
    """{r: metrics.resumen_obra (None si la obra no tiene registro diario), salud: salud_camara.resumen,
    alertas_obra: A/C/K con ciclo de vida}. Devuelve una copia: quien la reciba puede modificarla."""
    pid = p["id"]; g = _cache.get(pid)
    if g and g[0] == _version(pid) and time.monotonic() - g[1] < VIDA_CACHE_S: return copy.deepcopy(g[2])
    r = metrics.resumen_obra(pid) if p["datos"] else None
    # Obras sin registro diario: igual pueden tener alertas de contratación (K-xx), con su ciclo de vida
    al = r["alertas"] if r else ciclo_alertas.sincronizar(pid, contratacion.alertas(p), "obra")
    x = dict(r=r, salud=salud_camara.resumen(p), alertas_obra=al)
    _cache[pid] = (_version(pid), time.monotonic(), x)   # firma DESPUÉS de calcular: el cálculo pudo escribir alertas
    return copy.deepcopy(x)


def avisos(alertas):
    """Conteo unificado de una lista de alertas (de cualquier familia)."""
    fam = lambda f: sum(FAMILIA.get(a["codigo"][:1]) == f for a in alertas)
    return dict(total=len(alertas), altas=sum(a["gravedad"] == "ALTA" for a in alertas), vencidas=sum(bool(a.get("vencida")) for a in alertas),
                obra=fam("obra"), empresa=fam("empresa"), contratacion=fam("contratacion"), camara=fam("camara"),
                codigos_altos=sorted({a["codigo"] for a in alertas if a["gravedad"] == "ALTA"}))


def tarjeta(p, calc=None):
    """p: proyecto (dict de proyectos.listar). Devuelve el dict que pinta cada tarjeta en el frontend.
    calc: resultado de calculos(p) si quien llama ya lo tiene (el reporte), para no repetirlo."""
    c = calc or calculos(p); s, r = c["salud"], c["r"]
    x = dict(id=p["id"], nombre=p["nombre"], ubicacion=p["ubicacion"], institucion=p["institucion"], datos=p["datos"],
             estado_obra=p["estado"], imagen=ultima_imagen(p["id"]), ejemplo=proyectos.es_ejemplo(p["id"]))  # estado_obra: administrativo
    ap = store.aportes(p["id"])
    x["aportes_pendientes"] = int((ap.estado == "Pendiente").sum()) if len(ap) else 0
    obs = store.listar(p["id"])
    x["obs_abiertas"] = int((obs.estado != "Resuelta").sum()) if len(obs) else 0
    x["camara"] = dict(alertas=len(s["alertas"]), alertas_altas=sum(a["gravedad"] == "ALTA" for a in s["alertas"]),
                       codigos=sorted({a["codigo"] for a in s["alertas"]}), ultima_foto=s["ultima_foto"],
                       dias_sin_fotos=s["dias_sin_fotos"], cobertura_7d=s["cobertura_7d"])
    al = c["alertas_obra"]
    # alertas / alertas_altas: solo las de la obra (A, C, K), como antes. `avisos`: TODAS, incluida la cámara.
    x.update(alertas=len(al), alertas_altas=sum(a["gravedad"] == "ALTA" for a in al), avisos=avisos(al + s["alertas"]))
    x["alertas_vencidas"] = x["avisos"]["vencidas"]
    x["datos_dias"] = s["dias_sin_fotos"] if s["ultima_foto"] else None
    x["datos_vigentes"] = x["datos_dias"] is not None and x["datos_dias"] <= UMBRALES["datos_vigentes_dias"]
    if r:
        # estado: según el avance (Atrasada, Según lo previsto...), distinto de estado_obra
        k = r["kpis"]
        x.update(estado=r["estado"], texto=r["texto"], previsto=k["previsto"], observado=k["observado"], brecha=k["brecha"],
                 productividad=k["productividad"], ultima_actualizacion=k["ultima_actualizacion"])
        # Actividad observada (sin la serie diaria): las tarjetas la muestran cuando el avance no se mide (VIS-01)
        x["actividad"] = {k: v for k, v in metrics.actividad(r["d"]).items() if k not in ("serie", "estados")}
    x["atencion"] = atencion(x)
    return x


def atencion(x):
    """Motivos por los que la obra requiere atención, de más a menos grave: [{nivel, texto, seccion}].
    nivel: alta | vencida | camara | obs | aporte (mismas clases de punto que .pto en panel.css).
    seccion: ancla del panel de la obra (bandeja = bandeja de alertas, arriba del panel)."""
    m, c, v = [], x["camara"], x["avisos"]
    if c["alertas_altas"]:   # S-06: la evidencia dejó de llegar
        m.append(dict(nivel="alta", seccion="camara", texto=f"cámara sin fotos hace {c['dias_sin_fotos']} días" if c["ultima_foto"] else "no se ha recibido ninguna foto de la cámara"))
    altas_obra = [k for k in v["codigos_altos"] if not k.startswith("S-")]
    if x["alertas_altas"]:
        m.append(dict(nivel="alta", seccion="bandeja", texto=f"{x['alertas_altas']} alerta(s) de gravedad alta ({', '.join(altas_obra)})"))
    # Las vencidas pueden ser de cualquier familia y gravedad: se informan sobre el total, sin volver a contarlas
    if v["vencidas"]:
        m.append(dict(nivel="vencida", seccion="bandeja", texto=f"{v['vencidas']} de {v['total']} alerta(s) sin atender hace más de {UMBRALES['plazo_atencion_dias']} días"))
    elif v["total"] - v["altas"]:
        m.append(dict(nivel="camara", seccion="bandeja", texto=f"{v['total'] - v['altas']} alerta(s) por revisar"))
    if x["obs_abiertas"]:
        m.append(dict(nivel="obs", seccion="observaciones", texto=f"{x['obs_abiertas']} observación(es) sin resolver"))
    if x["aportes_pendientes"]:
        m.append(dict(nivel="aporte", seccion="aportes", texto=f"{x['aportes_pendientes']} aporte(s) ciudadano(s) por revisar"))
    return m


def texto_atencion(x):
    """Una línea por obra para el correo y el PDF: "Escuela Limoncito: cámara sin fotos hace 148 días; 4 alerta(s)..." """
    return f"{x['nombre']}: " + "; ".join(m["texto"] for m in x["atencion"]) + "." if x["atencion"] else None


def ultima_imagen(pid):
    return imagenes.ultima(pid)
