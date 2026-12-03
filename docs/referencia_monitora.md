# Referencia: Monitora (Guatemala) y qué se puede rescatar para dIAra

Revisado el 2026-11-27: <https://monitora.com.gt/>, la página de obra pública (`/obra-publica`) y su portal público
(`app.monitora.com.gt/proyectos` y la ficha de un proyecto).

**Qué es.** Una empresa que renta cámaras solares 4G para seguir obras desde el navegador (renta mensual por obra). En
obra pública se apoya en el **Decreto 36-2024 de Guatemala, art. 89**, que según su sitio exige cuatro cosas:
- dispositivos que transmitan el avance físico;
- un enlace web de consulta ciudadana publicado en Guatecompras;
- georreferencia en el SINIP;
- un historial electrónico mensual.

Es un producto **comercial para constructoras y municipalidades**. dIAra es una herramienta de **fiscalización** de la
CGR y de **consulta ciudadana**. Por eso se toman ideas, no el enfoque.

---

## Lo que conviene rescatar

| # | Idea de Monitora | Cómo la aplicaríamos en dIAra | Ya tenemos | Prioridad |
|---|---|---|---|---|
| R1 | **Estado de la cámara visible al público** en cada tarjeta: «En vivo», «Captura atrasada», «Sin conexión», con la última captura «hace 7 h» | Una etiqueta pública por obra calculada con `salud_camara`: *Enviando fotos* / *Fotos atrasadas* / *Sin fotos desde el …* / *Fuera de horario, próxima foto 07:00* (con el horario de ADM-01). Es el estado de la **evidencia**, no un hallazgo de auditoría, así que no rompe la regla de `routes/publico.py`. | `salud_camara` y las alertas S-xx (solo para la CGR) | **Alta** |
| R2 | **Una página pública por obra con dirección propia** (no una ventana emergente), que la entidad publica en su sistema de compras | `/obra/P-001`: última foto, time-lapse, ubicación en el mapa, institución, contratista, identificadores oficiales y aportes aprobados. Se puede compartir y enlazar desde SICOP o desde el sitio de la institución. | Ventana emergente en la landing | **Alta** |
| R3 | **Identificadores oficiales con enlace** (NOG de Guatecompras y SNIP de SEGEPLAN) en la ficha y en el buscador | Mostrar el n.º de **SICOP**, el código **PROERI** y el código del **Banco de Proyectos de Inversión (MIDEPLAN)** con enlace a cada sistema, y permitir buscar por código. | Campo SICOP (sin enlace); ADM-04 e INT-01 a INT-04 en el backlog | Media |
| R4 | **Filtros del listado**: Todos / En vivo / Sin conexión, y orden por «recientes» | Filtro por estado de la cámara y por provincia en la sección de obras de la landing | Buscador por nombre o lugar | Media |
| R5 | **Pestañas en la ficha**: vista en vivo, avances, *comparar* (antes y después), time-lapses, ubicación | En la página de cada obra (R2): **Comparar**, un deslizador entre dos fotos elegidas, y **Ubicación**, un mapa de OpenStreetMap con las coordenadas que ya pide el formulario | Coordenadas obligatorias; fotos elegidas en `assets/img/evolucion/` | Media |
| R6 | **«Cámara en pausa, próxima captura 07:00»** fuera del horario | Fuera del horario de captura, decir que la cámara descansa y cuándo vuelve, en lugar de mostrar una foto vieja sin contexto | Horario de captura (ADM-01) | Baja (sale con R1) |
| R7 | **El marco legal como argumento** (art. 89) | Investigar si en Costa Rica existe una obligación parecida (Ley General de Contratación Pública, lineamientos de PROERI o de la CGR) que dIAra ayude a cumplir. **Hay que confirmarlo con la CGR; no lo afirmamos.** | GOB-02 en el backlog | Media (investigación) |

**Lo que confirma lo que ya hicimos.** Su portal dice: «*Para capturas anteriores o descargar evidencia, se requiere
acceso autorizado*». Es la misma regla que tiene dIAra: lo público es la imagen actual y el historial es expediente.

## Lo que no conviene copiar

- **Las llamadas comerciales**: «Solicitar demo», «Pedir cotización» y el botón flotante de WhatsApp.
- **La portada oscura con imágenes que parecen generadas por IA** (un puente y volcanes renderizados) y el **cinturón de
  datos de telemetría de adorno** («Batería 82 %», «Señal 4G −68 dBm»), que no corresponden a una obra real. Es lo
  opuesto a lo que buscamos: fotos reales y honestidad sobre lo que muestra la cámara.
- **Rostros visibles** en la vista pública (en la ficha revisada se ve a un trabajador de frente). dIAra debe resolver
  primero el difuminado (PUB-01).
- **El voseo y el tono de venta**: la landing de dIAra le habla a la ciudadanía y usa «usted».
