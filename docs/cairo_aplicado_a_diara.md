# dIAra · Revisión de las visualizaciones con los principios de Alberto Cairo

Referencia: Alberto Cairo, *The Functional Art: An Introduction to Information Graphics and Visualization*
(New Riders, 2012). Las páginas citadas son las del PDF del equipo. Este documento **resume con palabras propias**
las ideas que aplican a dIAra; no reproduce el libro, que no debe subirse al repositorio (tiene derechos de autor).

Fecha: 2026-11-26. Complementa [`propuesta_mejoras_cgr.md`](propuesta_mejoras_cgr.md) y
[`backlog_mejoras.md`](backlog_mejoras.md). Los ítems nuevos llevan el prefijo **VIS-**.

---

## 1. Los principios que usamos (resumen)

| # | Principio | Idea central | Dónde (pág.) |
|---|---|---|---|
| P1 | **La función restringe la forma** | Un gráfico es una herramienta. Antes de elegir la forma hay que listar las tareas que debe permitir: presentar, comparar, ordenar, relacionar. La forma no la decide el gusto. | cap. 2, p47–61 |
| P2 | **Crítica basada en preguntas** | Escribir las preguntas que un lector real querría responder y comprobar si el gráfico las responde en pocos segundos sin memorizar números. Si hay que leer, memorizar y ordenar cifras mentalmente, el gráfico no está haciendo su trabajo. | cap. 2, p50, p60–61 |
| P3 | **Variables derivadas** | A veces el dato útil no es el absoluto sino uno calculado: tasas, proporciones, diferencias. Si lo que importa es la diferencia entre dos series, conviene graficar la diferencia y no las dos líneas. | cap. 2, p53; cap. 6, p149–151 |
| P4 | **Jerarquía de la percepción (Cleveland y McGill)** | Comparamos con más precisión posiciones sobre una escala común. Después vienen la longitud, la dirección y el ángulo, luego el área, el volumen y, al final, el color o la saturación. Para comparar con precisión se usan barras o puntos alineados. Para ver patrones generales sirven el color y los mapas. | cap. 6, p146–155 |
| P5 | **Presentar y explorar, en capas** | Un buen gráfico presenta (resume lo importante) y también permite explorar. Se organiza como una cebolla: primero una capa de entrada con el resumen, después capas con más detalle, en un orden lógico. | cap. 4, p99, p107–111 |
| P6 | **Buscar profundidad, no "simplificar"** | Los gráficos aclaran, no simplifican. No hay que subestimar al lector ni gastar espacio en adornos que no ayudan a entender. | cap. 4, p101–106, p113–114 |
| P7 | **Redundancia para formas poco comunes** | Cuanto menos familiar es la forma de un gráfico, más explicación necesita sobre cómo leerlo. | cap. 4, p114 |
| P8 | **Rueda de la visualización** | Cada gráfico se ubica entre extremos en tensión: abstracción–figuración, funcionalidad–decoración, densidad–ligereza, multidimensionalidad–unidimensionalidad, originalidad–familiaridad, novedad–redundancia. Sirve para planificar, no como medida exacta. | cap. 3, p73–81 |
| P9 | **Percepción preatentiva y Gestalt** | El cerebro detecta diferencias de tono o color antes que de forma: se usa para destacar lo que importa. Lo relacionado va junto (proximidad) y se parece (similitud). Se separa con espacio en blanco, no llenando todo de recuadros. | cap. 6, p138–145 |
| P10 | **Interacción: visibilidad, respuesta, restricciones, consistencia** | Lo indispensable debe verse siempre y no quedar escondido detrás de un clic o del mouse. Cada acción debe tener una respuesta visible. Los controles deben verse y funcionar igual en todas las pantallas. Mantra de Shneiderman: *primero el panorama, después acercar y filtrar, y los detalles a pedido*. | cap. 9, p212–222 |

---

## 2. Auditoría de las visualizaciones de dIAra

