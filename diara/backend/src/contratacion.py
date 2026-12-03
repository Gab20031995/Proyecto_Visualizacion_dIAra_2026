"""Contratación de las obras desde FUENTES OFICIALES y su cruce con dIAra (fase 1 del módulo "Contratación").

Por qué existe: dIAra veía la obra (cámara, IA, clima) pero no sabía nada del contrato: contratista, monto, plazo, si
la obra ya se entregó. En nov. 2026 el equipo reunió esos datos de E-PROERI, E-Reporting, el BCIE y comunicados del MEP
(investigación y fuentes en docs/fuentes_datos_gobierno.md; datos en data/referencia/). Con ellos se descubrió, por
ejemplo, que Limoncito se entregó el 18/11/2026 mientras dIAra la seguía teniendo "En ejecución".

Cómo entran los datos (fase 1): una PLANTILLA fija (CSV o Excel) que carga Administración. Es el "contrato de datos"
que la Contraloría puede pedir por oficio a PROERI, la DIE o CONAVI (ver la guía). Las fases siguientes agregan
conectores (fase 2: consulta a la fuente oficial de PROERI bajo demanda del administrador, src/fuente_oficial.py;
luego SICOP por número) y un asistente de IA con revisión humana; todos escriben por la misma función cargar_filas().

Reglas:
  - La obra se indica con su id de dIAra (project_id). Nunca se empareja por nombre: hay dos puentes PROERI sobre el
    río María Aguilar y varias obras "Limoncito". Para decidir el id se usan los códigos oficiales o las coordenadas.
  - Un procedimiento se identifica por (obra, número de licitación): volver a cargar el archivo actualiza, no duplica.
  - Cada valor que cambia queda en contrataciones_cambios (antes, después, método y quién).
  - Revisión humana: todo lo cargado queda "Propuesto". Una persona lo marca "Verificado" en el panel de la obra.
    Solo los datos verificados generan alertas. Si un dato verificado cambia en una nueva carga, vuelve a "Propuesto".
  - Montos en su moneda original (CRC o USD). La fase 1 no convierte monedas: K-02 compara montos en la misma moneda
    (el monto de la obra en USD de E-Reporting contra el presupuesto en USD del BCIE). Convertir con el tipo de cambio
    del BCCR del día de la adjudicación queda para una fase siguiente.

Alertas K-xx (se suman a las A-xx y C-xx de la obra en metrics.resumen_obra y siguen su ciclo de vida):
    K-01 MEDIA  la licitación tuvo un solo oferente (poca competencia)
    K-02 MEDIA  el monto supera el presupuesto base en más de UMBRALES["sobrecosto_pct"] % (ALTA desde el doble)
    K-04 MEDIA  hubo licitaciones fracasadas antes para la misma obra
    K-05 ALTA   la fuente oficial da la obra por terminada y en dIAra sigue activa (o al revés: MEDIA)
    K-03 MEDIA  la fecha de fin prevista se corrió hacia adelante entre dos cargas (ALTA desde 90 días). Se compara el
                historial de cambios (contrataciones_cambios): sirve para la plantilla y para la consulta a la fuente oficial."""
import io, re, sqlite3, unicodedata
from contextlib import closing
from datetime import date, datetime
from config import UMBRALES as U
from src import store, proyectos
from src.contratista import leer_tabla, ErrorContratista, _vacio, _txt

