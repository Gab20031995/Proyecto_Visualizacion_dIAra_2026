"""Arma el PDF del reporte de un auditor: portada con resumen ejecutivo y una sección por proyecto asignado.
Recibe datos ya preparados (src/reporteria.py) y solo se encarga del diseño. La plantilla institucional
(color, logo, institución, unidad y pie) se configura en Administración → Reportes.

Biblioteca: ReportLab (platypus). El documento es una lista de "flowables" (Paragraph, Table, Image, Drawing,
PageBreak...) que ReportLab reparte en páginas; el encabezado y pie se dibujan en cada página con _pie().
Estructura del PDF:
    _portada(r)     indicadores generales, resumen ejecutivo por proyecto, "requiere atención"
    _proyecto(p)    una sección (desde página nueva) por proyecto; incluye "Salud de la cámara" (_camara: alertas
                    S-xx, fotos del período y cambios de encuadre, datos de reporteria._camara)
Fuentes: se usan las estándar (Helvetica), que solo cubren Latin-1. Por eso todo texto pasa por limpio()/t()."""
import io, re, threading
from xml.sax.saxutils import escape
from reportlab.graphics.shapes import Drawing, Line, PolyLine, String, Rect
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (BaseDocTemplate, Frame, Image, KeepTogether, PageBreak, PageTemplate, Paragraph, Spacer, Table,
                                TableStyle)

# Paleta. AZUL es el color principal y se reemplaza por el de la plantilla en construir() (ver _aplicar_color).
AZUL, TEXTO, GRIS, BORDE = colors.HexColor("#0b5cab"), colors.HexColor("#14202b"), colors.HexColor("#5b6b7a"), colors.HexColor("#dde3e9")
ROJO, VERDE, AMBAR, FONDO = colors.HexColor("#c0392b"), colors.HexColor("#2e7d4f"), colors.HexColor("#b07d00"), colors.HexColor("#f4f6f8")
ANCHO = A4[0] - 3.6 * cm  # ancho útil: página A4 menos márgenes izquierdo y derecho (1.8 cm cada uno)

# Estilos de texto
_ss = getSampleStyleSheet()
E = {
    "titulo": ParagraphStyle("t", parent=_ss["Title"], fontSize=22, leading=26, textColor=AZUL, alignment=0, spaceAfter=4),
    "sub": ParagraphStyle("s", parent=_ss["Normal"], fontSize=11, leading=15, textColor=GRIS),
    "h1": ParagraphStyle("h1", parent=_ss["Heading1"], fontSize=16, leading=20, textColor=TEXTO, spaceBefore=0, spaceAfter=4),
    "h2": ParagraphStyle("h2", parent=_ss["Heading2"], fontSize=11.5, leading=15, textColor=AZUL, spaceBefore=10, spaceAfter=4),
    "n": ParagraphStyle("n", parent=_ss["Normal"], fontSize=9, leading=12, textColor=TEXTO),       # texto normal
    "mu": ParagraphStyle("mu", parent=_ss["Normal"], fontSize=8, leading=10.5, textColor=GRIS),    # texto secundario
    "kv": ParagraphStyle("kv", parent=_ss["Normal"], fontSize=15, leading=18, textColor=TEXTO, alignment=TA_CENTER),  # valor de indicador
    "kl": ParagraphStyle("kl", parent=_ss["Normal"], fontSize=7.5, leading=9, textColor=GRIS, alignment=TA_CENTER),   # etiqueta de indicador
    "cel": ParagraphStyle("c", parent=_ss["Normal"], fontSize=8, leading=10, textColor=TEXTO),     # celda de tabla
}

def limpio(x):
    """Texto apto para las fuentes estándar del PDF: sin emojis ni símbolos fuera de Latin-1."""
    s = "" if x is None else str(x)
    for a, b in (("≥", ">="), ("≤", "<="), ("→", "->"), ("·", "-"), ("–", "-"), ("—", "-")): s = s.replace(a, b)
    return re.sub(r"[^\x09\x0a\x0d\x20-\xff]", "", s).strip()

def t(x):
    """limpio() + XML escapado, para usar dentro de Paragraph."""
    # Paragraph interpreta un mini-HTML: un "&" o "<" en datos del usuario rompería el PDF si no se escapa
    return escape(limpio(x))

def _hex(c):
    """Color de ReportLab -> "#rrggbb" para usar en <font color=...>."""
    return "#" + c.hexval()[2:]

def P(x, estilo="n"):
    """Paragraph desde texto plano (lo escapa). Si ya es Paragraph, lo devuelve igual."""
    return x if isinstance(x, Paragraph) else Paragraph(t(x), E[estilo])