Método (P2): para cada vista, las preguntas que se hace el **auditor de la CGR** y si se responden de un vistazo.

| Vista | Preguntas del auditor | ¿Se responden? | Principio |
|---|---|---|---|
| **Panel → Resumen, obras reales** | ¿La obra tiene actividad? ¿Qué tengo que revisar hoy? | **No.** En las 3 obras reales la capa de entrada muestra "⚪ Avance sin medición", indicadores con "—" y un mensaje en lugar del gráfico. Lo que sí se mide (personas, índice de cambio, fotos, alertas) está repartido en otras secciones. | P5, P1 |
| **Gráfico de avance previsto frente a observado** | ¿Cuánto atraso hay y está creciendo o disminuyendo? | **Solo en parte.** Muestra las dos líneas y la brecha del último día. Para ver si la brecha crece hay que comparar mentalmente la distancia entre las dos líneas a lo largo del tiempo. | P3, P4 |
| **Mapa de calor día × hora de la cámara** | ¿En qué días y horas llegaron fotos? ¿Cuántas llegaron ayer frente a las esperadas? | Lo primero **sí**: el color sirve para ver patrones generales (P4, excepción para patrones). Lo segundo **no**: la saturación no permite comparar cantidades, el mapa **no tiene leyenda de la escala de color** y el detalle del día solo aparece al pasar el mouse, así que no se ve en celular ni en tableta. | P4, P7, P10 |
| **Gráfico de clima (lluvia y temperatura)** | ¿Llovió lo suficiente para justificar que no se trabajara? | **Solo en parte.** Las barras de lluvia no marcan el umbral de 5 mm que decide si un día es "no apto". La línea de temperatura comparte el espacio vertical con otra escala y no aporta a esa pregunta. | P1, P6 |
| **Seguimiento (administración)** | ¿Qué obras están peor y en qué? | El gráfico de brecha por obra **sí** responde: barras ordenadas sobre una base común (P4). La **tabla** de 13 columnas obliga a leer y memorizar cifras para comparar cobertura, plazo y alertas entre obras. | P2, P4 |
| **Tarjetas de los Home** | ¿Cuál obra miro primero? | **Sí**, en general: están ordenadas por urgencia y tienen avisos. Las barras de avance quedan vacías en las obras reales (sin medición). | P5 |
| **Portada del PDF** | ¿Cómo están todas mis obras? | **Solo en parte.** El resumen ejecutivo es una tabla de números, sin ninguna forma visual que permita comparar las obras. | P2, P4 |
| **Calendario del panel** | ¿Qué pasó cada día? | **Sí**: usa el color como categoría (P9). Pendiente: revisar el contraste entre verde y rojo para personas con daltonismo. | P9 |

---

## 3. Mejoras propuestas (épica VIS)

| ID | Mejora | Principio | Prioridad | Tamaño | Relación con el backlog |
|---|---|---|---|---|---|
| **VIS-01** | **Capa de entrada para obras sin avance medido**: reemplazar los "—" por lo que sí se mide. Indicadores: días con actividad visible en los últimos 7 y 30 días, última foto, cobertura, alertas abiertas o vencidas. Gráfico "**actividad observada**": personas por día en barras, con el índice de cambio y los días no aptos marcados. | P5, P1, P6 | Alta | M | Concreta **UX-01** |
| **VIS-02** | **Brecha como variable derivada**: debajo del gráfico de avance, una franja con la serie de la brecha (barras divergentes alrededor de cero) para ver si el atraso crece o se recupera. | P3, P4 | Alta | S | — |
| **VIS-03** | **Mapa de calor en capas**: arriba, una franja de **barras de fotos por día** con la línea de fotos esperadas (comparación precisa). En el medio, el mapa de calor (patrón). Abajo, la franja de calidad. Además, una **leyenda de la escala de color**, y que **un clic o toque sobre un día** abra su detalle (no solo al pasar el mouse). | P4, P5, P7, P10 | Alta | M | Completa **EDA-01** |
| **VIS-04** | **Gráfico de clima según su función**: línea del umbral de "no apto" (5 mm), días no aptos destacados y la temperatura en un gráfico aparte o fuera. | P1, P6 | Media | S | — |
| **VIS-05** | **Seguimiento sin memorizar**: en la tabla, barras pequeñas dentro de las celdas para cobertura, plazo consumido y alertas, y ordenar por riesgo. | P2, P4 | Media | M | Prepara **SEG-01** |
| **VIS-06** | **Portada del PDF con forma visual**: gráfico de puntos por obra (plazo consumido frente a cobertura o actividad) junto a la tabla. | P2, P4 | Media | M | — |
| **VIS-07** | **Accesibilidad del color**: revisar la paleta del calendario y de los estados para personas con daltonismo (no depender solo de rojo y verde; sumar íconos o textura). | P9 | Baja | S | — |
| **VIS-08** | **Explicaciones de lectura** ("cómo leer este gráfico") breves y consistentes en los gráficos menos comunes: mapa de calor, panel antes/después de encuadre. | P7, P10 | Baja | S | — |

