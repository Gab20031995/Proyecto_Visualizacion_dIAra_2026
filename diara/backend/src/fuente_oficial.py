"""Consulta a la fuente oficial de PROERI (fase 2 del módulo «Contratación»): herramienta del administrador.

Qué hace: cuando el administrador lo pide (Administración → Proyectos → «Fuente oficial»), busca la obra por su código
oficial (MEP-CE-029, CONAVI-PU-069) y arma una PROPUESTA con los datos de contratación que publica PROERI. El
administrador ve qué cambia frente a lo que ya tiene dIAra y decide si la carga. Lo cargado entra por el mismo camino
que la plantilla (contratacion.cargar_filas): queda «Propuesto» hasta que una persona lo verifique en el panel de la obra.

De dónde salen los datos: el tablero público E-Reporting (https://www.e-proeri.org/#/EReporting2/MEP y /CONAVI) dibuja
su mapa y su tabla por obra con una capa pública de ArcGIS Online, «Seguimiento_de_Proyectos_V3» (config.FUENTE_OFICIAL).
Es una API estándar de consulta (FeatureServer/query) y se piden solo las filas de UNA obra:
    capa 0  la obra: monto en USD, fecha final estimada, etapa del ciclo de vida y subestado
    capa 6  vínculo obra ↔ licitación (con la empresa y el monto adjudicados a ESA obra)
    capa 3  la licitación: tipo, estado, fechas de inicio y fin del contrato, recepción, n.º de contrato
    capa 7  avance físico reportado por fecha (no estaba en la plantilla: se guarda aparte, contrataciones_avances)

Modo cuidadoso (la fuente no publica términos de uso ni robots.txt): solo bajo demanda, una obra a la vez, 4 pedidos
con una pausa entre ellos, y se guarda la respuesta original en data/referencia/fuente_oficial/ (evidencia de qué
decía la fuente ese día). Corte de datos de la fuente: mensual (lo dice el tablero).

Qué NO se toma de la fuente: el monto adjudicado y su moneda (la fuente lo da convertido a USD; el contrato puede estar
en colones), las ofertas recibidas y el presupuesto base. Esos se conservan como estén en dIAra."""
import json, time, urllib.parse, urllib.request
from datetime import datetime, timezone
from contextlib import closing
from config import DATA_DIR, FUENTE_OFICIAL
from src import store, contratacion

CARPETA = DATA_DIR / "referencia" / "fuente_oficial"
_CACHE = {}   # pid -> (momento, resultado): «Cargar» usa la misma consulta que vio el administrador (no vuelve a pedir)
# Campos que puede proponer la fuente (columna de la plantilla, etiqueta para la ventana del administrador)
CAMPOS = [("numero_contratacion", "N.º de licitación"), ("contratista", "Contratista"), ("monto_obra_usd_ereporting", "Monto de esta obra (USD)"),
          ("procesos_fracasados", "Licitaciones fracasadas antes"), ("fecha_adjudicacion", "Adjudicación"), ("fecha_inicio", "Inicio del contrato"),
          ("fecha_fin_prevista", "Fin previsto"), ("fecha_entrega_real", "Recepción de la obra"), ("estado_ereporting", "Estado oficial")]
FRACASADO = ("infructuos", "desiert", "cancelad", "fracasad")


class ErrorFuente(ValueError):
    """La consulta no se pudo hacer o la obra no está en la fuente: el mensaje se muestra tal cual (400)."""


def _pedir(capa, where):
    """Filas (atributos) de una capa que cumplen `where`. Un pedido HTTP; pausa antes (modo cuidadoso)."""
    time.sleep(FUENTE_OFICIAL["pausa_s"])
    url = FUENTE_OFICIAL["url"] + f"{capa}/query?" + urllib.parse.urlencode(dict(where=where, outFields="*", returnGeometry="false", f="json"))
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (dIAra; consulta puntual)"}),
                                    timeout=FUENTE_OFICIAL["timeout_s"]) as r:
            j = json.load(r)
    except Exception as e:
        raise ErrorFuente(f"No se pudo consultar la fuente oficial ({e.__class__.__name__}). Intente más tarde.") from None
    if "error" in j: raise ErrorFuente(f"La fuente oficial respondió con un error: {j['error'].get('message', '')}")
    return [f["attributes"] for f in j.get("features", [])]