def _tabla(filas, anchos, cabecera=True, zebra=True):
    """Tabla estándar del reporte: cabecera con el color principal, filas alternas y celdas con ajuste de línea."""
    datos = []
    for i, f in enumerate(filas):
        # Todo se envuelve en Paragraph para que el texto largo haga salto de línea dentro de la celda
        datos.append([c if isinstance(c, (Paragraph, Image, Drawing)) else
                      Paragraph(f'<font color="white"><b>{t(c)}</b></font>', E["cel"]) if cabecera and i == 0 else P(c, "cel") for c in f])
    tb = Table(datos, colWidths=anchos, repeatRows=1 if cabecera else 0)  # repeatRows: repite la cabecera si la tabla cambia de página
    st = [("GRID", (0, 0), (-1, -1), 0.4, BORDE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if cabecera: st.append(("BACKGROUND", (0, 0), (-1, 0), AZUL))
    if zebra: st.append(("ROWBACKGROUNDS", (0, 1 if cabecera else 0), (-1, -1), [colors.white, FONDO]))
    tb.setStyle(TableStyle(st))
    return tb

def _kpis(items):
    """Fila de indicadores: [(etiqueta, valor, color o None)]."""
    celdas = [[Paragraph(f'<font color="{_hex(c or TEXTO)}"><b>{t(v)}</b></font>', E["kv"]) for _, v, c in items],
              [P(e, "kl") for e, _, _ in items]]
    tb = Table(celdas, colWidths=[ANCHO / len(items)] * len(items))
    tb.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.4, BORDE), ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDE),
                            ("BACKGROUND", (0, 0), (-1, -1), FONDO), ("TOPPADDING", (0, 0), (-1, 0), 7), ("BOTTOMPADDING", (0, 1), (-1, 1), 7)]))
    return tb

def _v(k, campo, unidad):
    """Valor de un KPI con su unidad, o "-" si la obra no tiene registro (k None) o el dato no se mide (None)."""
    return "-" if not k or k[campo] is None else f"{k[campo]}{unidad}"