**Orden sugerido:** VIS-01 → VIS-02 → VIS-03. Son las que más cambian lo que ve el auditor al abrir una obra real hoy.

### Estado

- **VIS-01, hecho (2026-11-26).** `metrics.actividad()` usa las mismas reglas que A-05. Si el avance no se mide, el
  panel muestra indicadores de actividad y el gráfico «Actividad observada»: dos paneles con el mismo eje de fechas
  (personas e índice de cambio con el umbral de A-05) y bandas para lluvia, domingos o feriados y días sin fotos; un clic
  en un día lo abre en el calendario. Las tarjetas muestran una barra apilada y el PDF, los mismos indicadores.
  Decisiones tomadas con los datos reales:
  - **Lo observado manda sobre la lluvia.** En Limoncito la mayoría de los días con lluvia tuvieron obreros a la vista.
  - **Se muestran conteos, no porcentajes.** En Ticabán, «100 %» escondía que 7 de 8 días no se podían juzgar.
  - **No se mezclan escalas en un mismo eje.** Por eso son dos paneles separados.
- **VIS-03, hecho (2026-11-27).** El gráfico de la cámara quedó en tres capas sobre el mismo eje de días: barras de
  fotos por día con la línea de fotos esperadas (ámbar si no se alcanzan; P4, comparación precisa), el mapa de calor
  día × hora (patrón) y la franja de calidad para la IA. Tiene leyenda con la escala de color y las etiquetas de horas
  y escala en un eje fijo que no se pierde al desplazar. Un **clic o toque** en un día abre su detalle: fotos recibidas
  frente a esperadas, horario, aptas para la IA, una muestra de 8 fotos repartidas en el día y el enlace al calendario
  (P10: antes solo se veía al pasar el mouse). Al abrir, el gráfico se ubica en el último día con fotos.
- **VIS-04, hecho (2026-11-27).** «¿La lluvia explica los días sin trabajo?»: barras de lluvia en dos tonos según el
  umbral de día no apto (5 mm, línea punteada), escala recortada a 30 mm para que el umbral se vea (las barras que lo
  superan llevan muesca), franja de personas detectadas con el mismo eje y la variable derivada en texto («de N días no
  aptos, en M igual se trabajó»; días hábiles sin personas que la lluvia no explica). La temperatura salió del gráfico.
- **VIS-05, hecho (2026-11-27).** Seguimiento: obras ordenadas por riesgo y 7 columnas con barras en la celda (último
  dato con el umbral, avance previsto/observado, gasto frente al plan a la misma fecha con marca, plazo, alertas por
  gravedad, cobertura de la cámara) en lugar de 14 columnas de cifras. El CSV no cambia.
