"""Pruebas de los filtros de la pestaña Imágenes del panel del auditor (src/imagenes.listar y GET /api/auditor/{pid}/imagenes).

Filtros: rango de fechas (desde / hasta, inclusivos) y franja horaria ("jornada" = config.IA["jornada"], 07:00 a
17:00; "fuera" = el resto del día). Usa la base temporal de conftest.py (nunca data/diara.db)."""
import itertools
from contextlib import closing
from src import imagenes, proyectos, store
from conftest import ADMIN

_n = itertools.count(1)
DIAS = ["2026-03-10", "2026-03-11", "2026-03-12"]
HORAS = ["05:30", "07:00", "12:00", "16:59", "17:00", "21:15"]   # incluye los bordes de la jornada


def obra():
    """Obra con una foto por cada hora de HORAS en cada día de DIAS (18 fotos)."""
    pid = proyectos.crear(dict(nombre=f"Obra filtros {next(_n)}", institucion="MEP", provincia="Limón", canton="Limón",
                               lat=9.98, lng=-83.04, estado="En ejecución"))
    with closing(store._c()) as c, c:
        c.executemany("INSERT INTO imagenes(project_id, archivo, fecha, hora) VALUES(?,?,?,?)",
                      [(pid, f"{d}_{h.replace(':', '')}.jpg", d, h) for d in DIAS for h in HORAS])
    return pid


def test_sin_filtros_devuelve_todas():
    assert len(imagenes.listar(obra(), 200)) == 18


def test_rango_de_fechas_es_inclusivo():
    pid = obra()
    assert {i["fecha"] for i in imagenes.listar(pid, 200, desde="2026-03-11")} == {"2026-03-11", "2026-03-12"}
    assert {i["fecha"] for i in imagenes.listar(pid, 200, hasta="2026-03-11")} == {"2026-03-10", "2026-03-11"}
    assert {i["fecha"] for i in imagenes.listar(pid, 200, desde="2026-03-11", hasta="2026-03-11")} == {"2026-03-11"}


def test_jornada_incluye_las_7_y_excluye_las_17():
    horas = {i["hora"] for i in imagenes.listar(obra(), 200, franja="jornada")}
    assert horas == {"07:00", "12:00", "16:59"}


def test_fuera_de_jornada_es_el_complemento():
    horas = {i["hora"] for i in imagenes.listar(obra(), 200, franja="fuera")}
    assert horas == {"05:30", "17:00", "21:15"}


def test_filtros_combinados_con_ultima_de_cada_dia():
    """por_dia + rango + franja: la última foto de jornada de cada día del rango."""
    l = imagenes.listar(obra(), 10, por_dia=True, desde="2026-03-11", franja="jornada")
    assert [(i["fecha"], i["hora"]) for i in l] == [("2026-03-12", "16:59"), ("2026-03-11", "16:59")]


def test_rango_sin_fotos_devuelve_lista_vacia():
    assert imagenes.listar(obra(), 200, desde="2027-01-01") == []


def test_la_api_rechaza_fechas_y_franjas_invalidas(cliente, entrar):
    c = cliente(); entrar(c, *ADMIN); pid = obra()
    assert c.get(f"/api/auditor/{pid}/imagenes?n=200&franja=jornada&desde=2026-03-12").status_code == 200
    assert len(c.get(f"/api/auditor/{pid}/imagenes?n=200&franja=jornada&desde=2026-03-12").json()) == 3
    assert c.get(f"/api/auditor/{pid}/imagenes?franja=noche").status_code == 400
    assert c.get(f"/api/auditor/{pid}/imagenes?desde=12/03/2026").status_code == 400
