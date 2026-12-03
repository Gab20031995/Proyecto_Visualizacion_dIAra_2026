"""Zona de la obra por cámara: solo cuenta lo que la IA detecta DENTRO del área de la obra.

Por qué: el detector (YOLO11, src/ia/actividad.py) cuenta todo lo que aparece en la foto. En el Puente María Aguilar
la cámara ve la Ruta 2: 3187 de 3250 fotos tenían «vehículos», casi todos del tránsito, y el panel mostraba
«Maquinaria: sí». Con la zona, una persona o un vehículo cuenta solo si su PUNTO DE APOYO (centro del borde inferior
de la caja: los pies de la persona, las ruedas del vehículo) cae dentro del polígono que dibuja el administrador.

Cómo se guarda: proyectos.zona_obra = JSON [[x, y], ...] en proporciones de la foto (0 a 1), así no depende de la
resolución. Las cajas originales de cada foto (ia_actividad.cajas) NUNCA se tocan: aplicar() recalcula los conteos
desde ellas, por lo que la zona se puede cambiar o quitar y volver a aplicar sin correr el detector otra vez.
Después de recalcular se vuelve a publicar la obra (src/etl/publicar.py): fotos del panel y registro diario."""
import json
from contextlib import closing
from PIL import Image
from config import DATA_DIR
from src import store


class ErrorZona(ValueError):
    """Zona inválida; el mensaje se muestra en Administración."""


def leer(pid):
    """Polígono de la obra [[x, y], ...] (0-1) o None si no se definió."""
    f = store._filas("SELECT zona_obra FROM proyectos WHERE id=?", (pid,))
    return json.loads(f[0]["zona_obra"]) if f and f[0]["zona_obra"] else None


def guardar(pid, puntos):
    """Guarda el polígono (3 a 60 puntos dentro de la foto) o lo borra con puntos vacíos/None."""
    if puntos:
        if not 3 <= len(puntos) <= 60: raise ErrorZona("La zona necesita entre 3 y 60 puntos.")
        try: puntos = [[round(float(x), 4), round(float(y), 4)] for x, y in puntos]
        except (TypeError, ValueError): raise ErrorZona("Puntos inválidos.") from None
        if any(not (0 <= x <= 1 and 0 <= y <= 1) for x, y in puntos): raise ErrorZona("Todos los puntos deben estar dentro de la foto.")
    with closing(store._c()) as c, c:
        c.execute("UPDATE proyectos SET zona_obra=?, actualizado=CURRENT_TIMESTAMP WHERE id=?", (json.dumps(puntos) if puntos else None, pid))


def dentro(x, y, poligono):
    """¿El punto (x, y), en proporciones 0-1, está dentro del polígono? (regla del rayo: cuenta cruces de bordes)."""
    adentro, n = False, len(poligono)
    for i in range(n):
        (x1, y1), (x2, y2) = poligono[i], poligono[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            adentro = not adentro
    return adentro


def apoyo(caja, ancho, alto):
    """Punto de apoyo de una caja [x1, y1, x2, y2] en píxeles: centro del borde inferior, en proporciones 0-1."""
    return ((caja[0] + caja[2]) / 2 / ancho, caja[3] / alto)


def _iou(a, b):
    """Superposición de dos cajas [x1, y1, x2, y2]: área común / área total (0 = separadas, 1 = idénticas)."""
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1])); i = ix * iy
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i
    return i / u if u > 0 else 0


def sin_duplicados(cajas, umbral=0.5):
    """Quita las cajas repetidas: el detector a veces marca dos veces el mismo objeto con cajas casi iguales (en
    Limoncito, una persona contada como 2). De dos cajas de la misma clase que se superponen más del umbral, queda la
    de mayor confianza. Igual que config.IA["iou"] al detectar, pero sirve para las cajas ya guardadas."""
    quedan = []
    for d in sorted(cajas, key=lambda x: -(x.get("conf") or 0)):
        if not any(q["clase"] == d["clase"] and _iou(q["caja"], d["caja"]) > umbral for q in quedan): quedan.append(d)
    return quedan


def contar(cajas, ancho, alto, poligono):
    """(personas, vehículos) de una foto, sin cajas repetidas y contando solo lo que cae en la zona (o todo, sin zona)."""
    ok = [d for d in sin_duplicados(cajas) if not poligono or dentro(*apoyo(d["caja"], ancho, alto), poligono)]
    return sum(d["clase"] == "persona" for d in ok), sum(d["clase"] == "vehiculo" for d in ok)


def foto_muestra(pid):
    """Foto de referencia para dibujar la zona: la de la última semana con fotos que tiene más detecciones.
    {url, ancho, alto, cajas: [{clase, caja}]} o None. url sirve con la sesión (routes/auditor.py, /camara)."""
    f = store._filas("""SELECT e.fecha, e.archivo, e.ruta_curada, a.cajas, a.personas + a.vehiculos n FROM ia_actividad a
        JOIN etl_imagenes e ON e.drive_id=a.drive_id WHERE a.project_id=? AND e.ruta_curada IS NOT NULL
          AND e.fecha >= (SELECT date(max(fecha), '-7 day') FROM ia_actividad WHERE project_id=?)
        ORDER BY length(a.cajas) DESC LIMIT 1""", (pid, pid))
    if not f: return None
    f = f[0]
    with Image.open(DATA_DIR / f["ruta_curada"]) as im: ancho, alto = im.size
    return dict(url=f"/camara/{pid}/{f['fecha']}_{f['archivo']}", ancho=ancho, alto=alto,
                cajas=[dict(clase=d["clase"], caja=d["caja"]) for d in json.loads(f["cajas"] or "[]")])


def aplicar(pid, publicar=True):
    """Recalcula personas y vehículos de todas las fotos de la obra desde sus cajas, con la zona vigente (o sin zona),
    y vuelve a publicar la obra. Devuelve {fotos, antes, despues} con los totales de fotos con personas y con vehículos."""
    poligono = leer(pid)
    filas = store._filas("""SELECT a.drive_id, a.cajas, a.personas, a.vehiculos, e.ruta_curada FROM ia_actividad a
        JOIN etl_imagenes e ON e.drive_id=a.drive_id WHERE a.project_id=? AND e.ruta_curada IS NOT NULL""", (pid,))
    antes = dict(con_personas=sum((f["personas"] or 0) > 0 for f in filas), con_vehiculos=sum((f["vehiculos"] or 0) > 0 for f in filas))
    tam, cambios = {}, []
    for f in filas:
        ruta = DATA_DIR / f["ruta_curada"]
        if ruta.parent not in tam:   # misma cámara y misma rotación: el tamaño se repite; se lee una vez por carpeta
            with Image.open(ruta) as im: tam[ruta.parent] = im.size
        p, v = contar(json.loads(f["cajas"] or "[]"), *tam[ruta.parent], poligono)
        cambios.append((p, v, f["drive_id"]))
    with closing(store._c()) as c, c:
        c.executemany("UPDATE ia_actividad SET personas=?, vehiculos=? WHERE drive_id=?", cambios)
    despues = dict(con_personas=sum(p > 0 for p, _, _ in cambios), con_vehiculos=sum(v > 0 for _, v, _ in cambios))
    if publicar:
        from src.etl import publicar as pub
        pub.publicar(pid)
    return dict(fotos=len(filas), zona=bool(poligono), antes=antes, despues=despues)