- **VIS-06, hecho (2026-11-27).** Portada del PDF: «Cómo están sus obras», dos paneles de barras alineados por obra
  (días desde la última foto con el umbral; alertas activas con las altas en rojo). Se descartó el gráfico «plazo frente
  a cobertura»: hoy ninguna obra tiene fechas de plazo ni frecuencia de captura configuradas y saldría vacío.
- **VIS-07, hecho (2026-11-29).** El color deja de ser el único código donde rojo, verde y ámbar separan categorías:
  en el calendario, cuadriculado (sin maquinaria con clima apto), puntos (revisar), rayas (fotos no aptas) y borde
  punteado (sin personas detectadas); rayas en «sin actividad visible» (gráfico de actividad y barras de las tarjetas) y
  en «ninguna foto apta» (franja de calidad de la cámara). Verificado simulando deuteranopía y protanopía (matrices de
  Machado et al., 2009): sin las rayas, el verde y el ámbar de la franja de calidad se veían iguales.
- **Títulos-hallazgo y gráficos sin vacíos (2026-11-30).** El título de cada gráfico es su conclusión, calculada con los datos (P2), y debajo, en gris, qué gráfico es: actividad («Actividad visible en 24 de 24 días hábiles, hasta el 02/07/2026»), brecha, cámara y empresa (siempre con la fecha de cada dato). Seguimiento: si ninguna obra mide avance, «Brecha por obra» se reemplaza por días desde la última foto y días con actividad (P6). PDF: cada obra trae su gráfico de actividad de 30 días (P2, P5).
- **VIS-08, hecho (2026-11-27).** «Cómo leer este gráfico» plegable en el mapa de la cámara y en el panel antes/después
  de encuadre, y una línea de lectura en la línea de tiempo de Contratación (P7).

---

## 4. Rediseño de la portada pública (2026-11-27)

**Público:** la ciudadanía, no la CGR (la CGR entra por `/login`). **Estilo:** institucional con toques editoriales.

| Decisión | Principio |
|---|---|
| Capas: primero la pregunta y «Buscar mi obra», después el relato, cómo funciona y los límites, al final las obras y la participación | P5, P10 (primero el panorama) |
| **Relato «foto a foto»**: la foto queda fija y cambia al bajar; cada paso explica en texto lo que se ve | P7 (redundancia texto e imagen), cap. 9 (estructura lineal) |
| Línea de tiempo con cada foto en su **fecha real**, así se ven también los meses sin fotos | P4 (posición sobre una escala común) |
| Bloque «Lo que la inteligencia artificial no puede hacer» | P6 (no simplificar ni infantilizar) |
| Sin degradados, íconos decorativos ni tarjetas en todo; separación con espacio en blanco y líneas finas; una foto real de la obra en la portada | P8 (funcionalidad frente a decoración), P9 (proximidad) |
| La animación acompaña pero no esconde: todo está en el texto, funciona con «reducir movimiento» y en celular | P10 (visibilidad) |

- **Las fotos del relato las eligió el equipo a mano** (`frontend/assets/img/evolucion/`, textos en
  `assets/js/evolucion.js`), porque el historial automático es parte del expediente de auditoría.
- **El cuadro de septiembre de 2025 se quitó**: la foto sobreexpuesta se veía como una imagen rota. El dato se cuenta
  en el texto del primer paso.
- Se revisó con capturas automáticas (Playwright con Edge) en escritorio, en celular y en modo oscuro.

## 5. Revisión de usabilidad de la vista del auditor y del reporte (2026-11-27)
Pregunta guía (P2): *¿qué tengo que atender hoy y por qué?* Hallazgos y lo que se hizo:

