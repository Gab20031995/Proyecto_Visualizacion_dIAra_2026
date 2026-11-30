"""Pruebas del módulo Contratación (src/contratacion.py): datos oficiales del procedimiento de cada obra.

Cubren:
    - lectura de montos y fechas en los formatos en que los publican las fuentes (E-PROERI, SICOP, comunicados)
    - la carga es todo o nada, no duplica al recargar y registra cada cambio
    - un dato verificado que cambia vuelve a "Propuesto"
    - solo lo VERIFICADO genera alertas K-xx, y cada regla K-01, K-02, K-04, K-05
    - permisos: solo el admin carga; el auditor asignado ve y verifica; la empresa ejecutora no ve nada
Usa la base temporal de conftest.py (nunca data/diara.db)."""
import pytest
from src import contratacion, store
from conftest import ADMIN, AUDITORA

ENC = "project_id,numero_contratacion,fuente_contratacion,ofertas_recibidas,monto_adjudicado,moneda,monto_presupuestado,moneda_presupuesto,procesos_fracasados,fecha_entrega_real,estado_ereporting\n"


def csv(*filas):
    return (ENC + "\n".join(filas) + "\n").encode("utf-8")


@pytest.fixture
def limpio():
    """Cada prueba empieza sin procedimientos cargados."""
    with store._c() as c:
        c.execute("DELETE FROM contrataciones_cambios"); c.execute("DELETE FROM contrataciones")
    yield


# ---------- lectura de valores ----------
@pytest.mark.parametrize("texto, valor", [
    ("6 506 399 999,98", 6506399999.98),     # E-PROERI (colones, espacio de miles y coma decimal)
    ("5.879.842,80", 5879842.80),            # punto de miles y coma decimal
    ("1,387,550,120.00", 1387550120.0),      # coma de miles y punto decimal
    ("₡1 387 550 120", 1387550120.0),
    ("US$ 10305519.58", 10305519.58),
    ("", None),
])
def test_monto_en_los_formatos_publicados(texto, valor):
    assert contratacion.monto(texto, "monto") == pytest.approx(valor) if valor else contratacion.monto(texto, "monto") is None


def test_fechas_iso_y_dia_mes_anio():
    assert contratacion.fecha("2026-11-18", "f") == "2026-11-18"
    assert contratacion.fecha("18/11/2026", "f") == "2026-11-18"
    with pytest.raises(contratacion.ErrorContratacion):
        contratacion.fecha("18 de noviembre", "f")


# ---------- carga ----------
def test_carga_no_duplica_y_registra_cambios(limpio):
    fila = "P-001,LPI-1,E-PROERI,3,100,USD,100,USD,0,,En ejecución"
    assert contratacion.cargar("k.csv", csv(fila), "admin")["nuevas"] == 1
    assert contratacion.cargar("k.csv", csv(fila), "admin")["sin_cambios"] == 1
    r = contratacion.cargar("k.csv", csv(fila.replace(",3,100,", ",2,100,")), "admin")
    assert r["actualizadas"] == 1
    (k,) = contratacion.listar("P-001")
    assert k["ofertas"] == 2 and k["revision"] == "Propuesto"
    campos = [c["campo"] for c in contratacion.historial("P-001", k["id"])]
    assert campos == ["ofertas", "(alta)"]


def test_una_fila_con_error_no_guarda_nada(limpio):
    with pytest.raises(contratacion.ErrorContratacion, match="Fila 3"):
        contratacion.cargar("k.csv", csv("P-001,LPI-1,E-PROERI,1,100,USD,,,0,,", "P-999,LPI-2,E-PROERI,1,100,USD,,,0,,"), "admin")
    assert contratacion.listar("P-001") == []


def test_un_dato_verificado_que_cambia_vuelve_a_propuesto(limpio):
    contratacion.cargar("k.csv", csv("P-001,LPI-1,E-PROERI,1,100,USD,,,0,,"), "admin")
    (k,) = contratacion.listar("P-001")
    assert contratacion.verificar("P-001", k["id"], "ana")
    assert contratacion.listar("P-001")[0]["revision"] == "Verificado"
    contratacion.cargar("k.csv", csv("P-001,LPI-1,E-PROERI,1,120,USD,,,0,,"), "admin")
    assert contratacion.listar("P-001")[0]["revision"] == "Propuesto"
    assert not contratacion.verificar("P-002", k["id"], "ana")   # el procedimiento no es de esa obra


