"""Indicadores de una obra a partir de su registro diario (data/obras/<id>/diario.csv).

Columnas que se esperan en diario.csv (hoy las genera make_data.py; mañana, el proceso de IA real):
    fecha, hay_registro, fotos, personas_prom, personas_max, maquinaria, maquinaria_operando,
    horas_sitio, horas_efectivas, tiempo_muerto_h, lluvia_mm, apto_trabajo, temp_max, temp_min, humedad,
    confianza_min, avance_previsto, avance_observado

Funciones principales:
    load(pid)          registro diario, con el clima reemplazado por el clima REAL donde exista
    kpis(d)            avance previsto/observado, brecha y productividad
    resumen_obra(pid)  todo junto (registro + KPIs + estado + alertas): lo usan el panel, tarjetas y PDF"""
import pandas as pd
from config import OBRAS_DIR, UMBRALES

def load(pid):
    """Registro diario de la obra; el clima se reemplaza por el registro consolidado real donde exista."""
    from src import clima  # import local: evita importación circular (clima importa proyectos/store)
    return clima.reemplazar_en_diario(pid, pd.read_csv(OBRAS_DIR / pid / "diario.csv", parse_dates=["fecha"]))

def _num(v):
    """float, o None si el valor falta (NaN): así el dato "no medido" llega como null al JSON y no como NaN."""
    return None if pd.isna(v) else float(v)

def kpis(d):
    """KPIs al último día del registro. Productividad = horas efectivas / horas en sitio de los últimos 7 días.
    Datos reales (src/etl/publicar.py): mientras la IA no mida el avance físico, avance_previsto/observado vienen
    vacíos; entonces previsto, observado y brecha son None y avance_medido es False (la interfaz muestra "—")."""
    reg = d[d.hay_registro == 1]
    u = d.iloc[-1]
    prev, obs = _num(u.avance_previsto), _num(u.avance_observado)
    sem = d.tail(7)
    hs, he = sem.horas_sitio.sum(), sem.horas_efectivas.sum()
    return dict(previsto=prev, observado=obs, brecha=round(obs - prev, 1) if prev is not None and obs is not None else None,  # negativa = atraso
                avance_medido=obs is not None,
                horas_sitio=float(hs), horas_efectivas=float(he),
                productividad=round(100 * he / hs) if hs else 0,
                ultima_actualizacion=reg.fecha.max().date())

def estado_texto(k):
    """Estado de la obra y frase explicativa según la brecha. Los emojis son parte del texto (la interfaz los usa
    para elegir el color; el PDF los quita porque sus fuentes no los soportan)."""
    b = k["brecha"]
    if b is None:
        return "⚪ Avance sin medición", ("La IA todavía no mide el avance físico de esta obra: se muestran las fotos reales de la cámara, "
                                         "las personas y vehículos detectados y el clima real.")
    if b <= -10: return "🔴 Atrasada", f"El avance observado ({k['observado']}%) está {abs(b)} puntos por debajo de lo previsto ({k['previsto']}%)."
    if b < -3: return "🟠 Con retraso leve", f"El avance observado ({k['observado']}%) está algo por debajo de lo previsto ({k['previsto']}%)."
    return "🟢 Según lo previsto", f"El avance observado ({k['observado']}%) coincide con lo previsto ({k['previsto']}%)."

def resumen_ia(d, k, alertas):
    """Resumen en lenguaje natural de lo que detectó la IA (reglas sobre los datos, no un modelo generativo)."""
    reg = d[d.hay_registro == 1]; sem = reg.tail(5); ant = reg.iloc[-10:-5]  # últimos 5 días con registro vs. los 5 anteriores
    if k["avance_medido"]:
        out = [f"Avance observado {k['observado']}% frente a {k['previsto']}% previsto (brecha de {k['brecha']} pts)."]
    else:   # la explicación de por qué no se mide va una sola vez (nota del panel y "Cómo leer este reporte" del PDF)
        out = ["Avance físico sin medir: se informa la actividad que registra la cámara."]
    pa, pb = sem.personas_prom.mean(), ant.personas_prom.mean()
    if pb and pa < pb * 0.7:  # caída de personal mayor al 30 %
        out.append(f"El personal promedio bajó de {pb:.1f} a {pa:.1f} personas en los últimos 5 días con registro.")
    sin = sem[(sem.maquinaria_operando == 0) & (sem.apto_trabajo == 1)]
    if len(sin):
        out.append(f"Sin maquinaria operando {len(sin)} de {len(sem)} días recientes, con clima apto según el registro de clima.")
    out.append(f"Productividad semanal: {k['productividad']}% ({k['horas_efectivas']:.1f} h efectivas de {k['horas_sitio']:.0f} h en sitio).")
    if not k["avance_medido"] and len(sem) and sem.personas_max.max() == 0:  # datos reales: el detector puede no ver a nadie
        out.append("En los últimos días con fotos el detector no encontró personas. Con el modelo preentrenado esto no implica "
                   "obra parada (área oscura o tapada): revisar las imágenes.")
    baja = reg[reg.confianza_min < UMBRALES["confianza_min"]]
    if len(baja):
        out.append(f"{len(baja)} día(s) con detecciones de baja confianza: validar con las imágenes antes de concluir.")
    altas = sum(a["gravedad"] == "ALTA" for a in alertas)
    out.append(f"{len(alertas)} alerta(s) activa(s) de la obra ({altas} de gravedad alta).")
    return out

