"""Pruebas del cálculo único por obra (src/tablero.py) y de lo que de él depende en el reporte (src/reporteria.py).

Cubren las mejoras de usabilidad de la revisión con los principios de Cairo (nov. 2026):
    - un solo conteo de alertas: `avisos` suma obra, empresa, contratación y cámara (antes el Home contaba solo la obra)
    - vigencia de los datos: una obra sin fotos recientes nunca figura como "al día"
    - "requiere atención": UNA línea por obra, el motivo más grave primero y con la sección a la que lleva
    - caché: no recalcula mientras nada cambie, y se invalida con cualquier escritura
    - el ciclo de vida de las alertas no escribe en la base si nada cambió (condición para la caché)
    - alerta C-06 (presupuesto ejecutado muy por encima de lo planificado) y el titular y asunto del reporte
Usa la base temporal de conftest.py (nunca data/diara.db)."""
import itertools
from datetime import date
from config import UMBRALES as U
from src import ciclo_alertas as ciclo, contratista, proyectos, reporteria, store, tablero

_n = itertools.count(1)


def obra_sin_fotos():
    """Obra nueva en ejecución que nunca envió fotos: la cámara genera S-06 (ALTA)."""
    pid = proyectos.crear(dict(nombre=f"Obra tablero {next(_n)}", institucion="MEP", provincia="Limón", canton="Limón",
                               lat=9.98, lng=-83.04, estado="En ejecución", camara=f"CAM-T{next(_n)}"))
    return proyectos.obtener(pid)


# ---------- conteo unificado, vigencia y atención ----------
def test_las_alertas_de_camara_cuentan_en_el_total_y_en_las_altas():
    t = tablero.tarjeta(obra_sin_fotos())
    assert t["alertas"] == 0                                   # de la obra (A, C, K): ninguna
    assert t["avisos"]["total"] == 1 and t["avisos"]["altas"] == 1 and t["avisos"]["camara"] == 1   # S-06 sí cuenta


def test_una_obra_sin_fotos_no_tiene_datos_vigentes():
    t = tablero.tarjeta(obra_sin_fotos())
    assert t["datos_vigentes"] is False and t["datos_dias"] is None


def test_requiere_atencion_es_una_linea_por_obra_con_el_motivo_mas_grave_primero():
    t = tablero.tarjeta(obra_sin_fotos())
    assert t["atencion"][0] == dict(nivel="alta", seccion="camara", texto="no se ha recibido ninguna foto de la cámara")
    assert tablero.texto_atencion(t).startswith(t["nombre"] + ": no se ha recibido ninguna foto")
    assert tablero.texto_atencion(dict(nombre="X", atencion=[])) is None


# ---------- caché ----------
def test_la_cache_no_recalcula_sin_cambios_y_se_invalida_al_escribir(monkeypatch):
    p = obra_sin_fotos(); llamadas = []
    original = tablero.salud_camara.resumen
    monkeypatch.setattr(tablero.salud_camara, "resumen", lambda q: llamadas.append(1) or original(q))
    tablero.calculos(p); tablero.calculos(p)
    assert len(llamadas) == 1                                  # la segunda vez sale de la caché
    [s06] = tablero.calculos(p)["salud"]["alertas"]
    ciclo.cambiar_estado(p["id"], s06["id"], "En revisión", "", "ana@cgr.go.cr")   # una escritura cualquiera
    assert tablero.calculos(p)["salud"]["alertas"][0]["estado"] == "En revisión"
    assert len(llamadas) == 2


def test_la_cache_entrega_copias():
    p = obra_sin_fotos()
    tablero.calculos(p)["salud"]["alertas"].clear()            # quien la recibe puede modificarla...
    assert len(tablero.calculos(p)["salud"]["alertas"]) == 1   # ...sin dañar lo guardado


