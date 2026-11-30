"""Seguimiento y análisis de las obras (Administración → Seguimiento).

Reúne por obra los indicadores para compararlas entre sí:
    avance previsto/observado y brecha        de metrics (registro diario de la IA)
    tendencia de la brecha (últimos 7 días)   negativa = la obra se atrasa más; positiva = recupera
    alertas por código (A-01..A-04)           de alerts
    días sin datos                            días desde el último registro de la cámara
    plazo consumido                           % del tiempo entre fecha de inicio y fin que ya pasó
    clima de los últimos 7 días               del registro consolidado (lluvia y días no aptos)
    pendientes                                observaciones abiertas y aportes por revisar
    empresa ejecutora                         avance que reporta en la bitácora, % del presupuesto ejecutado y
                                              días sin bitácora (src/contratista.py; las alertas C-xx van con las A-xx)
    salud de la cámara                        alertas S-xx, última foto, días sin fotos y cobertura de los últimos 7
                                              días (src/salud_camara.py, vía tablero.tarjeta); van aparte de las A-xx/C-xx
Las obras sin registro de la IA aparecen con los datos que tengan (estado, plazo, pendientes)."""
import csv, io
from collections import Counter
from datetime import date, timedelta
from src import metrics, proyectos, tablero, clima, contratista
from src.clima.comun import ahora_cr

def _plazo(p, hoy):
    """% del plazo contractual transcurrido y días restantes (None si faltan fechas)."""
    try: ini, fin = date.fromisoformat(p.get("fecha_inicio") or ""), date.fromisoformat(p.get("fecha_fin") or "")
    except ValueError: return None, None
    total = (fin - ini).days
    if total <= 0: return None, (fin - hoy).days
    return round(min(max((hoy - ini).days / total, 0), 1) * 100), (fin - hoy).days

def obra(p, hoy):
    """Fila de seguimiento de una obra."""
    calc = tablero.calculos(p); t = tablero.tarjeta(p, calc)
    plazo_pct, dias_restantes = _plazo(p, hoy)
    x = dict(id=p["id"], nombre=p["nombre"], institucion=p["institucion"], ubicacion=p["ubicacion"], estado_obra=p["estado"],
             datos=p["datos"], plazo_pct=plazo_pct, dias_restantes=dias_restantes, obs_abiertas=t.get("obs_abiertas", 0),
             aportes_pendientes=t["aportes_pendientes"], ultima_imagen=(t.get("imagen") or {}).get("fecha"),
             previsto=None, observado=None, brecha=None, tendencia_7d=None, productividad=None, alertas=0, alertas_altas=0,
             alertas_por_codigo={}, dias_sin_datos=None, ultima_actualizacion=None,
             alertas_camara=t["camara"]["alertas"], alertas_camara_altas=t["camara"]["alertas_altas"],
             alertas_camara_codigos=t["camara"]["codigos"], ultima_foto=t["camara"]["ultima_foto"],
             dias_sin_fotos=t["camara"]["dias_sin_fotos"], cobertura_7d=t["camara"]["cobertura_7d"])
    cz = None
    if p["datos"]:
        r = calc["r"]; k = r["kpis"]; d = r["d"]; cz = r["cruce"]   # mismo cálculo que la tarjeta (tablero.calculos)
        b = [round(o - v, 1) for o, v in zip(d.avance_observado, d.avance_previsto)] if k["avance_medido"] else []  # sin medición: sin tendencia
        x.update(previsto=k["previsto"], observado=k["observado"], brecha=k["brecha"], productividad=k["productividad"],
                 tendencia_7d=round(b[-1] - b[-8], 1) if len(b) >= 8 and b[-1] == b[-1] and b[-8] == b[-8] else None,  # brecha hoy - hace 7 registros (x == x descarta NaN)
                 alertas=len(r["alertas"]), alertas_altas=sum(a["gravedad"] == "ALTA" for a in r["alertas"]),
                 alertas_por_codigo=dict(Counter(a["codigo"] for a in r["alertas"])),
                 ultima_actualizacion=k["ultima_actualizacion"],
                 dias_sin_datos=(hoy - date.fromisoformat(k["ultima_actualizacion"])).days)
    cz = cz or contratista.cruce(p)  # obra sin IA: igual se muestra lo que cargó la empresa
    x.update(reportado=cz["reportado"], pct_financiero=cz["pct_financiero"], dias_sin_bitacora=cz["dias_sin_bitacora"],
             empresa_asignada=cz["asignado"],
             # VIS-05: mismo conteo y vigencia que el Home (tablero.py) y el gasto frente al plan a la misma fecha
             avisos=t["avisos"], datos_vigentes=t["datos_vigentes"], datos_dias=t["datos_dias"], ejemplo=t["ejemplo"],
             planificado_al_gasto=cz.get("planificado_al_gasto"), financiero_fecha=cz.get("financiero_fecha"),
             # actividad observada (últimos 30 días del registro): el gráfico de Seguimiento cuando ninguna obra mide avance
             dias_activos=(t.get("actividad") or {}).get("dias_activos"), dias_habiles=(t.get("actividad") or {}).get("dias_habiles"))
    reg = [c for c in clima.registro(p["id"], 30) if c["fecha"] >= (hoy - timedelta(days=7)).isoformat()]
    x["lluvia_7d"] = round(sum(c["lluvia_mm"] or 0 for c in reg), 1) if reg else None
    x["no_aptos_7d"] = sum(c["apto_trabajo"] == 0 for c in reg) if reg else None
    return x

def resumen():
    """Todas las obras + totales por estado y alertas por código + últimos cambios de estado."""
    hoy = ahora_cr().date()
    filas = [obra(p, hoy) for p in proyectos.listar()]
    alertas = Counter()
    for f in filas: alertas.update(f["alertas_por_codigo"]); alertas.update(f["alertas_camara_codigos"])  # A-xx, C-xx y S-xx
    return dict(hoy=hoy.isoformat(), obras=filas,
                por_estado=dict(Counter(f["estado_obra"] for f in filas)),
                alertas_por_codigo=dict(sorted(alertas.items())),
                historial=proyectos.historial(limite=15))

COLUMNAS_CSV = ["id", "nombre", "institucion", "ubicacion", "estado_obra", "previsto", "observado", "brecha", "tendencia_7d",
                "productividad", "reportado", "pct_financiero", "dias_sin_bitacora", "alertas", "alertas_altas", "dias_sin_datos", "plazo_pct", "dias_restantes", "lluvia_7d",
                "no_aptos_7d", "obs_abiertas", "aportes_pendientes", "ultima_actualizacion", "ultima_imagen",
                "alertas_camara", "alertas_camara_altas", "ultima_foto", "dias_sin_fotos", "cobertura_7d"]

def csv_bytes():
    """La tabla de seguimiento en CSV (con BOM para que Excel lea bien los acentos)."""
    b = io.StringIO(); w = csv.DictWriter(b, fieldnames=COLUMNAS_CSV, extrasaction="ignore")
    w.writeheader(); w.writerows(resumen()["obras"])
    return b.getvalue().encode("utf-8-sig")
