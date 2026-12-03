"""Pruebas de la consulta a la fuente oficial de PROERI (src/fuente_oficial.py) y de la alerta K-03.
NUNCA salen a internet: _pedir se reemplaza por respuestas con la misma forma que las reales (consultadas el 03/12/2026
para MEP-CE-029). Base temporal de conftest.py (nunca data/)."""
import itertools
import pytest
from src import contratacion, fuente_oficial, proyectos, store
from conftest import ADMIN

_n = itertools.count(1)
MS = lambda iso: int(__import__("datetime").datetime.fromisoformat(iso + "T06:00:00+00:00").timestamp() * 1000)   # fechas como las da ArcGIS


def respuestas(fin="2026-11-19", recepcion=None):
    """Capas 0, 6, 3 y 7 de la fuente, como las devuelve ArcGIS (solo los campos que usa el conector)."""
    return {
        0: [dict(Codigo_PROERI="MEP-CE-029", Proyecto="Centro Educativo Escuela Barrio Limoncito", Monto_Dolares=12858498.02,
                 Fecha_FinalEstimada=MS(fin), Proyecto_CicloVida="En ejecución", Subestado="Obra en construcción",
                 Provincia="Limón", Canton="Limón", Distrito="Limón", AvanceCicloVida=60)],
        6: [dict(Codigo_PROERI_FK="MEP-CE-029", NumeroLicitacion_FK="2024CPI-0002-PROERI-MEP"),
            dict(Codigo_PROERI_FK="MEP-CE-029", NumeroLicitacion_FK="2024LPI-0002-PROERI-MEP"),
            dict(Codigo_PROERI_FK="MEP-CE-029", NumeroLicitacion_FK="2024LPI-0026-PROERI-MEP", MontoAdjudicado=12858498.02,
                 EmpresaAdjudicada="Constructora Navarro y Avilés S.A", FechaAdjudicacion=MS("2025-03-12"))],
        3: [{"NúmeroLicitacion": "2024LPI-0026-PROERI-MEP", "NombreProceso": "Construcción Escuela Barrio Limoncito", "EstadoProceso": "En Ejecución",
             "FechaInicioContrato": MS("2025-07-22"), "FechaFinalContrato": "11/19/2026", "FechaRecepcion": MS(recepcion) if recepcion else None,
             "EmpresaAdjudicada": "Constructora Navarro y Aviles S.A"},
            {"NúmeroLicitacion": "2024LPI-0002-PROERI-MEP", "NombreProceso": "Construcción escuela Barrio Limoncito", "EstadoProceso": "Infructuoso"},
            {"NúmeroLicitacion": "2024CPI-0002-PROERI-MEP", "NombreProceso": "Contratación de la supervisión de obras", "EstadoProceso": "En Ejecución",
             "EmpresaAdjudicada": "Consorcio CC"},
            {"NúmeroLicitacion": "2099LPI-0001-OTRA", "NombreProceso": "Otra obra", "EstadoProceso": "Infructuoso"}],
        7: [dict(Codigo_PROERI_FK="MEP-CE-029", FechaReporte=MS("2026-01-31"), AvanceFisico=41.2, EstadoActual="En Ejecución"),
            dict(Codigo_PROERI_FK="MEP-CE-029", FechaReporte=MS("2025-12-31"), AvanceFisico=37, EstadoActual="En Ejecución")],
    }


@pytest.fixture
def fuente(monkeypatch):
    """Reemplaza la red: fuente.datos = respuestas por capa; fuente.pedidos = cuántos pedidos se hicieron."""
    class F: datos = respuestas(); pedidos = 0
    def pedir(capa, where):
        F.pedidos += 1; return F.datos[capa]
    monkeypatch.setattr(fuente_oficial, "_pedir", pedir)
    return F


def obra():
    return proyectos.crear(dict(nombre=f"Escuela fuente {next(_n)}", institucion="MEP", provincia="Limón", canton="Limón",
                                lat=9.98, lng=-83.04, estado="En ejecución"))