def _fecha(v):
    """Fechas de ArcGIS: milisegundos desde 1970 (UTC) o texto «11/19/2026» (mes/día/año) -> AAAA-MM-DD."""
    if v in (None, ""): return None
    if isinstance(v, (int, float)): return datetime.fromtimestamp(v / 1000, timezone.utc).date().isoformat()
    try: return datetime.strptime(str(v).strip(), "%m/%d/%Y").date().isoformat()
    except ValueError: return None


def _clave(t):
    """Texto para comparar: sin tildes, en minúsculas y solo letras y números."""
    return "".join(ch for ch in contratacion._sin_tildes(t) if ch.isalnum())


def _codigo(pid):
    """Código oficial de la obra ya cargado en su contratación (codigo_obra), o None."""
    f = store._filas("SELECT codigo_obra FROM contrataciones WHERE project_id=? AND codigo_obra IS NOT NULL ORDER BY id DESC LIMIT 1", (pid,))
    return f[0]["codigo_obra"] if f else None


def consultar(pid, codigo=None):
    """Consulta la fuente y arma la propuesta para la obra. codigo: el oficial (si no, el ya cargado en la obra).
    Devuelve {codigo, numero, fila (columnas de la plantilla), cambios [{campo, etiqueta, actual, nuevo, cambia}],
    avances [{fecha, avance, estado}], obra (nombre y ubicación según la fuente), archivo (respuesta original)}."""
    codigo = (codigo or _codigo(pid) or "").strip().upper()
    if not codigo: raise ErrorFuente("La obra no tiene código oficial (por ejemplo MEP-CE-029). Escríbalo para buscarla.")
    if "'" in codigo or len(codigo) > 40: raise ErrorFuente("Código no válido.")
    obra = _pedir(0, f"Codigo_PROERI='{codigo}'")
    if not obra: raise ErrorFuente(f"La fuente oficial no tiene ninguna obra con el código {codigo}.")
    o = obra[0]
    vinculos = _pedir(6, f"Codigo_PROERI_FK='{codigo}'")
    numeros = sorted({v["NumeroLicitacion_FK"] for v in vinculos if v.get("NumeroLicitacion_FK")})
    # El nombre del campo del número lleva tilde («NúmeroLicitacion»): se trae la tabla de licitaciones y se filtra aquí
    licit = [l for l in _pedir(3, "1=1") if (l.get("NúmeroLicitacion") or "") in numeros] if numeros else []
    avances = _pedir(7, f"Codigo_PROERI_FK='{codigo}'")
    # Original, tal como respondió la fuente (evidencia)
    CARPETA.mkdir(parents=True, exist_ok=True)
    archivo = CARPETA / f"{codigo}_{datetime.now().strftime('%Y%m%d-%H%M%S')}.json"
    archivo.write_text(json.dumps(dict(codigo=codigo, consultado=datetime.now().isoformat(timespec="seconds"), fuente=FUENTE_OFICIAL["url"],
                                       obra=obra, vinculos=vinculos, licitaciones=licit, avances=avances), ensure_ascii=False, indent=1), encoding="utf-8")
    # La licitación de la CONSTRUCCIÓN de esta obra: la que tiene empresa adjudicada en el vínculo y no es de supervisión
    por_num = {l["NúmeroLicitacion"]: l for l in licit}
    def es_obra(n): return "supervisi" not in (por_num.get(n, {}).get("NombreProceso") or "").lower()
    adj = [v for v in vinculos if v.get("EmpresaAdjudicada") and es_obra(v["NumeroLicitacion_FK"])]
    v = max(adj, key=lambda x: x.get("FechaAdjudicacion") or 0) if adj else None
    l = por_num.get(v["NumeroLicitacion_FK"], {}) if v else {}
    fracasadas = sum(1 for n, x in por_num.items() if es_obra(n) and (not v or n != v["NumeroLicitacion_FK"])
                     and any(t in (x.get("EstadoProceso") or "").lower() for t in FRACASADO))
    nuevo = dict(numero_contratacion=v["NumeroLicitacion_FK"] if v else None,
                 contratista=(v or {}).get("EmpresaAdjudicada") or l.get("EmpresaAdjudicada"),
                 monto_obra_usd_ereporting=o.get("Monto_Dolares"), procesos_fracasados=fracasadas,
                 fecha_adjudicacion=_fecha((v or {}).get("FechaAdjudicacion")) or _fecha(l.get("FechaAdjudicada")),
                 fecha_inicio=_fecha(l.get("FechaOrdenInicio")) or _fecha(l.get("FechaInicioContrato")),
                 fecha_fin_prevista=_fecha(o.get("Fecha_FinalEstimada")) or _fecha(l.get("FechaFinalContrato")),
                 fecha_entrega_real=_fecha(l.get("FechaRecepcion")),
                 estado_ereporting=" · ".join(x for x in (o.get("Proyecto_CicloVida"), o.get("Subestado")) if x) or None)
    # Un texto que solo difiere en tildes, mayúsculas o puntuación («S.A» / «S.A.») no es un cambio: se deja el de dIAra
    def igual(x, y): return isinstance(x, str) and isinstance(y, str) and _clave(x) == _clave(y)
    if not nuevo["numero_contratacion"]:
        raise ErrorFuente(f"La obra {codigo} está en la fuente oficial, pero todavía no tiene una licitación adjudicada.")
    # Fila completa para cargar: lo que ya tiene dIAra para ese procedimiento + lo que propone la fuente
    previa = store._filas("SELECT * FROM contrataciones WHERE project_id=? AND numero=?", (pid, nuevo["numero_contratacion"]))
    previa = previa[0] if previa else {}
    for c in ("contratista", "estado_ereporting"):
        if igual(previa.get(contratacion.A_TABLA.get(c, c)), nuevo[c]): nuevo[c] = previa[contratacion.A_TABLA.get(c, c)]
    fila = {col: previa.get(contratacion.A_TABLA.get(col, col)) for col, _, _ in contratacion.COLUMNAS}
    fila.update(project_id=pid, fuente_contratacion="E-PROERI", codigo_obra_externo=codigo, **{k: x for k, x in nuevo.items() if x is not None})
    fila["fuentes"] = "; ".join(x for x in (previa.get("fuentes"), f"Fuente oficial PROERI (ArcGIS «Seguimiento_de_Proyectos_V3»), consulta del {datetime.now():%d/%m/%Y}") if x)
    def txt(x): return "" if x is None else str(x)
    cambios = [dict(campo=c, etiqueta=e, actual=previa.get(contratacion.A_TABLA.get(c, c)), nuevo=nuevo[c],
                    cambia=nuevo[c] is not None and txt(previa.get(contratacion.A_TABLA.get(c, c))) != txt(nuevo[c]))
               for c, e in CAMPOS]
    av = sorted([dict(fecha=_fecha(a.get("FechaReporte")), avance=a.get("AvanceFisico"), estado=a.get("EstadoActual")) for a in avances
                 if a.get("FechaReporte")], key=lambda a: a["fecha"])
    r = dict(codigo=codigo, numero=nuevo["numero_contratacion"], nuevo_procedimiento=not previa, fila=fila, cambios=cambios, avances=av,
             obra=dict(nombre=o.get("Proyecto"), ubicacion=", ".join(x for x in (o.get("Distrito"), o.get("Canton"), o.get("Provincia")) if x),
                       avance_ciclo=o.get("AvanceCicloVida")), archivo=archivo.name)
    _CACHE[pid] = (time.time(), r)
    return r