FUENTES = ["E-PROERI", "SICOP", "Junta", "Otra"]
MONEDAS = ["CRC", "USD"]
TERMINADA = ("finalizad", "entregad", "concluid", "terminad")   # estados oficiales que significan obra terminada
# Columnas de la plantilla: (columna, obligatoria, descripción para la plantilla y la ayuda)
COLUMNAS = [
    ("project_id", True, "Id de la obra en dIAra (P-001). No se empareja por nombre"),
    ("numero_contratacion", True, "Número del procedimiento (2024LPI-0026-PROERI-MEP)"),
    ("fuente_contratacion", True, "E-PROERI | SICOP | Junta | Otra"),
    ("codigo_obra_externo", False, "Código del ejecutor (MEP-CE-029, CONAVI-PU-069)"),
    ("contratista", False, "Empresa o consorcio adjudicatario"),
    ("ofertas_recibidas", False, "Cantidad de ofertas del lote"),
    ("monto_adjudicado", False, "Monto adjudicado (acepta 6 506 399 999,98)"),
    ("moneda", False, "CRC | USD"),
    ("monto_obra_usd_ereporting", False, "Monto de ESTA obra en USD (E-Reporting); útil si el contrato es por lotes"),
    ("monto_presupuestado", False, "Presupuesto base (plan de adquisiciones del BCIE o autorización de la DIE)"),
    ("moneda_presupuesto", False, "CRC | USD"),
    ("procesos_fracasados", False, "Licitaciones anteriores declaradas fracasadas para esta obra"),
    ("fecha_adjudicacion", False, "AAAA-MM-DD"), ("fecha_inicio", False, "AAAA-MM-DD (orden de inicio)"),
    ("plazo_dias", False, "Plazo contractual en días"), ("fecha_fin_prevista", False, "AAAA-MM-DD"),
    ("fecha_entrega_real", False, "AAAA-MM-DD"), ("estado_ereporting", False, "Estado según la fuente oficial"),
    ("notas", False, "Observaciones"), ("fuentes", False, "De dónde sale cada dato (documento y URL)"),
]
# Columna de la plantilla -> columna de la tabla contrataciones
A_TABLA = {"numero_contratacion": "numero", "fuente_contratacion": "fuente", "codigo_obra_externo": "codigo_obra",
           "ofertas_recibidas": "ofertas", "monto_obra_usd_ereporting": "monto_obra_usd", "fecha_entrega_real": "fecha_entrega",
           "estado_ereporting": "estado_oficial"}
DATOS = ["fuente", "codigo_obra", "contratista", "ofertas", "monto_adjudicado", "moneda", "monto_obra_usd",
         "monto_presupuestado", "moneda_presupuesto", "procesos_fracasados", "fecha_adjudicacion", "fecha_inicio",
         "plazo_dias", "fecha_fin_prevista", "fecha_entrega", "estado_oficial", "notas", "fuentes"]


class ErrorContratacion(ErrorContratista):
    """Dato inválido en la carga: el mensaje se muestra tal cual (las rutas responden 400)."""


def plantilla():
    """CSV de la plantilla con la fila de ejemplo de Limoncito (los datos verificables de docs/fuentes_datos_gobierno.md)."""
    cab = ",".join(c for c, _, _ in COLUMNAS)
    ejemplo = ('P-001,2024LPI-0026-PROERI-MEP,E-PROERI,MEP-CE-029,Constructora Navarro y Avilés S.A.,1,6506399999.98,CRC,'
               '12858498.02,10305519.58,USD,1,2025-04-02,2025-08-30,,2026-11-19,2026-11-18,Finalizado,'
               '"Primer intento 2024LPI-0002 fracasado","Notificación de adjudicación E-PROERI; E-Reporting MEP; PGA BCIE 2317"')
    return cab + "\n" + ejemplo + "\n"


# ---------- lectura y validación de valores ----------
def monto(v, campo):
    """Monto con formatos de Costa Rica: '6 506 399 999,98', '5.879.842,80', '1,387,550,120.00' o número. None si vacío."""
    if _vacio(v): return None
    if isinstance(v, (int, float)): return float(v)
    s = re.sub(r"[\s ₡$]|CRC|USD|US", "", str(v), flags=re.I)
    if "," in s and "." in s:   # el separador que aparece al final es el decimal
        s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    elif "," in s:
        s = s.replace(",", ".") if len(s) - s.rfind(",") - 1 in (1, 2) else s.replace(",", "")   # coma decimal o de miles
    elif s.count(".") > 1: s = s.replace(".", "")    # 5.879.842 (puntos de miles)
    try: x = float(s)
    except ValueError: raise ErrorContratacion(f"{campo}: monto no válido ({v})") from None
    if x < 0: raise ErrorContratacion(f"{campo}: no puede ser negativo")
    return x


def fecha(v, campo):
    """AAAA-MM-DD, DD/MM/AAAA o fecha de Excel -> texto ISO. None si vacío."""
    if _vacio(v): return None
    if isinstance(v, datetime): return v.date().isoformat()
    if isinstance(v, date): return v.isoformat()
    s = _txt(v)[:10]
    for formato in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try: return datetime.strptime(s, formato).date().isoformat()
        except ValueError: pass
    raise ErrorContratacion(f"{campo}: fecha no válida ({v}); use AAAA-MM-DD")


