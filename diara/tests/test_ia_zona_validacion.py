"""Pruebas de tres mejoras del análisis de la IA:
    - zona de la obra (src/ia/zona.py): solo cuenta lo que cae dentro; es reversible y no vuelve a correr el detector
    - antes y después (src/antes_despues.py): fotos a la misma hora separadas por N días
    - validación humana de la detección (src/validacion_ia.py): precisión validada por obra
No corren el detector (YOLO): usan cajas ya guardadas. Base temporal de conftest.py (nunca data/)."""
import itertools, json
from contextlib import closing
import pytest
from PIL import Image
from config import DATA_DIR
from src import antes_despues, etl, proyectos, store, validacion_ia
from src.ia import actividad, zona
from conftest import AUDITORA

_n = itertools.count(1)


def obra():
    return proyectos.crear(dict(nombre=f"Obra IA {next(_n)}", institucion="MEP", provincia="Limón", canton="Limón",
                                lat=9.98, lng=-83.04, estado="En ejecución"))


# ---------- zona de la obra ----------
def test_dentro_y_punto_de_apoyo():
    cuadro = [[0, 0], [0.5, 0], [0.5, 0.5], [0, 0.5]]   # cuarto superior izquierdo
    assert zona.dentro(0.25, 0.25, cuadro) and not zona.dentro(0.75, 0.25, cuadro)
    assert zona.apoyo([100, 100, 300, 500], 1000, 1000) == (0.2, 0.5)        # centro del borde inferior


def test_contar_solo_lo_que_cae_en_la_zona():
    cajas = [dict(clase="persona", caja=[10, 10, 30, 40]), dict(clase="vehiculo", caja=[600, 600, 800, 700])]
    assert zona.contar(cajas, 1000, 1000, None) == (1, 1)                    # sin zona: todo
    assert zona.contar(cajas, 1000, 1000, [[0, 0], [0.5, 0], [0.5, 0.5], [0, 0.5]]) == (1, 0)   # el vehículo queda fuera


def test_guardar_valida_la_zona():
    pid = obra()
    with pytest.raises(zona.ErrorZona): zona.guardar(pid, [[0, 0], [1, 1]])            # menos de 3 puntos
    with pytest.raises(zona.ErrorZona): zona.guardar(pid, [[0, 0], [1.2, 0], [1, 1]])  # fuera de la foto
    zona.guardar(pid, [[0, 0], [1, 0], [0, 1]]); assert zona.leer(pid) == [[0, 0], [1, 0], [0, 1]]
    zona.guardar(pid, None); assert zona.leer(pid) is None


def test_aplicar_recalcula_desde_las_cajas_y_es_reversible():
    pid = obra(); etl.preparar(); actividad.preparar()
    rel = f"etl/prueba_zona/{pid}.jpg"; (DATA_DIR / rel).parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (1000, 1000)).save(DATA_DIR / rel)
    cajas = [dict(clase="persona", conf=0.9, caja=[10, 10, 30, 40]), dict(clase="vehiculo", conf=0.9, caja=[600, 600, 800, 700])]
    with closing(store._c()) as c, c:
        c.execute("INSERT INTO etl_imagenes(drive_id, project_id, fecha, hora, archivo, ruta_curada) VALUES(?,?,?,?,?,?)",
                  (f"d-{pid}", pid, "2026-03-10", "10:00", "f.jpg", rel))
        c.execute("INSERT INTO ia_actividad(drive_id, project_id, fecha, hora, modelo, personas, vehiculos, cajas) VALUES(?,?,?,?,?,?,?,?)",
                  (f"d-{pid}", pid, "2026-03-10", "10:00", "yolo11s", 1, 1, json.dumps(cajas)))
    zona.guardar(pid, [[0, 0], [0.5, 0], [0.5, 0.5], [0, 0.5]])
    r = zona.aplicar(pid, publicar=False)
    assert r["antes"]["con_vehiculos"] == 1 and r["despues"]["con_vehiculos"] == 0 and r["despues"]["con_personas"] == 1
    zona.guardar(pid, None)
    assert zona.aplicar(pid, publicar=False)["despues"]["con_vehiculos"] == 1   # sin zona vuelve a contar todo
    assert json.loads(store._filas("SELECT cajas FROM ia_actividad WHERE drive_id=?", (f"d-{pid}",))[0]["cajas"]) == cajas   # cajas intactas


