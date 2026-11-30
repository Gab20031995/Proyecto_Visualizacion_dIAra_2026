"""Pruebas de las sugerencias del formulario de la obra (src/sugerencias.py y GET /api/admin/proyectos/{pid}/sugerencias).

Cubren:
    - la frecuencia sugerida es el intervalo típico entre fotos del mismo día, redondeado a un valor configurable
    - el horario sugerido cubre la franja donde caen las fotos
    - el plazo sale de la contratación, prefiere lo verificado y avisa si el inicio es la fecha de adjudicación
    - solo el administrador puede pedir sugerencias; nada se guarda en la obra
Usa la base temporal de conftest.py (nunca data/diara.db)."""
import itertools
from contextlib import closing
from src import contratacion, proyectos, store, sugerencias
from conftest import ADMIN, AUDITORA

_n = itertools.count(1)


def obra_con_fotos(intervalo_min=20, desde_h=7, hasta_h=16, dias=3):
    """Obra nueva con fotos cada `intervalo_min` minutos entre desde_h:00 y hasta_h:59, durante `dias` días."""
    pid = proyectos.crear(dict(nombre=f"Obra sugerencias {next(_n)}", institucion="MEP", provincia="Limón", canton="Limón",
                               lat=9.98, lng=-83.04, estado="En ejecución"))
    filas = []
    for d in range(1, dias + 1):
        m = desde_h * 60
        while m <= hasta_h * 60 + 59:
            filas.append((pid, f"f{d}_{m}.jpg", f"2026-03-{d:02d}", f"{m // 60:02d}:{m % 60:02d}"))
            m += intervalo_min
    with closing(store._c()) as c, c:
        c.executemany("INSERT INTO imagenes(project_id, archivo, fecha, hora) VALUES(?,?,?,?)", filas)
    return pid


def test_sugiere_la_frecuencia_y_el_horario_que_cumple_la_camara():
    s = sugerencias.captura(obra_con_fotos(intervalo_min=20))
    assert s["intervalo_min"] == 20 and s["desde"] == "07:00" and s["hasta"] == "16:59" and s["fotos_dia"] == 30
    assert "Ojo" not in s["texto"]


def test_sin_fotos_no_hay_sugerencia_de_captura():
    pid = proyectos.crear(dict(nombre=f"Obra sin fotos {next(_n)}", institucion="MEP", provincia="Limón", canton="Limón",
                               lat=9.98, lng=-83.04, estado="En ejecución"))
    assert sugerencias.captura(pid) is None and sugerencias.plazo(pid) is None


def test_el_plazo_sale_de_la_contratacion_y_avisa_si_no_esta_verificada():
    pid = obra_con_fotos(dias=1)
    enc = "project_id,numero_contratacion,fuente_contratacion,fecha_adjudicacion,fecha_fin_prevista\n"
    contratacion.cargar("k.csv", (enc + f"{pid},LPI-S1,E-PROERI,2025-03-21,2027-08-27\n").encode(), "admin")
    s = sugerencias.plazo(pid)
    assert (s["inicio"], s["fin"], s["verificado"]) == ("2025-03-21", "2027-08-27", False)
    assert "adjudicación" in s["texto"] and "sin verificar" in s["texto"]
    contratacion.verificar(pid, contratacion.listar(pid)[0]["id"], "ana")
    assert sugerencias.plazo(pid)["verificado"] is True


def test_solo_el_admin_pide_sugerencias_y_no_se_guarda_nada(cliente, entrar):
    pid = obra_con_fotos()
    adm, ana = cliente(), cliente(); entrar(adm, *ADMIN); entrar(ana, *AUDITORA)
    assert ana.get(f"/api/admin/proyectos/{pid}/sugerencias").status_code == 403
    r = adm.get(f"/api/admin/proyectos/{pid}/sugerencias")
    assert r.status_code == 200 and r.json()["captura"]["intervalo_min"] == 20
    assert proyectos.obtener(pid)["captura_intervalo_min"] is None   # solo sugiere: la obra no cambió
    assert adm.get("/api/admin/proyectos/P-999/sugerencias").status_code == 404
