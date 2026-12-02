"""Antes y después: dos fotos de la misma cámara, a la misma hora del día, separadas por N días.

Es la evidencia visual de avance más directa (no depende de la IA): si la obra avanzó, se ve. Se elige la foto
«después» del último día con fotos, la más cercana al mediodía (luz pareja), y la foto «antes» del día con fotos más
cercano a N días atrás (hasta ±3 días de tolerancia), a la hora más parecida. Con dias=None, «antes» es el primer día
con fotos de la obra (desde el inicio)."""
from datetime import date, timedelta
from src import imagenes, store

TOLERANCIA_DIAS = 3


def _dias(pid):
    d = [r["fecha"] for r in store._filas("SELECT DISTINCT fecha FROM imagenes WHERE project_id=? ORDER BY fecha", (pid,))]
    return d or sorted({str(i["fecha"]) for i in imagenes.listar(pid, 200)})   # obras de ejemplo (fotos sintéticas)


def _min(h): return int(h[:2]) * 60 + int(h[3:5])


def _cerca(pid, fecha, minuto):
    """Foto del día `fecha` más cercana al minuto del día indicado."""
    ims = imagenes.listar(pid, 200, fecha)
    if not ims: return None
    im = min(ims, key=lambda x: abs(_min(str(x["hora"])) - minuto))
    return dict(url=im["url"], archivo=im["archivo"], fecha=str(im["fecha"]), hora=str(im["hora"])[:5], personas=im.get("personas"))


def comparar(pid, dias=7):
    """{despues, antes, separacion_dias, pedido} o None si la obra no tiene fotos suficientes."""
    D = _dias(pid)
    if len(D) < 2: return None
    despues = _cerca(pid, D[-1], 12 * 60)
    if dias is None:
        f_antes = D[0]
    else:
        meta = date.fromisoformat(D[-1]) - timedelta(days=dias)
        cand = [d for d in D[:-1] if abs((date.fromisoformat(d) - meta).days) <= TOLERANCIA_DIAS]
        if not cand: return dict(despues=despues, antes=None, separacion_dias=None, pedido=dias)
        f_antes = min(cand, key=lambda d: abs((date.fromisoformat(d) - meta).days))
    antes = _cerca(pid, f_antes, _min(despues["hora"]))
    return dict(despues=despues, antes=antes, pedido=dias,
                separacion_dias=(date.fromisoformat(despues["fecha"]) - date.fromisoformat(antes["fecha"])).days)