# ---------- antes y después ----------
def _fotos(pid, dias):
    with closing(store._c()) as c, c:
        c.executemany("INSERT INTO imagenes(project_id, archivo, fecha, hora) VALUES(?,?,?,?)",
                      [(pid, f"{d}_{h}.jpg", d, f"{h:02d}:00") for d in dias for h in (8, 12, 15)])


def test_antes_y_despues_misma_hora_y_tolerancia():
    pid = obra(); _fotos(pid, ["2026-03-01", "2026-03-09", "2026-03-15"])
    r = antes_despues.comparar(pid, 7)
    assert r["despues"]["fecha"] == "2026-03-15" and r["despues"]["hora"] == "12:00"
    assert r["antes"]["fecha"] == "2026-03-09" and r["antes"]["hora"] == "12:00" and r["separacion_dias"] == 6   # 8 días ±3
    assert antes_despues.comparar(pid, None)["antes"]["fecha"] == "2026-03-01"                                  # desde el inicio
    assert antes_despues.comparar(pid, 60)["antes"] is None                                                       # nada cerca


# ---------- validación humana ----------
def test_validacion_mide_la_precision_y_se_puede_corregir():
    pid = obra(); _fotos(pid, ["2026-03-10"])
    with pytest.raises(validacion_ia.ErrorValidacion): validacion_ia.guardar(pid, "2026-03-10_8.jpg", False, None, "ana")   # falta el motivo
    with pytest.raises(validacion_ia.ErrorValidacion): validacion_ia.guardar(pid, "no_existe.jpg", True, None, "ana")
    validacion_ia.guardar(pid, "2026-03-10_8.jpg", True, None, "ana")
    validacion_ia.guardar(pid, "2026-03-10_12.jpg", False, validacion_ia.MOTIVOS[2], "ana")
    r = validacion_ia.resumen(pid)
    assert (r["fotos"], r["correctas"], r["pct"]) == (2, 1, 50) and r["por_motivo"] == {validacion_ia.MOTIVOS[2]: 1}
    validacion_ia.guardar(pid, "2026-03-10_12.jpg", True, None, "ana")   # la misma persona corrige: no se duplica
    assert validacion_ia.resumen(pid)["pct"] == 100


def test_validar_por_api_requiere_acceso_a_la_obra(cliente, entrar):
    c = cliente(); entrar(c, *AUDITORA)   # Ana: solo P-001
    pid = obra(); _fotos(pid, ["2026-03-10"])
    assert c.post(f"/api/auditor/{pid}/validaciones", json={"archivo": "2026-03-10_8.jpg", "correcta": True}).status_code == 404
    assert c.get("/api/auditor/P-001/validaciones").json()["resumen"]["motivos"] == validacion_ia.MOTIVOS


def test_una_persona_marcada_dos_veces_cuenta_una():
    """Limoncito, 04/06 07:28: el detector marcó la misma persona con dos cajas casi iguales y contaba 2."""
    cajas = [dict(clase="persona", conf=0.413, caja=[809, 943, 837, 1026]), dict(clase="persona", conf=0.377, caja=[808, 941, 848, 1026]),
             dict(clase="persona", conf=0.6, caja=[100, 100, 130, 180])]
    assert zona.contar(cajas, 1600, 1200, None) == (2, 0)
    assert [d["conf"] for d in zona.sin_duplicados(cajas)] == [0.6, 0.413]   # queda la de mayor confianza