def _grafico_avance(serie, ancho=ANCHO, alto=150):
    """Avance previsto (línea continua) vs. observado por la IA (discontinua)."""
    # Dibujo vectorial: coordenadas con origen ABAJO a la izquierda (al revés que en SVG)
    d = Drawing(ancho, alto); x0, x1, y0, y1 = 32, ancho - 8, 18, alto - 10
    serie = [r for r in serie if r["prev"] is not None and r["obs"] is not None]  # datos reales: avance aún sin medir
    if len(serie) < 2: return d
    X = lambda i: x0 + (x1 - x0) * i / (len(serie) - 1); Y = lambda v: y0 + (y1 - y0) * v / 100  # índice -> x · porcentaje -> y
    for v in (0, 50, 100):  # líneas guía y etiquetas del eje Y
        d.add(Line(x0, Y(v), x1, Y(v), strokeColor=BORDE, strokeWidth=0.5)); d.add(String(2, Y(v) - 3, f"{v}%", fontSize=7, fontName="Helvetica", fillColor=GRIS))
    for i in (0, len(serie) // 2, len(serie) - 1):  # tres fechas en el eje X: inicio, medio y fin
        f = serie[i]["f"]; d.add(String(X(i) - 12, 4, f"{f[8:10]}/{f[5:7]}", fontSize=7, fontName="Helvetica", fillColor=GRIS))
    d.add(PolyLine([c for i, r in enumerate(serie) for c in (X(i), Y(r["prev"]))], strokeColor=AZUL, strokeWidth=1.8))
    d.add(PolyLine([c for i, r in enumerate(serie) for c in (X(i), Y(r["obs"]))], strokeColor=AMBAR, strokeWidth=1.8, strokeDashArray=[4, 3]))
    u = serie[-1]; d.add(Line(X(len(serie) - 1), Y(u["prev"]), X(len(serie) - 1), Y(u["obs"]), strokeColor=ROJO, strokeWidth=1.5))  # brecha al cierre
    d.add(Rect(x0 + 4, y1 - 12, 8, 3, fillColor=AZUL, strokeColor=None)); d.add(String(x0 + 15, y1 - 13, "Previsto (cronograma)", fontSize=7, fontName="Helvetica", fillColor=GRIS))
    d.add(Rect(x0 + 110, y1 - 12, 8, 3, fillColor=AMBAR, strokeColor=None)); d.add(String(x0 + 121, y1 - 13, "Observado (IA)", fontSize=7, fontName="Helvetica", fillColor=GRIS))
    return d

def _grafico_portada(proyectos, umbral):
    """VIS-06: una fila por obra (mismo orden que el resumen ejecutivo) y dos paneles con base común:
    izquierda, días desde la última foto (línea punteada = umbral de datos vigentes); derecha, alertas activas
    (rojo = altas, ámbar = resto). Barras y no tabla: la comparación entre obras se ve sin memorizar cifras."""
    n = len(proyectos)
    if not n: return None
    fila, et, sep, arriba = 16, 4.2 * cm, 0.6 * cm, 16
    ancho_p = (ANCHO - et - sep) / 2; barra = ancho_p - 1.1 * cm   # barra: deja lugar a la etiqueta del valor
    d = Drawing(ANCHO, arriba + n * fila + 14)
    dias = [p["datos_dias"] for p in proyectos]
    maxd = max([umbral * 2] + [x for x in dias if x is not None]); maxa = max([5] + [p["avisos"]["total"] for p in proyectos])
    y0 = arriba + n * fila   # Drawing: el origen está ABAJO
    x1, x2 = et, et + ancho_p + sep
    d.add(String(x1, y0 + 4, "Días desde la última foto", fontSize=7.5, fontName="Helvetica-Bold", fillColor=GRIS))
    d.add(String(x2, y0 + 4, "Alertas activas (rojo: gravedad alta)", fontSize=7.5, fontName="Helvetica-Bold", fillColor=GRIS))
    for i, p in enumerate(proyectos):
        y = y0 - (i + 1) * fila + 3
        nom = p["nombre"] if len(p["nombre"]) <= 30 else p["nombre"][:29] + "..."
        d.add(String(0, y + 2, limpio(nom), fontSize=8, fontName="Helvetica", fillColor=TEXTO))
        dd = p["datos_dias"]
        if dd is None:
            d.add(String(x1, y + 2, "sin fotos", fontSize=7.5, fontName="Helvetica", fillColor=ROJO))
        else:
            w = max(1, barra * dd / maxd)
            d.add(Rect(x1, y, w, 9, fillColor=ROJO if dd > umbral else VERDE, strokeColor=None))
            d.add(String(x1 + w + 3, y + 2, f"{dd} d", fontSize=7.5, fontName="Helvetica", fillColor=TEXTO))
        v = p["avisos"]; wa = barra * v["altas"] / maxa; wr = barra * (v["total"] - v["altas"]) / maxa
        if wa: d.add(Rect(x2, y, wa, 9, fillColor=ROJO, strokeColor=None))
        if wr: d.add(Rect(x2 + wa, y, wr, 9, fillColor=AMBAR, strokeColor=None))
        d.add(String(x2 + wa + wr + 3, y + 2, str(v["total"]), fontSize=7.5, fontName="Helvetica", fillColor=TEXTO))
    # ejes y umbral
    d.add(Line(x1, y0 - n * fila, x1, y0, strokeColor=BORDE, strokeWidth=0.6)); d.add(Line(x2, y0 - n * fila, x2, y0, strokeColor=BORDE, strokeWidth=0.6))
    xu = x1 + barra * umbral / maxd
    d.add(Line(xu, y0 - n * fila, xu, y0, strokeColor=TEXTO, strokeWidth=0.6, strokeDashArray=[2, 2]))
    d.add(String(xu + 2, y0 - n * fila - 9, f"{umbral} d", fontSize=7, fontName="Helvetica", fillColor=GRIS))
    return d

def titulo_actividad(a):
    """Hallazgo de la actividad observada (mismo criterio que el panel: proyecto.html, tituloActividad)."""
    if not a["dias_habiles"]: return f"Sin días hábiles con fotos aptas en los últimos {a['ventana']} días del registro"
    t = (f"{a['dias_quietos']} días hábiles sin actividad visible de {a['dias_habiles']}" if a["dias_quietos"] >= 3
         else f"Actividad visible en {a['dias_activos']} de {a['dias_habiles']} días hábiles")
    if a["antiguedad_dias"] > 3:
        f = a["datos_al"]; return t + f", hasta el {f[8:10]}/{f[5:7]}/{f[:4]} (hace {a['antiguedad_dias']} días)"
    return t + f" en los últimos {a['ventana']} días"

def _grafico_actividad(a, dias=30, alto=95):
    """Actividad de los últimos `dias` del registro, una columna por día (como el gráfico del panel, en compacto):
    barra verde = personas detectadas (día con actividad visible); franja roja = día hábil sin actividad visible;
    franja gris = sin evidencia; fondo celeste = no apto por lluvia; fondo gris = domingo/feriado o sin fotos aptas."""
    S = a["serie"][-dias:]
    d = Drawing(ANCHO, alto + 26)
    if not S: return d
    x0, x1, y0, y1 = 26, ANCHO - 4, 16, alto
    bw = (x1 - x0) / len(S); maxP = max([4] + [r["personas"] for r in S])
    Y = lambda v: y0 + (y1 - y0 - 10) * v / maxP
    fondo = {"no_apto": colors.HexColor("#d6e6f7"), "no_habil": FONDO, "sin_fotos": FONDO}
    for i, r in enumerate(S):
        x = x0 + i * bw; w = max(bw - 1, 1); e = r["estado"]
        if e in fondo: d.add(Rect(x, y0, w, y1 - y0, fillColor=fondo[e], strokeColor=None))
        if e == "activo": d.add(Rect(x, y0, w, max(Y(r["personas"]) - y0, 1.5), fillColor=VERDE, strokeColor=None))
        elif e == "quieto": d.add(Rect(x, y0, w, 4, fillColor=ROJO, strokeColor=None))
        elif e == "sin_evidencia": d.add(Rect(x, y0, w, 4, fillColor=GRIS, strokeColor=None))
    d.add(Line(x0, y0, x1, y0, strokeColor=BORDE, strokeWidth=0.6))
    d.add(String(0, Y(maxP) - 3, str(maxP), fontSize=7, fontName="Helvetica", fillColor=GRIS))
    d.add(String(0, y0 - 2, "0", fontSize=7, fontName="Helvetica", fillColor=GRIS))
    f0, f1 = S[0]["f"], S[-1]["f"]
    d.add(String(x0, 4, f"{f0[8:10]}/{f0[5:7]}", fontSize=7, fontName="Helvetica", fillColor=GRIS))
    d.add(String(x1 - 22, 4, f"{f1[8:10]}/{f1[5:7]}", fontSize=7, fontName="Helvetica", fillColor=GRIS))
    # leyenda en una línea, arriba
    ly = alto + 14; lx = x0
    for color, texto in ((VERDE, "Personas detectadas"), (ROJO, "Sin actividad visible"), (GRIS, "Sin evidencia"),
                         (colors.HexColor("#d6e6f7"), "No apto por lluvia"), (FONDO, "Sin fotos / no hábil")):
        d.add(Rect(lx, ly, 7, 7, fillColor=color, strokeColor=BORDE, strokeWidth=0.3)); d.add(String(lx + 10, ly + 1, texto, fontSize=7, fontName="Helvetica", fillColor=GRIS))
        lx += 12 + len(texto) * 3.6
    return d

def _color_estado(estado):
    """Color según el texto del estado (metrics.estado_texto)."""
    e = estado or ""
    return ROJO if "Atrasada" in e else AMBAR if "leve" in e else VERDE if "previsto" in e else GRIS

def _estado(p):
    return Paragraph(f"<font color='{_hex(_color_estado(p['estado']))}'><b>{t(p['estado'])}</b></font>", E["cel"])

def _pie(c, doc, info):
    """Encabezado (franja de color con título y período) y pie (institución, texto del pie y número de página).
    Se dibuja directamente en el lienzo de cada página (canvas), fuera del flujo de contenido."""
    c.saveState()
    c.setFillColor(AZUL); c.rect(0, A4[1] - 1.1 * cm, A4[0], 1.1 * cm, fill=1, stroke=0)
    pl = info.get("plantilla") or {}
    c.setFillColor(colors.white); c.setFont("Helvetica-Bold", 10); c.drawString(1.8 * cm, A4[1] - 0.72 * cm, "dIAra")  # la institución va en portada y pie
    c.setFont("Helvetica", 8.5); c.drawRightString(A4[0] - 1.8 * cm, A4[1] - 0.72 * cm, limpio(f"{info['titulo']} - {info['periodo_txt']}"))
    c.setFillColor(GRIS); c.setFont("Helvetica", 7)
    c.drawString(1.8 * cm, 1.0 * cm, limpio(" - ".join(x for x in (pl.get("institucion"), pl.get("pie")) if x))[:150])
    c.drawRightString(A4[0] - 1.8 * cm, 1.0 * cm, f"Página {doc.page}")
    c.restoreState()

# ---------- secciones ----------
def _encabezado_institucional(pl):
    """Logo (si se cargó) + institución y unidad, a la izquierda de la portada."""
    texto = Paragraph(f"<b>{t(pl.get('institucion'))}</b>" + (f"<br/><font color='#5b6b7a'>{t(pl.get('unidad'))}</font>" if pl.get("unidad") else ""),
                      ParagraphStyle("inst", parent=E["n"], fontSize=11, leading=14))
    if not pl.get("logo"): return [texto, Spacer(1, 14)]
    try:
        # Alto fijo de 1.6 cm conservando la proporción; si queda muy ancho, se limita a 6 cm
        img = Image(pl["logo"]); alto = 1.6 * cm; img.drawWidth = img.imageWidth * alto / img.imageHeight; img.drawHeight = alto
        if img.drawWidth > 6 * cm: img.drawHeight *= 6 * cm / img.drawWidth; img.drawWidth = 6 * cm
    except Exception:
        return [texto, Spacer(1, 14)]  # logo dañado o ilegible: el reporte se genera igual, sin logo
    tb = Table([[img, texto]], colWidths=[img.drawWidth + 10, ANCHO - img.drawWidth - 10])
    tb.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    return [tb, Spacer(1, 14)]

def _portada(r):
    """Primera página: identificación, indicadores de todos los proyectos, resumen ejecutivo y pendientes."""
    e = [Spacer(1, 4)] + _encabezado_institucional(r.get("plantilla") or {}) + [P(r["titulo"], "titulo"),
         P(f"Período: {r['periodo_txt']}  |  Emitido: {r['emitido_txt']}", "sub"),
         P(f"Para: {r['usuario']['nombre']} ({r['usuario']['correo']})", "sub"), Spacer(1, 10)]
    # Titular: lo que pasó en el período (reporteria.titular). Va antes que cualquier número.
    e += [Paragraph(t(x), ParagraphStyle("tit", parent=E["n"], fontSize=11, leading=15, spaceAfter=3)) for x in r.get("titular", [])]
    e.append(Spacer(1, 8))
    T = r["totales"]
    # Verde solo si el cero es creíble: con obras sin datos recientes, "0 alertas" no significa "todo bien" (Cairo, P9)
    fresco = not T["sin_datos_recientes"]
    ok = lambda v, mal=ROJO: mal if v else (VERDE if fresco else None)
    items = [("Proyectos", T["proyectos"], None), ("Sin datos recientes", T["sin_datos_recientes"], ROJO if T["sin_datos_recientes"] else VERDE)]
    if T["atrasados"] is not None: items.append(("Atrasados", T["atrasados"], ok(T["atrasados"])))   # None: ninguna obra mide avance
    items += [("Alertas de gravedad alta", T["alertas_altas"], ok(T["alertas_altas"])), ("Alertas vencidas", T["alertas_vencidas"], ok(T["alertas_vencidas"])),
              ("Cámaras con alertas", T["camaras_con_alertas"], ok(T["camaras_con_alertas"])),
              ("Observaciones abiertas", T["obs_abiertas"], None), ("Aportes por revisar", T["aportes_pendientes"], AMBAR if T["aportes_pendientes"] else None)]
    e.append(_kpis(items))
    g = _grafico_portada(r["proyectos"], r.get("vigencia_dias", 3))
    if g: e += [P("Cómo están sus obras", "h2"), g]   # VIS-06: comparación visual antes de la tabla
    e.append(P("Resumen ejecutivo", "h2"))
    filas = [["Proyecto", "Estado", "Avance prev. / obs.", "Último dato", "Alertas", "Cámara", "Obs. abiertas", "Aportes por revisar"]]
    for p in r["proyectos"]:
        k = p["kpis"]; v = p["avisos"]
        avance = f"{k['previsto']}% / {k['observado']}%" if k and k["observado"] is not None else "Sin medir"
        dd = p["datos_dias"]
        ultimo = Paragraph("Sin fotos" if dd is None else f"<font color='{_hex(GRIS if p['datos_vigentes'] else ROJO)}'>{'hoy' if dd == 0 else f'hace {dd} d'}</font>", E["cel"])
        filas.append([Paragraph(f"<b>{t(p['nombre'])}</b><br/><font color='#5b6b7a' size='7'>{t(p['ubicacion'])} - {t(p['institucion'])}</font>", E["cel"]),
                      _estado(p), avance, ultimo,
                      Paragraph(f"{v['total']}" + (f" <font color='{_hex(ROJO)}'>({v['altas']} alta{'s' if v['altas'] > 1 else ''})</font>" if v["altas"] else ""), E["cel"]),
                      _celda_camara(p["camara"]), p["obs_abiertas"], p["aportes_pendientes"]])
    # Anchos medidos para que ningún encabezado se corte a mitad de palabra
    e.append(_tabla(filas, [3.6 * cm, 2.0 * cm, 2.3 * cm, 1.9 * cm, 1.9 * cm, 1.8 * cm, 1.7 * cm, ANCHO - 15.2 * cm]))
    e.append(P("Requiere atención", "h2"))
    e += [P(f"- {x}") for x in r["atencion"]] or [P("Sin asuntos pendientes.")]
    e += [Spacer(1, 10), P("Cómo leer este reporte: el avance observado es una estimación de la IA a partir de las imágenes de la cámara; "
                           "en las obras donde todavía no se mide (la IA cuenta personas y vehículos, pero medir el avance requiere un modelo "
                           "entrenado con fotos de cada obra) se informa la actividad que registra la cámara. "
                           "Si el último dato de una obra tiene más de " + str(r.get("vigencia_dias", 3)) + " días, sus indicadores describen ese "
                           "momento y no el período: se muestran en gris. "
                           "una alerta indica necesidad de revisión, no prueba de incumplimiento. Las alertas de cámara (S-xx) indican que la "
                           "evidencia se está perdiendo o cambió (cámara caída, poca cobertura, cambio de encuadre), no que la obra esté "
                           "atrasada. Cada alerta muestra su estado de gestión (Abierta, En revisión, Justificación solicitada, Confirmada); "
                           "las descartadas por el auditor no se incluyen y una alerta 'vencida' lleva más días sin atender que el plazo "
                           "configurado. El clima es la mediana de varias fuentes meteorológicas y se indica su nivel de confianza.", "mu")]
    return e

def _proyecto(p):
    """Sección de un proyecto (p: dict de reporteria.datos_proyecto). Siempre empieza en página nueva."""
    e = [PageBreak(), P(p["nombre"], "h1"),
         Paragraph(f"<font color='{_hex(_color_estado(p['estado']))}'><b>{t(p['estado'])}</b></font>"
                   f"<font color='#5b6b7a'>  |  {t(p['id'])} - {t(p['ubicacion'])}</font>", E["n"])]
    viejo = not p["datos_vigentes"]
    if viejo:   # la antigüedad del dato va en primer plano: todo lo que sigue describe ese momento
        e.append(Paragraph(f"<font color='{_hex(ROJO)}'><b>" + (t("No se ha recibido ninguna foto de la cámara.") if p["datos_dias"] is None else
                           t(f"Último dato de hace {p['datos_dias']} días ({p['camara']['ultima_foto'][:10]}): los indicadores describen ese momento, no el período.")) +
                           "</b></font>", E["n"]))
    e.append(Spacer(1, 6))
    # Ficha (izquierda) y última imagen de la cámara (derecha) en la misma fila: antes la foto saltaba sola a otra página
    f = p["ficha"]
    pares = [("Institución", f.get("institucion")), ("Contratista", f.get("contratista")), ("N.º contratación", f.get("contratacion")),
             ("Monto", f.get("monto")), ("Plazo", f.get("plazo")), ("Entrega", f.get("entrega")), ("Fuente", f.get("fuente")),
             ("Cronograma", f.get("cronograma")), ("Cámara", f.get("camara")), ("Coordenadas", f.get("coordenadas"))]
    pares = [x for x in pares if x[1] or x[0] in ("Contratista", "N.º contratación", "Monto", "Plazo")]   # entrega y fuente solo si existen
    a_ficha = ANCHO - 6.6 * cm if p["imagen"] else ANCHO
    ficha = _tabla([[Paragraph(f"<b>{t(a)}</b>", E["cel"]), b or "-"] for a, b in pares], [2.7 * cm, a_ficha - 2.7 * cm], cabecera=False)
    foto = None
    if p["imagen"]:
        try: foto = [Image(p["imagen"]["ruta"], width=6.2 * cm, height=6.2 * cm * 400 / 640), Paragraph(t(p["imagen"]["pie"]), E["mu"])]
        except Exception: foto = [P("No se pudo incluir la última imagen de la cámara.", "mu")]
    if foto:
        fila = Table([[ficha, foto]], colWidths=[a_ficha, 6.6 * cm])
        fila.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (0, 0), 8),
                                  ("RIGHTPADDING", (1, 0), (1, 0), 0)]))
        e.append(fila)
    else:
        e.append(ficha)
    k = p["kpis"]
    gris = lambda c: GRIS if viejo else c   # con datos viejos, ningún indicador de la obra se pinta como "bien" ni "mal"
    if k:  # bloques que dependen del registro diario de la IA
        b = k["brecha"]
        if k["avance_medido"]:
            fila = _kpis([("Avance previsto", _v(k, "previsto", "%"), None), ("Avance observado (IA)", _v(k, "observado", "%"), None),
                          ("Brecha", _v(k, "brecha", " pts"), gris(None if b is None else ROJO if b <= -10 else VERDE if b > -3 else AMBAR)),
                          ("Productividad semanal", f"{k['productividad']}%", ROJO if k["productividad"] < 50 else None),
                          ("Alertas activas", p["n_alertas"], ROJO if p["n_altas"] else None)])
            texto = f"Datos de cámara al {p['datos_al']}. {p['texto_estado']}"
        else:   # avance sin medición: lo que la cámara SÍ mide (metrics.actividad, ítem VIS-01); conteos, no porcentajes
            a = p["actividad"]
            fila = _kpis([("Días con actividad visible", f"{a['dias_activos']} de {a['dias_habiles']}", gris(None)),
                          ("Días sin actividad visible", a["dias_quietos"], gris(ROJO if a["dias_quietos"] >= 3 else None)),
                          ("Días sin evidencia", a["dias_sin_evidencia"], gris(None)),
                          ("Personas por día (7 d)", "-" if a["personas_7d"] is None else a["personas_7d"], gris(None)),
                          ("Alertas de la obra", p["n_alertas"], ROJO if p["n_altas"] else None)])
            texto = a["texto"]
        if k["avance_medido"]:   # título = hallazgo (Cairo P2)
            graf = [P(f"Brecha de {k['brecha']} pts al {p['datos_al']}", "h2"), P("Avance previsto (cronograma) frente al observado por la IA", "mu"), _grafico_avance(p["serie"])]
        else:
            graf = [P(titulo_actividad(a), "h2"), P("Actividad observada por la cámara, últimos 30 días del registro", "mu"), _grafico_actividad(a)]
        e += [Spacer(1, 8), fila, P(texto, "mu"), *graf]
        e += [P("Resumen de la IA", "h2")] + [P(f"- {x}") for x in p["resumen_ia"]]
    else:
        e += [Spacer(1, 6), P("Esta obra aún no tiene registro diario de la IA (avance y recursos detectados).", "mu")]
    # Alertas de la obra (A, C y K; las de contratación existen también sin registro diario)
    e.append(P("Alertas de la obra", "h2"))
    e.append(_tabla_alertas(p["alertas"]) if p["alertas"] else P("Sin alertas activas."))
    e += _camara(p["camara"])
    # Clima, observaciones y aportes: las secciones sin contenido se resumen en UNA línea (Cairo, P6: no gastar
    # espacio en "sin datos"; antes ocupaban media página por obra)
    c, vacias = p["clima"], []
    if c["dias"]:
        e += [P(f"Clima del período ({c['dias']} días con registro)", "h2"), P(c["resumen"])]
        if c["filas"]:
            e.append(_tabla([["Fecha", "Lluvia", "Origen", "Confianza", "Máx / Mín", "Día apto"]] + c["filas"],
                            [2.3 * cm, 1.6 * cm, 4.3 * cm, 2.0 * cm, 2.4 * cm, ANCHO - 12.6 * cm]))
    else: vacias.append("registro de clima")
    if p["observaciones"]:
        e.append(P("Observaciones del auditor", "h2"))
        e.append(_tabla([["Fecha", "Estado", "Observación", "Autor"]] + [[o["fecha"], o["estado"], o["texto"], o["autor"]] for o in p["observaciones"]],
                        [2.0 * cm, 3.0 * cm, ANCHO - 9.2 * cm, 4.2 * cm]))
    else: vacias.append("observaciones del auditor")
    if p["aportes"]:
        e.append(P("Aportes ciudadanos del período", "h2"))
        e.append(_tabla([["Fecha", "Tipo", "Aporte", "Estado"]] + [[a["fecha"], a["tipo"], a["texto"], a["estado"]] for a in p["aportes"]],
                        [2.0 * cm, 2.6 * cm, ANCHO - 7.0 * cm, 2.4 * cm]))
    else: vacias.append("aportes ciudadanos")
    if vacias:
        e += [Spacer(1, 8), P("En el período no hubo " + (", ".join(vacias[:-1]) + " ni " + vacias[-1] if len(vacias) > 1 else vacias[0]) + ".", "mu")]
    return e