def entero(v, campo):
    if _vacio(v): return None
    try: x = float(str(v).replace(",", "."))
    except ValueError: raise ErrorContratacion(f"{campo}: debe ser un número entero") from None
    if x < 0 or x != int(x): raise ErrorContratacion(f"{campo}: debe ser un número entero, cero o mayor")
    return int(x)


def _sin_tildes(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


def validar_fila(f):
    """Fila de la plantilla (dict con columnas normalizadas) -> dict con los nombres de la tabla, validado."""
    pid = _txt(f.get("project_id")).upper()
    if not proyectos.obtener(pid): raise ErrorContratacion(f"project_id: no existe la obra {pid or '(vacío)'} en dIAra")
    numero = _txt(f.get("numero_contratacion"))
    if not numero: raise ErrorContratacion("numero_contratacion: dato obligatorio")
    fuente = next((x for x in FUENTES if _sin_tildes(x) == _sin_tildes(_txt(f.get("fuente_contratacion")))), None)
    if not fuente: raise ErrorContratacion(f"fuente_contratacion: use {', '.join(FUENTES)}")
    x = dict(project_id=pid, numero=numero, fuente=fuente)
    for col in ("codigo_obra_externo", "contratista", "estado_ereporting", "notas", "fuentes"):
        x[A_TABLA.get(col, col)] = _txt(f.get(col))[:2000] or None
    for col, mon in (("moneda", "monto_adjudicado"), ("moneda_presupuesto", "monto_presupuestado")):
        m = _txt(f.get(col)).upper() or None
        if m and m not in MONEDAS: raise ErrorContratacion(f"{col}: use CRC o USD")
        x[col] = m
    x["monto_adjudicado"] = monto(f.get("monto_adjudicado"), "monto_adjudicado")
    x["monto_obra_usd"] = monto(f.get("monto_obra_usd_ereporting"), "monto_obra_usd_ereporting")
    x["monto_presupuestado"] = monto(f.get("monto_presupuestado"), "monto_presupuestado")
    if x["monto_adjudicado"] is not None and not x["moneda"]: raise ErrorContratacion("moneda: indique CRC o USD del monto adjudicado")
    if x["monto_presupuestado"] is not None and not x["moneda_presupuesto"]: raise ErrorContratacion("moneda_presupuesto: indique CRC o USD")
    x["ofertas"] = entero(f.get("ofertas_recibidas"), "ofertas_recibidas")
    x["procesos_fracasados"] = entero(f.get("procesos_fracasados"), "procesos_fracasados") or 0
    x["plazo_dias"] = entero(f.get("plazo_dias"), "plazo_dias")
    for col in ("fecha_adjudicacion", "fecha_inicio", "fecha_fin_prevista", "fecha_entrega_real"):
        x[A_TABLA.get(col, col)] = fecha(f.get(col), col)
    if x["fecha_inicio"] and x["fecha_fin_prevista"] and x["fecha_fin_prevista"] < x["fecha_inicio"]:
        raise ErrorContratacion("fecha_fin_prevista: no puede ser anterior a fecha_inicio")
    return x


# ---------- carga ----------
def cargar(nombre, data, usuario, metodo="plantilla"):
    """Carga la plantilla. Crea o actualiza cada (obra, número) y registra cada cambio. Todo o nada: si una fila tiene
    un error, no se guarda ninguna y se informa la fila. Devuelve {nuevas, actualizadas, sin_cambios, filas}."""
    df = leer_tabla(nombre, data, [c for c, oblig, _ in COLUMNAS if oblig])
    return cargar_filas(df.to_dict("records"), usuario, metodo, primera=2)   # fila 1 = encabezados


def cargar_filas(registros, usuario, metodo, primera=1):
    """Carga filas con las columnas de la plantilla (dicts). La usan la plantilla y la consulta a la fuente oficial."""
    filas = []
    for n, f in enumerate(registros, start=primera):
        try: filas.append(validar_fila(f))
        except ErrorContratista as e: raise ErrorContratacion(f"Fila {n}: {e}") from None
    res = dict(nuevas=0, actualizadas=0, sin_cambios=0, filas=len(filas))
    with closing(store._c()) as c, c:   # una sola transacción
        c.row_factory = sqlite3.Row
        for x in filas:
            previa = c.execute("SELECT * FROM contrataciones WHERE project_id=? AND numero=?", (x["project_id"], x["numero"])).fetchone()
            if previa is None:
                cur = c.execute(f"INSERT INTO contrataciones(project_id, numero, {', '.join(DATOS)}, metodo, cargado_por) "
                                f"VALUES(?,?,{','.join('?' * len(DATOS))},?,?)",
                                (x["project_id"], x["numero"], *[x[k] for k in DATOS], metodo, usuario))
                c.execute("INSERT INTO contrataciones_cambios(contratacion_id, campo, antes, despues, metodo, usuario) VALUES(?,?,?,?,?,?)",
                          (cur.lastrowid, "(alta)", None, x["numero"], metodo, usuario))
                res["nuevas"] += 1
                continue
            cambios = [(k, previa[k], x[k]) for k in DATOS if str(previa[k] if previa[k] is not None else "") != str(x[k] if x[k] is not None else "")]
            if not cambios: res["sin_cambios"] += 1; continue
            c.executemany("INSERT INTO contrataciones_cambios(contratacion_id, campo, antes, despues, metodo, usuario) VALUES(?,?,?,?,?,?)",
                          [(previa["id"], k, None if a is None else str(a), None if b is None else str(b), metodo, usuario) for k, a, b in cambios])
            # Un dato verificado que cambia vuelve a "Propuesto": alguien tiene que mirar el valor nuevo
            c.execute(f"UPDATE contrataciones SET {', '.join(k + '=?' for k in DATOS)}, metodo=?, cargado_por=?, cargado=CURRENT_TIMESTAMP, "
                      "revision='Propuesto', revisado_por=NULL, revisado=NULL WHERE id=?", (*[x[k] for k in DATOS], metodo, usuario, previa["id"]))
            res["actualizadas"] += 1
    return res


def listar(pid):
    """Procedimientos de una obra (más recientes primero), con la cantidad de cambios registrados."""
    return store._filas("""SELECT k.*, (SELECT count(*) FROM contrataciones_cambios c WHERE c.contratacion_id=k.id) cambios
                           FROM contrataciones k WHERE project_id=? ORDER BY coalesce(fecha_adjudicacion, cargado) DESC""", (pid,))


def historial(pid, cid):
    """Cambios de un procedimiento (más recientes primero). [] si no es de esa obra."""
    return store._filas("""SELECT c.* FROM contrataciones_cambios c JOIN contrataciones k ON k.id=c.contratacion_id
                           WHERE k.project_id=? AND c.contratacion_id=? ORDER BY c.id DESC""", (pid, cid))


def verificar(pid, cid, usuario, verificado=True):
    """Una persona revisó el procedimiento contra sus fuentes (o lo devuelve a "Propuesto"). False si no existe."""
    estado = "Verificado" if verificado else "Propuesto"
    with closing(store._c()) as c, c:
        cur = c.execute("UPDATE contrataciones SET revision=?, revisado_por=?, revisado=CURRENT_TIMESTAMP WHERE id=? AND project_id=?",
                        (estado, usuario, cid, pid))
        if cur.rowcount: c.execute("INSERT INTO contrataciones_cambios(contratacion_id, campo, antes, despues, metodo, usuario) VALUES(?,?,?,?,?,?)",
                                   (cid, "revision", None, estado, "revision", usuario))
    return cur.rowcount > 0


# ---------- alertas K-xx ----------
def _f(iso):
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}" if iso else "?"