def clima(d):
    """Resumen del clima del PERÍODO del registro de cámara (sección "Periodo del registro" del panel).
    No confundir con src/clima (paquete de clima real); este solo resume las columnas de diario.csv."""
    reg = d[d.hay_registro == 1]
    from config import CLIMA
    return dict(umbral_mm=CLIMA["lluvia_no_apto_mm"],   # día no apto por lluvia desde aquí (gráfico de clima del panel, VIS-04)
                dias=len(d), dias_lluvia=int((d.lluvia_mm > 0).sum()), lluvia_total=float(d.lluvia_mm.sum()),
                dias_aptos=int(reg.apto_trabajo.sum()), dias_habiles=len(reg),
                temp_max_prom=round(float(d.temp_max.mean()), 1), temp_min_prom=round(float(d.temp_min.mean()), 1),
                humedad_prom=round(float(d.humedad.mean())),
                texto=(f"En el periodo llovió {int((d.lluvia_mm > 0).sum())} día(s) ({d.lluvia_mm.sum():.0f} mm en total). "
                       f"{int(reg.apto_trabajo.sum())} de {len(reg)} días hábiles tuvieron clima apto para trabajar, "
                       "por lo que el clima no explica la inactividad reciente."
                       if reg.apto_trabajo.tail(5).all() else
                       f"En el periodo llovió {int((d.lluvia_mm > 0).sum())} día(s). Hubo días recientes no aptos por lluvia."))

ESTADOS_ACTIVIDAD = {   # clasificación de cada día en metrics.actividad() (la usan el panel, las tarjetas y el PDF)
    "activo": "Actividad visible", "quieto": "Sin actividad visible", "sin_evidencia": "Sin evidencia (sin índice de cambio)",
    "no_apto": "No apto por lluvia", "no_habil": "Domingo o feriado", "sin_fotos": "Sin fotos aptas"}