# ---------- alertas K-xx ----------
def _alertas(fila, estado="En ejecución", verificar=True):
    contratacion.cargar("k.csv", csv(fila), "admin")
    (k,) = contratacion.listar("P-001")
    if verificar: contratacion.verificar("P-001", k["id"], "ana")
    return {a["codigo"]: a for a in contratacion.alertas({"id": "P-001", "estado": estado})}


def test_lo_propuesto_no_genera_alertas(limpio):
    assert _alertas("P-001,LPI-1,E-PROERI,1,300,USD,100,USD,2,2026-11-18,Finalizado", verificar=False) == {}


def test_k01_una_sola_oferta_y_k04_fracasadas(limpio):
    a = _alertas("P-001,LPI-1,E-PROERI,1,100,USD,100,USD,1,,En ejecución")
    assert set(a) == {"K-01", "K-04"}


def test_k02_sobrecosto_solo_en_la_misma_moneda(limpio):
    a = _alertas("P-001,LPI-1,E-PROERI,3,125,USD,100,USD,0,,")       # +25 % >= 2 x 10 %
    assert a["K-02"]["gravedad"] == "ALTA"
    contratacion.cargar("k.csv", csv("P-001,LPI-1,E-PROERI,3,115,USD,100,USD,0,,"), "admin")
    contratacion.verificar("P-001", contratacion.listar("P-001")[0]["id"], "ana")
    assert {x["codigo"]: x for x in contratacion.alertas({"id": "P-001", "estado": "En ejecución"})}["K-02"]["gravedad"] == "MEDIA"
    store_ids = contratacion.listar("P-001")[0]["id"]
    contratacion.cargar("k.csv", csv("P-001,LPI-1,E-PROERI,3,900,CRC,100,USD,0,,"), "admin")   # monedas distintas: no compara
    contratacion.verificar("P-001", store_ids, "ana")
    assert "K-02" not in {x["codigo"] for x in contratacion.alertas({"id": "P-001", "estado": "En ejecución"})}


def test_k05_obra_entregada_pero_activa_en_diara(limpio):
    a = _alertas("P-001,LPI-1,E-PROERI,3,100,USD,,,0,2026-11-18,Finalizado")
    assert a["K-05"]["gravedad"] == "ALTA" and "18/11/2026" in a["K-05"]["descripcion"]


def test_k05_obra_cerrada_en_diara_pero_activa_oficialmente(limpio):
    a = _alertas("P-001,LPI-1,E-PROERI,3,100,USD,,,0,,En ejecución", estado="Finalizado")
    assert a["K-05"]["gravedad"] == "MEDIA"


# ---------- API y permisos ----------
def test_solo_el_admin_carga_y_la_empresa_no_ve_la_contratacion(limpio, cliente, entrar, contratista):
    adm, ana, emp = cliente(), cliente(), cliente()
    entrar(adm, *ADMIN); entrar(ana, *AUDITORA); entrar(emp, *contratista)
    archivo = {"archivo": ("k.csv", csv("P-001,LPI-1,E-PROERI,1,100,USD,,,0,,"), "text/csv")}
    assert ana.post("/api/admin/contrataciones/carga", files=archivo).status_code == 403
    assert adm.post("/api/admin/contrataciones/carga", files=archivo).json()["nuevas"] == 1
    assert adm.post("/api/admin/contrataciones/carga", files={"archivo": ("k.csv", csv("P-404,X,E-PROERI,1,1,USD,,,0,,"), "text/csv")}).status_code == 400
    assert "project_id" in adm.get("/api/admin/contrataciones/plantilla.csv").text
    (k,) = ana.get("/api/auditor/P-001/contratacion").json()["procesos"]
    assert ana.post(f"/api/auditor/P-001/contratacion/{k['id']}/verificar", json={"verificado": True}).json() == {"ok": True}
    assert [a["codigo"] for a in ana.get("/api/auditor/P-001/contratacion").json()["alertas"]] == ["K-01"]
    assert ana.get("/api/auditor/P-002/contratacion").status_code == 404     # obra no asignada
    assert emp.get("/api/auditor/P-001/contratacion").status_code == 404     # la empresa no ve la vista del auditor