def _dinero(v, moneda):
    """US$12 858 498 / ₡6 506 400 000: mismo formato que la ficha del panel."""
    return {"USD": "US$", "CRC": "₡"}.get(moneda, f"{moneda} ") + f"{v:,.0f}".replace(",", " ")


def alertas(p, lista=None):
    """Alertas de contratación de una obra (p = proyecto). Solo con procedimientos VERIFICADOS (ver docstring)."""
    out = []
    for k in [x for x in (lista if lista is not None else listar(p["id"])) if x["revision"] == "Verificado"]:
        n = k["numero"]
        if k["ofertas"] == 1:
            out.append(dict(codigo="K-01", gravedad="MEDIA", periodo=n, clave=f"{n}|K-01",
                descripcion=f"La licitación {n} recibió una sola oferta ({k['contratista'] or 'adjudicatario sin registrar'}): no hubo competencia.",
                regla="Ofertas recibidas = 1"))
        # K-02: se compara en la misma moneda. Prioridad: monto de la obra en USD (E-Reporting) contra presupuesto en USD;
        # si no, monto adjudicado contra presupuesto si las monedas coinciden.
        base, mb = k["monto_presupuestado"], k["moneda_presupuesto"]
        real, mr = ((k["monto_obra_usd"], "USD") if k["monto_obra_usd"] and mb == "USD" else (k["monto_adjudicado"], k["moneda"]))
        if base and real and mb == mr:
            pct = 100 * (real - base) / base
            if pct > U["sobrecosto_pct"]:
                out.append(dict(codigo="K-02", gravedad="ALTA" if pct >= 2 * U["sobrecosto_pct"] else "MEDIA", periodo=n, clave=f"{n}|K-02",
                    descripcion=f"El monto de la obra ({_dinero(real, mr)}) supera en {pct:.0f} % el presupuesto base ({_dinero(base, mb)}).",
                    regla=f"Monto / presupuesto base > +{U['sobrecosto_pct']} %"))
        # K-03: la fecha de fin prevista se corrió hacia adelante (último cambio registrado de ese campo)
        mov = store._filas("""SELECT antes, despues, fecha, metodo FROM contrataciones_cambios WHERE contratacion_id=? AND campo='fecha_fin_prevista'
                              AND antes IS NOT NULL AND despues IS NOT NULL ORDER BY id DESC LIMIT 1""", (k["id"],))
        if mov and mov[0]["despues"] > mov[0]["antes"]:
            m = mov[0]; dias = (date.fromisoformat(m["despues"]) - date.fromisoformat(m["antes"])).days
            out.append(dict(codigo="K-03", gravedad="ALTA" if dias >= 90 else "MEDIA", periodo=f"{_f(m['antes'])} → {_f(m['despues'])}", clave=f"{n}|K-03|{m['despues']}",
                descripcion=f"La fecha de fin prevista de {n} se corrió {dias} días: del {_f(m['antes'])} al {_f(m['despues'])} "
                            f"(cambio registrado el {_f(m['fecha'][:10])}, por {m['metodo']}).",
                regla="Fecha de fin prevista posterior a la anterior"))
        if (k["procesos_fracasados"] or 0) > 0:
            out.append(dict(codigo="K-04", gravedad="MEDIA", periodo=n, clave=f"{n}|K-04",
                descripcion=f"Antes de {n} hubo {k['procesos_fracasados']} licitación(es) fracasada(s) para esta obra.",
                regla="Procesos fracasados >= 1"))
        oficial = _sin_tildes(k["estado_oficial"] or "")
        terminada = bool(k["fecha_entrega"]) or any(t in oficial for t in TERMINADA)
        if terminada and p.get("estado") in proyectos.ACTIVOS:
            out.append(dict(codigo="K-05", gravedad="ALTA", periodo=_f(k["fecha_entrega"]) if k["fecha_entrega"] else k["estado_oficial"], clave=f"{n}|K-05",
                descripcion=f"La fuente oficial ({k['fuente']}) da la obra por terminada" + (f" (entregada el {_f(k['fecha_entrega'])})" if k["fecha_entrega"] else "") +
                            f", pero en dIAra sigue «{p['estado']}». Si se confirma, ciérrela en Administración: así dejan de correr las alertas de cámara.",
                regla="Estado oficial terminado y obra activa en dIAra"))
        elif not terminada and oficial and p.get("estado") in ("Finalizado", "Cancelado"):
            out.append(dict(codigo="K-05", gravedad="MEDIA", periodo=k["estado_oficial"], clave=f"{n}|K-05",
                descripcion=f"En dIAra la obra está «{p['estado']}», pero la fuente oficial ({k['fuente']}) la reporta «{k['estado_oficial']}».",
                regla="Obra cerrada en dIAra y activa según la fuente oficial"))
    return out