def test_detector_combina_los_dos_modelos(monkeypatch):
    """Maquinaria = unión de YOLO11 (COCO) y YOLO-World: lo que ve uno solo cuenta, y la misma máquina vista por los
    dos (cajas superpuestas) cuenta una vez. Modelos simulados: no hace falta PyTorch."""
    coco = [dict(clase="persona", conf=0.5, caja=[0, 0, 10, 30]), dict(clase="vehiculo", conf=0.4, caja=[100, 100, 200, 160]),
            dict(clase="vehiculo", conf=0.3, caja=[500, 500, 600, 560])]            # compactadora: solo la ve COCO
    mundo = [dict(clase="vehiculo", tipo="truck", conf=0.6, caja=[102, 101, 201, 161]),   # la misma de COCO
             dict(clase="vehiculo", tipo="telehandler", conf=0.21, caja=[300, 300, 420, 380])]  # solo YOLO-World
    monkeypatch.setattr(actividad, "_preparada", lambda ruta: None)
    monkeypatch.setattr(actividad, "detectar_personas", lambda m, im: coco)
    monkeypatch.setattr(actividad, "detectar_maquinaria", lambda m, im: mundo)
    dets = actividad.detectar((None, None), "foto.jpg")
    assert zona.contar(dets, 1000, 1000, None) == (1, 3)
    assert {d.get("tipo") for d in dets if d["clase"] == "vehiculo"} == {"truck", "telehandler", None}


# ---------- maquinaria en el registro diario (src/etl/publicar.py) ----------
def _dia_con_vehiculos(pid, fecha, vehiculos):
    """Fotos aptas de un día en la jornada, una por valor de `vehiculos` (cuántos vio la IA en esa foto)."""
    with closing(store._c()) as c, c:
        for i, v in enumerate(vehiculos):
            did = f"m-{pid}-{fecha}-{i}"; hora = f"{9 + i:02d}:00"
            c.execute("""INSERT INTO etl_imagenes(drive_id, project_id, origen, fecha, hora, archivo, ruta_local, curada, apta_ia)
                         VALUES(?,?,?,?,?,?,?,?,1)""", (did, pid, "camara", fecha, hora, f"{did}.jpg", "x", "x"))
            c.execute("INSERT INTO ia_actividad(drive_id, project_id, fecha, hora, modelo, personas, vehiculos, cajas) VALUES(?,?,?,?,?,?,?,?)",
                      (did, pid, fecha, hora, "prueba", 0, v, "[]"))


def test_maquinaria_del_dia_nunca_es_no(monkeypatch):
    """2+ fotos con maquinaria: vista y operando = 1. Una sola: sin confirmar. Ninguna: «No detectada». En los dos
    últimos casos operando queda vacío (nunca 0), así no se disparan A-01 ni contradicciones con la bitácora."""
    from config import IA
    from src.etl import publicar
    pid = obra(); etl.preparar(); actividad.preparar()
    _dia_con_vehiculos(pid, "2026-03-10", [1, 2, 0]); _dia_con_vehiculos(pid, "2026-03-11", [0, 1]); _dia_con_vehiculos(pid, "2026-03-12", [0, 0])
    publicar._diario(pid)
    import pandas as pd
    from config import OBRAS_DIR
    d = pd.read_csv(OBRAS_DIR / pid / "diario.csv").set_index("fecha")
    assert d.loc["2026-03-10", "maquinaria"] == "Vista en 2 de 3 fotos" and d.loc["2026-03-10", "maquinaria_operando"] == 1
    assert d.loc["2026-03-11", "maquinaria"] == "Vista en 1 foto (sin confirmar)" and pd.isna(d.loc["2026-03-11", "maquinaria_operando"])
    assert d.loc["2026-03-12", "maquinaria"] == "No detectada" and pd.isna(d.loc["2026-03-12", "maquinaria_operando"])
    # Cámara que ve una vía pública y sin zona dibujada: no se publica maquinaria (serían autos del tránsito)
    monkeypatch.setitem(IA, "maquinaria_requiere_zona", [pid])
    publicar._diario(pid)
    d = pd.read_csv(OBRAS_DIR / pid / "diario.csv")
    assert d.maquinaria.isna().all() and d.maquinaria_operando.isna().all()