def actividad(d, hoy=None, dias=60, ventana=30):
    """Actividad OBSERVADA por la cámara: la capa de entrada del panel cuando el avance físico no se mide (ítem VIS-01,
    docs/cairo_aplicado_a_diara.md). Usa las mismas reglas que la alerta A-05 (src/alerts.py), así el gráfico y la
    alerta nunca se contradicen. Lo observado manda: un día con actividad visible es "activo" aunque llueva o sea
    domingo (en Limoncito la mayoría de los días con lluvia tuvieron obreros a la vista); la lluvia solo justifica los
    días SIN actividad. Orden de la clasificación:
        sin_fotos      sin fotos aptas para la IA
        activo         personas detectadas o índice de cambio >= UMBRALES["cambio_inactivo"]
        no_apto        sin actividad visible y no apto por lluvia (justificado)
        no_habil       sin actividad visible, domingo o feriado
        sin_evidencia  día hábil sin personas y SIN índice de cambio (fotos muy separadas): no se puede concluir
        quieto         día hábil con clima apto, sin personas y con índice de cambio bajo
    Devuelve la serie de los últimos `dias` días del registro (para el gráfico) y el resumen de los últimos `ventana`
    días. pct_activos se calcula solo sobre los días que se pueden juzgar (activos + quietos) y es None si no hay
    ninguno; aun así, la interfaz muestra CONTEOS ("1 de 8 días") y no el porcentaje, para no ocultar cuántos días
    quedaron sin evidencia. Las ventanas terminan en el ÚLTIMO día del registro, no hoy: por eso se informa datos_al y
    su antigüedad (si la cámara dejó de enviar, la alerta S-06 lo dice aparte)."""
    from src import alerts                       # import local: alerts no depende de metrics
    from src.clima.comun import ahora_cr
    hoy = hoy or ahora_cr().date()
    fin = d.fecha.max()
    filas = []
    for r in d[d.fecha > fin - pd.Timedelta(days=dias)].itertuples():
        dia = r.fecha.date()
        cambio = getattr(r, "cambio_mediana", float("nan"))   # los datos sintéticos no traen índice de cambio
        cambio = None if pd.isna(cambio) else round(float(cambio), 1)
        visible = r.personas_max > 0 or (cambio is not None and cambio >= UMBRALES["cambio_inactivo"])
        if not r.hay_registro: est = "sin_fotos"
        elif visible: est = "activo"
        elif r.apto_trabajo != 1: est = "no_apto"
        elif not alerts.habil(dia): est = "no_habil"
        elif cambio is None: est = "sin_evidencia"
        else: est = "quieto"
        filas.append(dict(f=dia.isoformat(), personas=int(r.personas_max), cambio=cambio,
                          lluvia=None if pd.isna(r.lluvia_mm) else float(r.lluvia_mm), habil=alerts.habil(dia), estado=est))
    desde = (fin - pd.Timedelta(days=ventana)).date().isoformat()
    ult = [x for x in filas if x["f"] > desde]
    habiles = [x for x in ult if x["habil"] and x["estado"] in ("activo", "quieto", "sin_evidencia")]
    activos = sum(x["estado"] == "activo" for x in habiles)
    quietos = sum(x["estado"] == "quieto" for x in habiles)
    sin_ev = sum(x["estado"] == "sin_evidencia" for x in habiles)
    con_fotos = [x for x in filas if x["estado"] != "sin_fotos"][-7:]   # últimos 7 días con fotos aptas
    reg = d[d.hay_registro == 1]
    datos_al = reg.fecha.max().date() if len(reg) else fin.date()
    antig = (hoy - datos_al).days
    texto = (f"En los últimos {ventana} días del registro hubo actividad visible en {activos} de {len(habiles)} días hábiles "
             f"con fotos aptas." if habiles else f"En los últimos {ventana} días del registro no hubo días hábiles con fotos aptas.")
    if sin_ev: texto += f" En {sin_ev} no se pudo determinar (fotos muy separadas para medir el cambio)."
    if antig > 2: texto += f" Los datos son al {datos_al:%d/%m/%Y} ({antig} días de antigüedad)."
    return dict(serie=filas, ventana=ventana, dias_habiles=len(habiles), dias_activos=activos, dias_sin_evidencia=sin_ev,
                dias_quietos=quietos, pct_activos=round(100 * activos / (activos + quietos)) if activos + quietos else None,
                dias_no_aptos=sum(x["estado"] == "no_apto" for x in ult),
                personas_7d=round(sum(x["personas"] for x in con_fotos) / len(con_fotos), 1) if con_fotos else None,
                datos_al=datos_al.isoformat(), antiguedad_dias=antig, umbral_cambio=UMBRALES["cambio_inactivo"],
                estados=ESTADOS_ACTIVIDAD, texto=texto)

def serie(d):
    """Serie para los gráficos de avance: [{f: fecha, prev: % previsto, obs: % observado}]."""
    return [dict(f=r.fecha.strftime("%Y-%m-%d"), prev=_num(r.avance_previsto), obs=_num(r.avance_observado)) for r in d.itertuples()]

def resumen_obra(pid):
    """Resumen compacto de una obra con datos: KPIs, estado y alertas.
    Las alertas son las de la IA (A-xx, src/alerts.py) más las del cruce con lo que declara la empresa ejecutora
    (C-xx, src/contratista.py); así el panel, las tarjetas, el seguimiento y el PDF las muestran todas."""
    from src import alerts, contratista, proyectos, ciclo_alertas, contratacion
    d = load(pid); k = kpis(d); est, txt = estado_texto(k); p = proyectos.obtener(pid)
    cz = contratista.cruce(p, d)
    # A-xx (cámara/IA) + C-xx (empresa ejecutora) + K-xx (contratación, datos oficiales verificados: src/contratacion.py).
    # Se guardan con su estado (src/ciclo_alertas.py): llegan solo las NO descartadas, con id, estado y vencida
    al = ciclo_alertas.sincronizar(pid, alerts.evaluate(d, k) + cz["alertas"] + contratacion.alertas(p), "obra")
    k["ultima_actualizacion"] = k["ultima_actualizacion"].isoformat()  # date -> texto (apto para JSON)
    return dict(d=d, kpis=k, estado=est, texto=txt, alertas=al, cruce=cz)  # cruce: ver src/contratista.cruce