def test_sincronizar_sin_cambios_no_escribe():
    pid = f"T-TAB-{next(_n)}"
    a = dict(codigo="A-05", clave="k", gravedad="MEDIA", periodo="p", descripcion="d", regla="r")
    ciclo.sincronizar(pid, [a], "obra")
    antes = store.escrituras
    ciclo.sincronizar(pid, [a], "obra")
    assert store.escrituras == antes


# ---------- C-06 ----------
def _c(**x):
    base = dict(corte="2026-07-02", reportado=None, observado=None, pct_financiero=None, planificado_contratista=None, dias_sin_bitacora=None)
    return {a["codigo"]: a for a in contratista._alertas(base | x, [], [], [])}


def test_c06_financiero_muy_por_encima_de_lo_planificado():
    assert _c(pct_financiero=62.9, planificado_contratista=0.6)["C-06"]["gravedad"] == "ALTA"   # el caso de Limoncito
    assert _c(pct_financiero=30, planificado_contratista=5)["C-06"]["gravedad"] == "MEDIA"
    assert "C-06" not in _c(pct_financiero=25, planificado_contratista=5)                       # igual al umbral: no
    assert "C-06" not in _c(pct_financiero=62.9)                                                # sin cronograma: no aplica
    assert U["financiero_vs_plan_pts"] == 20


def test_c06_y_c02_comparan_en_la_misma_fecha():
    """Regresión (nov. 2026): C-06 comparaba el gasto hasta octubre con lo planificado al corte de la cámara (julio)
    y daba 62,9 % frente a 0,6 %. Con lo planificado a la fecha del último costo (52 %) no hay alerta."""
    x = dict(pct_financiero=62.9, planificado_contratista=0.6, financiero_fecha="2026-10-12", planificado_al_gasto=52.0)
    assert "C-06" not in _c(**x)
    # C-02: el gasto hasta el corte de la cámara (0 %), no el total, frente al avance observado en ese corte
    assert "C-02" not in _c(pct_financiero=62.9, pct_financiero_corte=0.0, observado=5.0)
    assert "C-02" in _c(pct_financiero=62.9, observado=5.0)   # sin el dato al corte (pruebas viejas), el total


# ---------- reporte: titular y asunto ----------
def _d(fotos=0, alertas=(), obs=0, ap=0):
    return dict(camara=dict(fotos_periodo=fotos, alertas=[]), alertas=list(alertas), observaciones=[{}] * obs, aportes=[{}] * ap)


def test_el_titular_dice_si_no_llegaron_datos_en_el_periodo():
    t = reporteria.titular([_d(), _d()], date(2026, 11, 20), date(2026, 11, 26))
    assert t[0].startswith("En el período no llegaron fotos de ninguna de sus 2 obras")
    assert t[-1] == "No hubo observaciones ni aportes ciudadanos nuevos."


def test_el_titular_cuenta_las_alertas_nuevas_del_periodo():
    nueva = dict(gravedad="ALTA", primera_deteccion="2026-11-22"); vieja = dict(gravedad="MEDIA", primera_deteccion="2026-10-01", vencida=True)
    t = reporteria.titular([_d(fotos=30, alertas=[nueva, vieja])], date(2026, 11, 20), date(2026, 11, 26))
    assert t[0] == "Llegaron fotos de 1 de sus 1 obras (30 fotos)."
    assert "1 alerta(s) nueva(s) en el período (1 de gravedad alta)." in t
    assert any("llevan más de" in x for x in t)


def test_el_asunto_pone_lo_urgente_primero():
    T = dict(proyectos=3, sin_datos_recientes=3, alertas_altas=4, alertas_vencidas=6)
    assert reporteria.asunto(T) == "Sin datos recientes de ninguna obra"
    assert reporteria.asunto(T | dict(sin_datos_recientes=1)) == "4 alerta(s) alta(s) · 6 vencida(s) · 1 obra(s) sin datos recientes"
    assert reporteria.asunto(dict(proyectos=2, sin_datos_recientes=0, alertas_altas=0, alertas_vencidas=0)) == "Sin pendientes"
