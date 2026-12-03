# dIAra

**Monitoreo de obra pública con cámara, inteligencia artificial y datos abiertos.**

dIAra es un MVP pensado para la **Contraloría General de la República de Costa Rica (CGR)**. Reúne en un solo panel
las fotos de la cámara de cada obra, lo que la IA detecta en ellas, el clima real del sitio, los datos oficiales de
la contratación y lo que declara la empresa constructora. Con eso responde una pregunta:

> **¿Va la obra como se planificó?**

Es un proyecto académico del curso de Visualización de Datos (ULEAD). Tres obras usan fotos reales de sus cámaras
(Escuela Limoncito, Puente María Aguilar y Liceo Ticabán). Las demás son de ejemplo, con datos sintéticos.

---

## Contenido

1. [Qué hace](#qué-hace)
2. [Cómo funciona](#cómo-funciona)
3. [Inicio rápido](#inicio-rápido)
4. [Estructura del repositorio](#estructura-del-repositorio)
5. [Tecnologías](#tecnologías)
6. [Alertas](#alertas)
7. [Pruebas](#pruebas)
8. [Documentación](#documentación)
9. [Límites y pendientes](#límites-y-pendientes)

---

## Qué hace

dIAra tiene un sitio público y tres perfiles con acceso. Cada perfil ve solo lo que le corresponde.

| Perfil | Página | Qué ve y qué hace |
|---|---|---|
| **Público** | `/` | Portada con las obras, su estado, la última foto y el avance general. Permite suscribirse a avisos. No muestra el análisis de la auditoría. |
| **Administración** | `/admin` | Pestañas: Resumen, Seguimiento, Proyectos, Auditores, Contratistas, Reportes y Clima. Crea y edita obras, cambia su estado con motivo, asigna personas, marca la zona de la obra para la IA y configura los reportes por correo. |
| **Auditor** | `/auditor` y `/proyecto?p=ID` | Home con sus obras ordenadas por urgencia. Abre el panel de cada obra: el Resumen queda abierto y las demás secciones (imágenes, cámara, empresa, contratación, clima, calendario y registros) vienen plegadas con una línea de síntesis. Gestiona las alertas y valida las detecciones de la IA. |
| **Empresa ejecutora** | `/contratista` | Pestañas: Resumen, Cronograma, Bitácora de obra y Costos y presupuesto. Carga lo que declara. Nunca ve el análisis de la IA ni las alertas. |

Además, cada persona puede recibir **por correo un reporte en PDF** de sus obras, con frecuencia diaria, semanal o
quincenal.

## Cómo funciona

```
 Cámara de la obra ──► API de imágenes ─┐
 Carpeta de Drive ───► ETL (descarga,  ─┼─► Fotos aptas ─► IA (personas, maquinaria/vehículos, ─► Registro diario
                       curación)        │                    índice de cambio) dentro de la         de cada obra
                                        │                    zona de la obra                            │
 Clima: Open-Meteo, Google, Meteoblue,  │                                                               ▼
 Meteosource (mediana por día) ─────────┼──────────────────────────────────────────────────────►  Cálculo único por obra
 Contratación oficial (E-PROERI, SICOP) │  revisión humana: solo lo «Verificado» cuenta              (avance, brecha,
 Empresa: cronograma, bitácora, costos ─┘                                                            alertas, cámara)
                                                                                                          │
                                              Panel del auditor · Administración · Reporte PDF y correo ◄─┘
```

1. **Imágenes.** Las fotos llegan por la API de cámaras, con un token por obra, o desde una carpeta de Google Drive.
   El ETL las descarga, descarta las que no sirven (nocturnas, quemadas, borrosas o con el lente empañado) y las
   endereza.
2. **IA.** Sobre las fotos aptas se cuentan personas y maquinaria o vehículos. Solo cuenta lo que queda dentro de la
   zona de la obra, que se marca sobre una foto. También se mide cuánto cambia la escena entre fotos seguidas.
3. **Clima.** Se consultan varias fuentes y se guarda la mediana por día, con su nivel de confianza. Con eso se
   distingue un paro por lluvia de un paro sin motivo.
4. **Cruce.** Lo que declara la empresa y lo que dice la fuente oficial de la contratación se compara con lo que
   muestra la cámara, siempre a la misma fecha.
5. **Un solo cálculo por obra** (`diara/backend/src/tablero.py`). El panel, los Home, el Seguimiento y el reporte
   leen los números de la misma función, así nunca se contradicen.

## Inicio rápido

Requisitos: **Python 3.13** en Windows (PowerShell). Todo se corre desde la carpeta `diara/`.

```powershell
cd diara
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python backend/make_data.py                 # datos de ejemplo de cada obra
python backend/demo_contratista.py          # opcional: empresa ejecutora de ejemplo
uvicorn api:app --app-dir backend --port 8000 --reload
```

Abra <http://localhost:8000/login>. Usuarios de demostración:

| Perfil | Usuario | Contraseña |
|---|---|---|
| Administración | `admin@cgr.go.cr` | `admin` |
| Auditor | `ana@cgr.go.cr` | `demo` |
| Empresa ejecutora | `ing.obra@constructora.cr` | `demo` |

**Opcional:**
- **Claves de clima y correo:** copie `diara/.env.ejemplo` como `diara/.env` y complételo. Sin claves, el clima usa
  solo Open-Meteo y los reportes se generan en modo simulado, sin enviarse.
- **Análisis con IA:** necesita PyTorch y `requirements-ia.txt`. Los pasos están en
  [diara/README.md](diara/README.md#ia-actividad-en-obra-fase-de-investigación).
- **Despliegue:** hay un `Dockerfile` listo para Cloud Run.

> Si una página aparece vacía, ábrala desde `http://localhost:8000` (no como archivo) y recárguela con Ctrl+F5.

## Estructura del repositorio

```
VISUALIZACION/
├── README.md                  Este archivo: visión general del proyecto
├── .github/workflows/
│   └── pruebas.yml            Corre las pruebas en cada push y pull request
├── docs/                      Documentos de análisis y planificación
│   ├── propuesta_mejoras_cgr.md     Mejoras a partir de las respuestas de la CGR y los colabs del profesor
│   ├── backlog_mejoras.md / .csv    Backlog priorizado (MoSCoW), importable a GitHub Projects, Jira o Trello
│   ├── cairo_aplicado_a_diara.md    Revisión de las visualizaciones con los principios de Alberto Cairo
│   └── referencia_monitora.md       Qué se puede rescatar de Monitora (Guatemala)
└── diara/                     La aplicación
    ├── README.md              Manual técnico detallado (reglas, tablas, configuración, operación)
    ├── backend/               API FastAPI, lógica de negocio, ETL, IA, clima y reportes
    │   ├── api.py             Arranque de la aplicación y páginas
    │   ├── config.py          Umbrales de alertas, rutas y usuarios iniciales
    │   ├── routes/            Rutas de la API por perfil (público, sesión, auditor, admin, contratista, cámaras)
    │   ├── src/               Módulos: alertas, tablero, contratación, salud de la cámara, reportes, store (SQLite)…
    │   │   ├── etl/           Descarga y curación de imágenes desde Drive
    │   │   ├── ia/            Detección de actividad y zona de la obra
    │   │   └── clima/         Un módulo por proveedor de clima
    │   └── *.py               Comandos: make_data, etl_imagenes, ia_actividad, actualizar_clima, enviar_reportes…
    ├── frontend/              HTML, CSS y JavaScript sin frameworks: una página por perfil
    ├── tests/                 Pruebas automáticas (pytest)
    ├── tareas/                Archivos .bat para el Programador de tareas de Windows
    ├── docs/                  Fuentes de datos del gobierno
    └── data/                  proyectos.csv y referencia/ (contratación piloto) van en el repositorio;
                               la base SQLite, las fotos y las salidas del ETL se generan y no se suben
```

## Tecnologías

| Capa | Herramientas |
|---|---|
| Servidor | Python 3.13, FastAPI, Uvicorn, SQLite |
| Datos | pandas, openpyxl (cargas en Excel), Pillow (imágenes) |
| Reportes | ReportLab (PDF) y SMTP (correo) |
| IA | Ultralytics YOLO11 (personas) y YOLO-World (maquinaria por nombre), en CPU |
| Clima | Open-Meteo, Google Weather, Meteoblue y Meteosource |
| Interfaz | HTML, CSS y JavaScript sin frameworks; gráficos en SVG propio |
| Calidad | pytest y GitHub Actions |

## Alertas

Las alertas se agrupan en cuatro familias. Cada una tiene un ciclo de vida: abierta, en revisión, justificación
solicitada, confirmada o descartada. Cada cambio queda en el historial, y una alerta abierta por más de 5 días se marca
como vencida.

| Familia | Qué compara | Ejemplos |
|---|---|---|
| **A-xx · Obra** | Avance previsto frente al observado, inactividad | A-05: 3 días hábiles sin actividad visible y con buen clima |
| **C-xx · Empresa** | Lo que declara la empresa frente a la cámara y el clima | C-04: justifica un paro por lluvia en un día seco |
| **K-xx · Contratación** | Datos oficiales verificados | K-01: una sola oferta · K-02: sobrecosto mayor al 10 % |
| **S-xx · Cámara** | La evidencia en sí | S-06: 3 días sin fotos · S-03: la cámara cambió de encuadre |

Cada alerta tiene un botón **«Ver evidencia»**, que muestra los días y las fotos que la respaldan. Las reglas y los
umbrales completos están en [diara/README.md](diara/README.md).

## Pruebas

```powershell
cd diara
pip install -r requirements-dev.txt
python -m pytest
```

Hay más de 200 pruebas, que usan una base temporal y nunca tocan los datos reales. GitHub las corre en cada push
(pestaña *Actions*).

## Documentación

| Documento | Para qué sirve |
|---|---|
| [diara/README.md](diara/README.md) | Manual técnico: cada módulo, regla, tabla y variable de configuración |
| [docs/propuesta_mejoras_cgr.md](docs/propuesta_mejoras_cgr.md) | Diagnóstico y propuesta a partir de las preguntas de la CGR |
| [docs/backlog_mejoras.md](docs/backlog_mejoras.md) | Lista de mejoras con prioridad y tamaño |
| [docs/cairo_aplicado_a_diara.md](docs/cairo_aplicado_a_diara.md) | Criterios de visualización aplicados (Alberto Cairo, *The Functional Art*) |
| [docs/referencia_monitora.md](docs/referencia_monitora.md) | Comparación con una solución comercial similar |
| [diara/docs/fuentes_datos_gobierno.md](diara/docs/fuentes_datos_gobierno.md) | De dónde sale cada dato oficial de contratación |

## Límites y pendientes

- **Datos.** La CGR no entregó datos para el proyecto. Las obras reales salen de carpetas públicas de Drive, y el
  avance físico de esas obras todavía no se mide: el panel lo muestra como «sin medición» en lugar de inventarlo.
- **IA.**
  - El modelo preentrenado no ve a los obreros en zonas techadas u oscuras.
  - YOLO-World reconoce maquinaria, pero a veces se equivoca de tipo; por eso el panel no muestra el tipo.
  - Para mejorar el modelo hay que entrenarlo con fotos etiquetadas de cada cámara. Las validaciones de los auditores
    sirven para eso.
- **Licencias.**
  - YOLO11 es AGPL-3.0.
  - Las fuentes gratuitas de clima exigen uso no comercial.
  - Las dos cosas se deben resolver antes de pasar a producción.
- **Producción.**
  - SQLite debe migrarse a PostgreSQL (en Cloud Run no persiste).
  - Faltan un límite de intentos de ingreso y la recuperación de contraseña.
  - Las fotos públicas no difuminan rostros ni placas (decisión del 29/11/2026).
- **Siguientes fases.** Conector automático a E-Reporting y SICOP para la contratación, y un resumen de la IA
  redactado por un modelo de lenguaje (hoy se arma con reglas).
