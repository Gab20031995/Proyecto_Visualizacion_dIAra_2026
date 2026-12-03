"""Validación humana de lo que detecta la IA (ítem IA-06 del backlog, versión mínima).

En el visor de fotos del panel, el auditor marca si la detección de esa foto es correcta o no, y por qué. Sirve para:
  - saber cuánto acierta la IA con datos reales (precisión validada), en lugar de suponerlo;
  - dejar fotos etiquetadas para entrenar más adelante un detector propio de la obra.
Una validación por persona y foto (si vuelve a validar, se reemplaza). Tabla: validaciones_ia (src/store.py)."""
from contextlib import closing
from src import store

MOTIVOS = ["Hay personas que no detectó", "Detectó personas que no hay", "Contó vehículos ajenos a la obra (tránsito)",
           "No detectó maquinaria o vehículos de la obra", "Otro"]


class ErrorValidacion(ValueError):
    pass


def guardar(pid, archivo, correcta, motivo, usuario):
    if not correcta and motivo not in MOTIVOS: raise ErrorValidacion("Indique qué está mal en la detección.")
    from src import proyectos   # fotos de la tabla imagenes o de la carpeta de la obra (obras de ejemplo, sintéticas)
    if "/" in archivo or "\\" in archivo or not (store._filas("SELECT 1 FROM imagenes WHERE project_id=? AND archivo=?", (pid, archivo))
                                                  or (proyectos.carpeta(pid) / "camara" / archivo).is_file()):
        raise ErrorValidacion("La foto no es de esta obra.")
    with closing(store._c()) as c, c:
        c.execute("""INSERT INTO validaciones_ia(project_id, archivo, correcta, motivo, usuario) VALUES(?,?,?,?,?)
                     ON CONFLICT(project_id, archivo, usuario) DO UPDATE SET correcta=excluded.correcta, motivo=excluded.motivo,
                     fecha=CURRENT_TIMESTAMP""", (pid, archivo, int(bool(correcta)), None if correcta else motivo, usuario))


def de_foto(pid, archivo):
    return store._filas("SELECT correcta, motivo, usuario, fecha FROM validaciones_ia WHERE project_id=? AND archivo=? ORDER BY fecha DESC", (pid, archivo))


def resumen(pid):
    """{fotos, correctas, pct, por_motivo: {motivo: n}}: cuánto acierta la IA según lo validado en esta obra.
    Si varias personas validaron la misma foto, cuenta la última validación."""
    filas = store._filas("""SELECT v.correcta, v.motivo FROM validaciones_ia v WHERE v.project_id=? AND v.fecha =
        (SELECT max(fecha) FROM validaciones_ia w WHERE w.project_id=v.project_id AND w.archivo=v.archivo)""", (pid,))
    n, ok = len(filas), sum(f["correcta"] for f in filas)
    por = {}
    for f in filas:
        if not f["correcta"]: por[f["motivo"]] = por.get(f["motivo"], 0) + 1
    return dict(fotos=n, correctas=ok, pct=round(100 * ok / n) if n else None, por_motivo=por, motivos=MOTIVOS)