def _estado_alerta(a):
    """Estado de gestión de una alerta (src/ciclo_alertas.py); en rojo si está vencida (sin atender más del plazo)."""
    texto = a.get("estado") or "Abierta"
    if a.get("vencida"):
        return Paragraph(f"<font color='{_hex(ROJO)}'><b>{t(texto)}</b><br/>vencida ({a['dias_abierta']} d)</font>", E["cel"])
    return P(texto, "cel")

def _tabla_alertas(alertas):
    """Tabla de alertas (de la obra o de la cámara) con su estado de gestión. Las descartadas ya no llegan aquí."""
    return _tabla([["Código", "Gravedad", "Período", "Estado", "Descripción"]] +
                  [[a["codigo"], a["gravedad"], a["periodo"], _estado_alerta(a), a["descripcion"]] for a in alertas],
                  [1.4 * cm, 2.05 * cm, 2.3 * cm, 2.4 * cm, ANCHO - 8.15 * cm])

def _celda_camara(c):
    """Celda "Cámara" del resumen ejecutivo: códigos de las alertas S-xx (en rojo si hay una alta) o "OK"."""
    if not c["n_alertas"]: return Paragraph(f"<font color='{_hex(VERDE)}'>OK</font>", E["cel"])
    return Paragraph(f"<font color='{_hex(ROJO if c['n_altas'] else AMBAR)}'><b>{t(', '.join(c['codigos']))}</b></font>", E["cel"])