| Hallazgo | Principio | Cambio |
|---|---|---|
| Conteos de alertas distintos entre tarjeta, aviso y PDF (la cámara contaba en unos y no en otros) | P2 | Un solo cálculo (`tablero.avisos`) para Home, Administración, panel, PDF y correo |
| «Alertas de gravedad alta: 0» en verde con 4 cámaras caídas (S-06) | P9 | Las S-xx cuentan; verde solo si el dato es reciente y el cero es real |
| Datos de hace 148 días con barra verde dominante | P9, P5 | La antigüedad va primero (línea roja, KPI «Datos al» al inicio); indicadores y gráfico en gris |
| Gasto muy por encima de lo planificado sin alerta | P3 | Variable derivada nueva: alerta C-06 (financiero − planificado, **a la misma fecha**: ver la corrección abajo) |
| Alertas repartidas en 4 secciones | P5, P10 | Bandeja única arriba del Resumen, ordenada por gravedad, con la familia y un enlace a cada sección |
| «Requiere atención» con 2 líneas por obra | P9 (proximidad) | Una línea por obra, motivo más grave primero, enlace a la sección |
| Gráfico plano y tablas vacías en Empresa; filas «—» en el detalle del día; calendario estirado | P6 | Una frase en lugar del gráfico vacío; filas sin dato nombradas en una línea; tarjetas con su propia altura |
| 4 fotos casi iguales del mismo día | P6 | «Última imagen de cada día» (`/imagenes?por_dia=1`) |
| Períodos distintos sin decirlo (clima, cámara, reporte) | P2 | Cada bloque dice las fechas que cubre |
| Reporte de 9 páginas, medio vacías, sin decir que no llegaron datos | P5, P6 | Titular del período, ficha + foto en una fila, secciones vacías en una línea: 5 páginas |

PUB-01 (difuminar personas y placas) se implementó y luego se descartó por decisión del proyecto (29/11/2026): las fotos públicas solo se reducen y pierden sus metadatos.

**Corrección (2026-11-27): comparar siempre a la misma fecha.** El caso que motivó C-06 en Limoncito («62,9 % gastado
con 0,6 % planificado») era un error: comparaba el gasto hasta el último costo (12/10/2026) con lo planificado al
último dato de la cámara (02/07/2026). A la misma fecha, el plan preveía 52 %: 10,9 pts de diferencia, bajo el umbral.
Ahora C-06 usa lo planificado a la fecha del último costo y C-02 el gasto hasta el corte de la cámara. La vista de la
empresa tenía el mismo problema («planificado a hoy» junto al «último avance reportado»): ver §6.

## 6. Vista de la empresa ejecutora (2026-11-27)

| Hallazgo | Principio | Cambio |
|---|---|---|
| «83,1 % planificado a hoy» junto a «56,7 % reportado al 09/10»: parecía 26 pts atrasada y en realidad iba 6 pts adelantada | P3, P2 | «Plan frente a lo registrado, a la misma fecha»: pares de barras (plan / reportado al último reporte; plan / gastado al último costo) con la diferencia en palabras. La tarjeta del Home dice el plan a la fecha del reporte |
| La curva del cronograma no mostraba lo reportado | P3, P4 | Puntos del avance reportado sobre la curva planificada |
| Registrar la bitácora (tarea diaria) quedaba a ~3000 px en celular | P10, P5 | Aviso «Falta la bitácora de hoy» con botón arriba y tira de los últimos 30 días |
| Barras de partidas lejos de su nombre | P9 (proximidad) | La barra va junto al nombre y ocupa el resto del ancho |
| 5 de 8 datos de la obra con «—» | P6 | Solo las filas con dato; las vacías se nombran en una línea |


## 7. Lo que ya cumple los principios

Sirve para el documento final:

- **Alertas en capas** (P5): el resumen muestra las vigentes, «Gestionar» da el detalle y el «Historial» muestra todo.
- **Gráfico de brecha por obra en el Seguimiento** (P4): barras ordenadas sobre una base común.
- **Cobertura de la cámara como variable derivada** (P3): fotos recibidas ÷ esperadas, en vez del total de fotos.
- **Panel antes/después de los cambios de encuadre** (P2, P10): la evidencia está a la vista y la persona confirma o descarta.
- **Alertas de cámara separadas de las de obra** (P9): se distinguen con un código y un color propios.
