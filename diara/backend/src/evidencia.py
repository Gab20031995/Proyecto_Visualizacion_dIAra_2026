"""Evidencia de una alerta: los días y las fotos que la respaldan (botón «Ver evidencia» del panel de la obra).

El auditor necesita sustentar en su informe lo que dice una alerta; esto elige, según la regla, qué días de fotos
mostrar y lo explica en una frase. Usa la `clave` y el `periodo` que guarda cada alerta (src/ciclo_alertas.py):

    Episodio con fecha de inicio (A-01, A-05, C-03, C-04, S-04): ese día y los siguientes con fotos (hasta 3).
    Un día puntual (A-02, A-04): ese día.
    Cambio de encuadre (S-03): el último día con fotos ANTES del cambio y el día del cambio (antes / después).
    Cámara sin fotos o atrasada (S-06, S-01): el último día que llegaron fotos.
    Alertas «vigentes» sin fecha (A-03, C-01, C-02, C-05, C-06, S-02, S-05): los últimos 3 días con fotos.
    Contratación (K-xx): no hay fotos; la evidencia es el procedimiento y su fuente oficial (sección Contratación).

De cada día se devuelven hasta FOTOS_POR_DIA fotos repartidas en la jornada (no todas: con 130 fotos por día el
auditor necesita una muestra, y desde el calendario puede ver el día completo)."""
from src import imagenes, ciclo_alertas, store

FOTOS_POR_DIA = 6
EPISODIO = ("A-01", "A-05", "C-03", "C-04", "S-04")
PUNTUAL = ("A-02", "A-04")


def _dias_con_fotos(pid):
    return [r["fecha"] for r in store._filas("SELECT DISTINCT fecha FROM imagenes WHERE project_id=? ORDER BY fecha", (pid,))] or \
           sorted({str(i["fecha"]) for i in imagenes.listar(pid, 200)})   # obras de ejemplo: fotos sintéticas (indice.csv)


def _muestra(pid, fecha):
    ims = imagenes.listar(pid, 200, fecha)
    k = min(FOTOS_POR_DIA, len(ims))
    elegidas = [ims[round(i * (len(ims) - 1) / max(k - 1, 1))] for i in range(k)] if k else []
    return dict(fecha=fecha, total=len(ims), fotos=[dict(archivo=i["archivo"], fecha=str(i["fecha"]), hora=str(i["hora"]), url=i["url"],
                                                          personas=i.get("personas")) for i in elegidas])


def de_alerta(pid, alerta_id):
    """{codigo, descripcion, explicacion, dias: [{fecha, total, fotos}], contratacion: bool} o None si no es de la obra."""
    a = next((x for x in ciclo_alertas.listar(pid) if x["id"] == alerta_id), None)
    if not a: return None
    cod, clave = a["codigo"], str(a["clave"] or "")
    out = dict(codigo=cod, descripcion=a["descripcion"], periodo=a["periodo"], dias=[], contratacion=cod.startswith("K-"))
    if out["contratacion"]:
        out["explicacion"] = "Esta alerta sale de los datos oficiales del procedimiento de contratación, no de las fotos: la evidencia es el procedimiento y su fuente."
        return out
    dias = _dias_con_fotos(pid)
    if not dias:
        out["explicacion"] = "La cámara de esta obra todavía no envió ninguna foto."
        return out
    fecha = clave[:10] if len(clave) >= 10 and clave[4] == "-" else None
    if fecha and cod in EPISODIO:
        elegidos = [d for d in dias if d >= fecha][:3]
        out["explicacion"] = "Días del episodio que generó la alerta (desde que empezó, hasta 3 días con fotos)."
    elif fecha and cod in PUNTUAL:
        elegidos = [d for d in dias if d == fecha]
        out["explicacion"] = "El día en que se detectó."
    elif fecha and cod == "S-03":
        antes = [d for d in dias if d < fecha][-1:]
        elegidos = antes + [d for d in dias if d == fecha]
        out["explicacion"] = "Antes y después del cambio de encuadre: compare los bordes fijos (columnas, postes, horizonte)."
    elif fecha and cod in ("S-06", "S-01"):
        elegidos = [d for d in dias if d <= fecha][-1:]
        out["explicacion"] = "Las últimas fotos que llegaron: desde entonces la cámara no envía."
    else:
        elegidos = dias[-3:]
        out["explicacion"] = "La alerta describe la situación vigente: últimos 3 días con fotos."
    out["dias"] = [_muestra(pid, d) for d in elegidos]
    return out