def test_propuesta_toma_la_licitacion_de_la_obra_y_no_la_de_supervision(fuente):
    pid = obra(); r = fuente_oficial.consultar(pid, "mep-ce-029")
    f = r["fila"]
    assert r["codigo"] == "MEP-CE-029" and r["numero"] == "2024LPI-0026-PROERI-MEP" and r["nuevo_procedimiento"]
    assert f["contratista"] == "Constructora Navarro y Avilés S.A" and f["fecha_adjudicacion"] == "2025-03-12"
    assert f["fecha_inicio"] == "2025-07-22" and f["fecha_fin_prevista"] == "2026-11-19"
    assert f["procesos_fracasados"] == 1          # la LPI-0002 infructuosa; la de supervisión y la de otra obra no cuentan
    assert f["estado_ereporting"] == "En ejecución · Obra en construcción"
    assert [a["fecha"] for a in r["avances"]] == ["2025-12-31", "2026-01-31"]
    assert fuente.pedidos == 4 and (fuente_oficial.CARPETA / r["archivo"]).is_file()   # se guarda la respuesta original


def test_sin_codigo_o_sin_obra_en_la_fuente(fuente):
    pid = obra()
    with pytest.raises(fuente_oficial.ErrorFuente, match="código oficial"): fuente_oficial.consultar(pid)
    fuente.datos = {**respuestas(), 0: []}
    with pytest.raises(fuente_oficial.ErrorFuente, match="no tiene ninguna obra"): fuente_oficial.consultar(pid, "MEP-CE-999")
    with pytest.raises(fuente_oficial.ErrorFuente, match="no válido"): fuente_oficial.consultar(pid, "X' OR '1'='1")


def test_cargar_queda_propuesto_conserva_lo_que_la_fuente_no_da_y_guarda_avances(fuente):
    pid = obra()
    contratacion.cargar_filas([dict(project_id=pid, numero_contratacion="2024LPI-0026-PROERI-MEP", fuente_contratacion="E-PROERI",
                                    codigo_obra_externo="MEP-CE-029", ofertas_recibidas=1, monto_adjudicado="6506399999.98", moneda="CRC",
                                    fecha_fin_prevista="2026-11-19")], "ana", "plantilla")
    k = contratacion.listar(pid)[0]; contratacion.verificar(pid, k["id"], "ana")
    fuente.datos = respuestas(fin="2027-03-30")                       # la fuente corrió la fecha de fin
    r = fuente_oficial.consultar(pid)                                  # usa el código ya cargado
    assert {c["campo"]: c["cambia"] for c in r["cambios"]}["fecha_fin_prevista"] is True
    assert fuente_oficial.cargar(pid, "admin@x")["actualizadas"] == 1
    k = contratacion.listar(pid)[0]
    assert k["revision"] == "Propuesto" and k["ofertas"] == 1 and k["moneda"] == "CRC" and k["fecha_fin_prevista"] == "2027-03-30"
    assert len(fuente_oficial.avances(pid)) == 2
    with pytest.raises(fuente_oficial.ErrorFuente): fuente_oficial.cargar(pid, "admin@x")   # hay que volver a consultar
    # K-03: una vez verificado, el corrimiento de 131 días genera la alerta (ALTA desde 90)
    contratacion.verificar(pid, k["id"], "ana")
    k3 = [a for a in contratacion.alertas(proyectos.obtener(pid)) if a["codigo"] == "K-03"]
    assert len(k3) == 1 and k3[0]["gravedad"] == "ALTA" and "131 días" in k3[0]["descripcion"]


def test_rutas_solo_admin(cliente, entrar, fuente):
    from conftest import AUDITORA
    pid = obra()
    c = cliente(); entrar(c, *AUDITORA)
    assert c.get(f"/api/admin/proyectos/{pid}/fuente-oficial?codigo=MEP-CE-029").status_code == 403
    c = cliente(); entrar(c, *ADMIN)
    r = c.get(f"/api/admin/proyectos/{pid}/fuente-oficial?codigo=MEP-CE-029")
    assert r.status_code == 200 and r.json()["numero"] == "2024LPI-0026-PROERI-MEP"
    assert c.post(f"/api/admin/proyectos/{pid}/fuente-oficial").json()["nuevas"] == 1
    assert store._filas("SELECT metodo FROM contrataciones WHERE project_id=?", (pid,))[0]["metodo"] == "fuente oficial"


def test_diferencias_de_puntuacion_no_son_cambios(fuente):
    pid = obra()
    contratacion.cargar_filas([dict(project_id=pid, numero_contratacion="2024LPI-0026-PROERI-MEP", fuente_contratacion="E-PROERI",
                                    codigo_obra_externo="MEP-CE-029", contratista="Constructora Navarro y Avilés S.A.")], "ana", "plantilla")
    c = {x["campo"]: x for x in fuente_oficial.consultar(pid)["cambios"]}
    assert c["contratista"]["cambia"] is False and c["fecha_fin_prevista"]["cambia"] is True