def cargar(pid, usuario):
    """Carga la última propuesta consultada (hace menos de 30 min) como «Propuesto» y guarda el avance físico oficial."""
    momento, r = _CACHE.get(pid, (0, None))
    if not r or time.time() - momento > 1800: raise ErrorFuente("Vuelva a consultar la fuente oficial antes de cargar.")
    res = contratacion.cargar_filas([r["fila"]], usuario, metodo="fuente oficial")
    with closing(store._c()) as c, c:
        c.executemany("""INSERT INTO contrataciones_avances(project_id, codigo_obra, fecha, avance, estado, fuente) VALUES(?,?,?,?,?,?)
                         ON CONFLICT(project_id, codigo_obra, fecha) DO UPDATE SET avance=excluded.avance, estado=excluded.estado""",
                      [(pid, r["codigo"], a["fecha"], a["avance"], a["estado"], "E-PROERI") for a in r["avances"]])
    _CACHE.pop(pid, None)
    return dict(res, avances=len(r["avances"]))


def avances(pid):
    """Avance físico reportado por la fuente oficial, por fecha: [{codigo_obra, fecha, avance, estado}]."""
    return store._filas("SELECT codigo_obra, fecha, avance, estado FROM contrataciones_avances WHERE project_id=? ORDER BY fecha", (pid,))