def _camara(c):
    """Bloque "Salud de la cámara" de un proyecto (c = reporteria._camara): indicadores, alertas S-xx y cambios de encuadre."""
    e = [P("Salud de la cámara", "h2")]
    if not c["hay_fotos"]:
        e.append(P("No se ha recibido ninguna foto de la cámara de esta obra."))
    else:
        d = c["dias_sin_fotos"]
        e += [_kpis([(f"Última foto ({c['ultima_foto'][11:]})", c["ultima_foto"][:10], ROJO if d > 2 else None),
                     ("Días desde la última foto", d, ROJO if d > 2 else VERDE),
                     ("Cobertura últimos 7 días", "-" if c["cobertura_7d"] is None else f"{c['cobertura_7d']}%",
                      None if c["cobertura_7d"] is None else ROJO if c["cobertura_7d"] < 60 else VERDE),
                     ("Fotos en el período", c["fotos_periodo"], None),
                     ("Días sin fotos en el período", f"{c['dias_sin_fotos_periodo']} de {c['dias_periodo']}",
                      ROJO if c["dias_sin_fotos_periodo"] else VERDE)]),
              P(f"Horario de captura: {c['horario']}. Fotos esperadas por día: "
                f"{c['esperadas_dia'] if c['esperadas_dia'] is not None else 'sin configurar (no se mide la cobertura)'}.", "mu")]
    e.append(_tabla_alertas(c["alertas"]) if c["alertas"] else P("La cámara no tiene alertas."))
    if c["cambios"]:
        e += [Spacer(1, 4), P("Cambios de encuadre detectados (revíselos en el panel: Cámara -> Cambios de encuadre)", "mu"),
              _tabla([["Fecha", "Clasificación", "Revisión"]] + [[x["fecha"], x["clasificacion"], x["estado"]] for x in c["cambios"]],
                     [2.3 * cm, ANCHO - 5.3 * cm, 3.0 * cm])]
    return e

