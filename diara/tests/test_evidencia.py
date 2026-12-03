"""Pruebas de «Ver evidencia» (src/evidencia.py y GET /api/auditor/{pid}/alertas/{id}/evidencia).

Cubren qué días de fotos se muestran según el tipo de alerta, que la muestra por día no pase de FOTOS_POR_DIA, que
las alertas de contratación remitan al procedimiento (no a fotos) y que solo se pueda pedir la evidencia de una
alerta de la propia obra. Usa la base temporal de conftest.py (nunca data/diara.db)."""
import itertools
from contextlib import closing
from src import ciclo_alertas, evidencia, proyectos, store
from conftest import AUDITORA

_n = itertools.count(1)
DIAS = ["2026-03-10", "2026-03-11", "2026-03-12", "2026-03-13", "2026-03-16"]


def obra():
    """Obra con 10 fotos por día en DIAS."""
    pid = proyectos.crear(dict(nombre=f"Obra evidencia {next(_n)}", institucion="MEP", provincia="Limón", canton="Limón",
                               lat=9.98, lng=-83.04, estado="En ejecución"))
    with closing(store._c()) as c, c:
        c.executemany("INSERT INTO imagenes(project_id, archivo, fecha, hora) VALUES(?,?,?,?)",
                      [(pid, f"{d}_{h}.jpg", d, f"{h:02d}:00") for d in DIAS for h in range(7, 17)])
    return pid


def alerta(pid, codigo, clave, familia="obra"):
    a = dict(codigo=codigo, clave=clave, gravedad="MEDIA", periodo="p", descripcion=f"Prueba {codigo}", regla="r")
    return ciclo_alertas.sincronizar(pid, [a], familia)[0]["id"]


def dias(pid, aid):
    return [d["fecha"] for d in evidencia.de_alerta(pid, aid)["dias"]]


def test_episodio_muestra_desde_el_inicio_hasta_tres_dias_con_fotos():
    pid = obra()
    assert dias(pid, alerta(pid, "A-05", "2026-03-11")) == ["2026-03-11", "2026-03-12", "2026-03-13"]


def test_cambio_de_encuadre_muestra_antes_y_despues():
    pid = obra()
    assert dias(pid, alerta(pid, "S-03", "2026-03-16", "camara")) == ["2026-03-13", "2026-03-16"]


def test_camara_caida_muestra_las_ultimas_fotos_y_lo_vigente_los_ultimos_tres_dias():
    pid = obra()
    assert dias(pid, alerta(pid, "S-06", "2026-03-16 16:00", "camara")) == ["2026-03-16"]
    pid2 = obra()
    assert dias(pid2, alerta(pid2, "C-05", "vigente")) == ["2026-03-12", "2026-03-13", "2026-03-16"]


def test_la_muestra_por_dia_tiene_un_tope_y_esta_repartida():
    pid = obra()
    d = evidencia.de_alerta(pid, alerta(pid, "A-02", "2026-03-10"))["dias"]
    assert len(d) == 1 and d[0]["total"] == 10 and len(d[0]["fotos"]) == evidencia.FOTOS_POR_DIA
    horas = [f["hora"] for f in d[0]["fotos"]]
    assert horas[0] == "07:00" and horas[-1] == "16:00"


def test_contratacion_remite_al_procedimiento():
    pid = obra()
    e = evidencia.de_alerta(pid, alerta(pid, "K-01", "LPI-1|K-01"))
    assert e["contratacion"] is True and e["dias"] == []


def test_solo_la_evidencia_de_alertas_de_la_propia_obra(cliente, entrar):
    pid = obra(); aid = alerta(pid, "A-02", "2026-03-10")
    assert evidencia.de_alerta("P-001", aid) is None
    c = cliente(); entrar(c, *AUDITORA)   # Ana solo tiene P-001
    assert c.get(f"/api/auditor/{pid}/alertas/{aid}/evidencia").status_code == 404
    assert c.get(f"/api/auditor/P-001/alertas/{aid}/evidencia").status_code == 404
