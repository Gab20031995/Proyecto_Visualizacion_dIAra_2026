"""Sugerencias para el formulario de la obra en Administración (botones «Usar lo que manda la cámara» y «Usar las
fechas de la contratación»). Solo SUGIEREN: el administrador ve los valores en el formulario, los ajusta si quiere y
decide si guarda. Nada se escribe en la base desde aquí.

    captura(pid)  frecuencia y horario que la cámara cumple en la práctica, medidos con las fotos recibidas
                  (tabla imagenes): intervalo típico entre fotos del mismo día y la franja de horas donde caen el 90 %.
    plazo(pid)    fechas de inicio y fin del contrato según la contratación cargada (src/contratacion.py), prefiriendo
                  un procedimiento VERIFICADO; si solo hay propuestos, lo avisa."""
import pandas as pd
from src import store, contratacion

INTERVALOS = [1, 2, 5, 10, 15, 20, 30, 45, 60, 90, 120]   # valores redondos que suelen configurarse en una cámara


def captura(pid, dias=60):
    """{intervalo_min, desde, hasta, fotos_dia, dias, texto} con lo observado en los últimos `dias` días con fotos,
    o None si la cámara no envió fotos."""
    d = store._df("SELECT fecha, hora FROM imagenes WHERE project_id=?", [pid])
    if not len(d): return None
    d["ts"] = pd.to_datetime(d.fecha.astype(str) + " " + d.hora.astype(str), errors="coerce")
    d = d.dropna(subset=["ts"])
    ultimos = sorted(d.fecha.astype(str).unique())[-dias:]
    d = d[d.fecha.astype(str).isin(ultimos)].sort_values("ts")
    if not len(d): return None
    gaps = d.groupby("fecha").ts.diff().dt.total_seconds().div(60).dropna()
    gaps = gaps[gaps > 0]
    med = float(gaps.median()) if len(gaps) else None
    intervalo = min(INTERVALOS, key=lambda x: abs(x - med)) if med else None
    h = d.ts.dt.hour
    desde, hasta = f"{int(h.quantile(.05)):02d}:00", f"{int(h.quantile(.95)):02d}:59"   # franja del 90 % de las fotos
    fotos_dia = int(d.groupby("fecha").size().median())
    texto = (f"La cámara envió una foto cada ~{round(med)} min, de {desde} a {hasta} ({fotos_dia} fotos por día en la mediana; "
             f"últimos {len(ultimos)} días con fotos)." if med else f"Pocas fotos por día ({fotos_dia}): no se puede medir la frecuencia.")
    if intervalo:   # cámara que cumple poco: con esa frecuencia deberían llegar muchas más fotos por día
        esperadas = (int(hasta[:2]) * 60 + 59 - int(desde[:2]) * 60) // intervalo + 1
        if fotos_dia < 0.5 * esperadas:
            texto += f" Ojo: con esa frecuencia deberían llegar ~{esperadas} por día; la cámara envía muchas menos (revise la cámara)."
    return dict(intervalo_min=intervalo, desde=desde, hasta=hasta, fotos_dia=fotos_dia, dias=len(ultimos), texto=texto)


def plazo(pid):
    """{inicio, fin, verificado, numero, texto} desde la contratación cargada, o None si no hay ninguna con fechas."""
    L = [k for k in contratacion.listar(pid) if k["fecha_inicio"] or k["fecha_adjudicacion"] or k["fecha_fin_prevista"]]
    if not L: return None
    k = sorted(L, key=lambda x: x["revision"] != "Verificado")[0]   # primero los verificados
    inicio = k["fecha_inicio"] or k["fecha_adjudicacion"]
    notas = []
    if not k["fecha_inicio"] and k["fecha_adjudicacion"]: notas.append("la fecha de inicio no es pública: se usa la de adjudicación")
    if not k["fecha_fin_prevista"]: notas.append("sin fecha de fin prevista")
    if k["revision"] != "Verificado": notas.append("dato sin verificar (Contratación → «Marcar verificado»)")
    return dict(inicio=inicio, fin=k["fecha_fin_prevista"], verificado=k["revision"] == "Verificado", numero=k["numero"],
                texto=f"Según {k['numero']} ({k['fuente']})" + (": " + "; ".join(notas) if notas else "") + ".")