# El color de la plantilla modifica variables globales del módulo (AZUL y estilos). El candado evita que dos PDF
# generados al mismo tiempo (FastAPI atiende peticiones en varios hilos) se mezclen los colores.
_tema = threading.Lock()

def _aplicar_color(hexcolor):
    """Cambia el color principal de la plantilla (encabezado, títulos, cabeceras de tabla y gráfico)."""
    global AZUL
    AZUL = colors.HexColor(hexcolor)
    E["titulo"].textColor = AZUL; E["h2"].textColor = AZUL

def construir(r):
    """r: dict armado por reporteria.preparar(). Devuelve los bytes del PDF."""
    with _tema:  # el color de la plantilla es global al módulo: un PDF a la vez
        _aplicar_color((r.get("plantilla") or {}).get("color") or "#0b5cab")
        return _construir(r)

def _construir(r):
    b = io.BytesIO()
    doc = BaseDocTemplate(b, pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm, topMargin=1.7 * cm, bottomMargin=1.6 * cm,
                          title=limpio(r["titulo"]), author="dIAra - CGR", subject=limpio(r["periodo_txt"]))
    doc.addPageTemplates([PageTemplate(id="p", frames=[Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="f")],
                                       onPage=lambda c, d: _pie(c, d, r))])
    e = _portada(r)
    for p in r["proyectos"]: e += _proyecto(p)
    doc.build(e)
    return b.getvalue()
