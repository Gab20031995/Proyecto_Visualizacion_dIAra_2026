# dIAra · Publicar en línea para pruebas de usuario

Hay dos caminos. Para **pruebas moderadas** (una sesión con cada persona, con fecha y hora) conviene la **opción A**:
es gratis y se monta en 10 minutos. Si las personas van a probar **por su cuenta durante varios días**, conviene la
**opción B** (Google Cloud Run).

En las dos opciones la app usa **datos de ejemplo** (obras P-001 y P-002 sintéticas). Las fotos reales del ETL no
están en el repositorio. Los correos quedan en **modo simulado**: se genera el PDF pero no se envía nada.

> **Nunca publicar con las claves de fábrica** (`admin`/`demo`). El arranque en contenedor (`arranque.sh`) se niega a
> iniciar sin `ADMIN_PASS`, `AUDITOR_PASS` y `SECRET_KEY` propias.

---

## Opción A · Desde tu computadora con un túnel de Cloudflare (gratis, sin cuenta)

La app corre en tu PC y Cloudflare le da una dirección pública `https://…trycloudflare.com`. **La PC tiene que
estar encendida** mientras dure la prueba. La dirección cambia cada vez que se abre el túnel.

**1. Instalar cloudflared** (una sola vez, en PowerShell):
```powershell
winget install --id Cloudflare.cloudflared
```

**2. Preparar dIAra con claves propias** (desde la carpeta `diara/`, en PowerShell). Si ya existía
`data\diara.db` con admin/admin, hay que borrarla para que los usuarios se creen con las claves nuevas:
```powershell
.\.venv\Scripts\Activate.ps1
Remove-Item data\diara.db -ErrorAction SilentlyContinue
$env:ADMIN_PASS="<clave-admin>"; $env:AUDITOR_PASS="<clave-auditor>"; $env:CONTRATISTA_PASS="<clave-contratista>"; $env:SECRET_KEY="<texto-largo-al-azar>"
python backend/make_data.py
python backend/demo_contratista.py
uvicorn api:app --app-dir backend --port 8000
```

**3. Abrir el túnel** (en otra ventana de PowerShell):
```powershell
cloudflared tunnel --url http://localhost:8000
```
Copiar la dirección `https://….trycloudflare.com` que aparece y mandarla a las personas que van a probar. Al
terminar la prueba, se cierran las dos ventanas con Ctrl+C.

---

## Opción B · Google Cloud Run (queda en línea sin tu PC)

El repositorio ya trae un `Dockerfile`. Cloud Run construye la imagen y la publica con HTTPS.

**Antes de empezar:** una cuenta de Google Cloud con **facturación activa** (Cloud Run tiene una cuota gratuita,
pero mantener una instancia encendida tiene costo; revisa el precio vigente en la consola) y la
[Google Cloud CLI](https://cloud.google.com/sdk/docs/install) instalada.

**1. Iniciar sesión y elegir el proyecto** (una sola vez):
```powershell
gcloud auth login
```
```powershell
gcloud config set project <ID-DE-TU-PROYECTO>
```
```powershell
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com
```

**2. Publicar** (desde la carpeta `diara/`):
```powershell
gcloud run deploy diara --source . --region us-east1 --allow-unauthenticated --min-instances 1 --max-instances 1 --set-env-vars "ADMIN_PASS=<clave-admin>,AUDITOR_PASS=<clave-auditor>,SECRET_KEY=<texto-largo-al-azar>,DEMO_CONTRATISTA=1,CONTRATISTA_PASS=<clave-contratista>"
```
Al terminar muestra la dirección `https://diara-….run.app`. Opcionalmente, para que los enlaces de los correos
apunten ahí:
```powershell
gcloud run services update diara --region us-east1 --update-env-vars "APP_URL=https://diara-….run.app"
```

**Por qué `--max-instances 1 --min-instances 1`:** la base es SQLite **dentro del contenedor**. Con una sola
instancia siempre encendida, todos los participantes ven los mismos datos y lo que registran se conserva **mientras
la instancia viva**. Lo que se pierde:
- **Al volver a publicar** (un nuevo `gcloud run deploy`) la base vuelve a los datos de ejemplo.
- Cloud Run puede reiniciar la instancia muy de vez en cuando.

Para pruebas de unos días alcanza. **Exporta los resultados al final de cada jornada**: Administración →
Seguimiento → CSV, y el PDF de cada obra. Para algo permanente hace falta PostgreSQL (backlog **TEC-01**).

**3. Al terminar las pruebas**, para no pagar una instancia encendida:
```powershell
gcloud run services update diara --region us-east1 --min-instances 0
```
O borrar el servicio (`gcloud run services delete diara --region us-east1`).

> Las claves quedan como variables de entorno visibles en la consola de Cloud Run para quien tenga acceso al
> proyecto. Para pruebas es aceptable. Para producción, hay que usar Secret Manager.

---

## Cuentas para las pruebas

| Rol | Usuario | Clave | Entra a |
|---|---|---|---|
| Público | — | — | `/` |
| Administración | `admin@cgr.go.cr` | `ADMIN_PASS` | `/admin` |
| Auditora (asignada a P-001) | `ana@cgr.go.cr` | `AUDITOR_PASS` | `/auditor` |
| Empresa ejecutora (P-001 y P-002) | `ing.obra@constructora.cr` | `CONTRATISTA_PASS` | `/contratista` |

Si varias personas prueban el mismo rol a la vez, pueden compartir la cuenta. También se pueden crear más
auditores desde Administración → Auditores y más empresas desde Administración → Contratistas.

---

## Guion sugerido para la prueba de usuario

Una tarea por rol. Se observa sin ayudar y se anota dónde la persona duda, se equivoca o pregunta.

| Rol | Tarea | Qué medimos |
|---|---|---|
| Ciudadano | "Encuentre la obra de su zona y diga en qué estado está." · "Envíe una foto o un comentario sobre la obra." | ¿Entiende el estado sin ayuda? ¿Encuentra cómo aportar? |
| Auditor | "Diga cuál de sus obras requiere atención primero y por qué." · "Registre una observación sobre una alerta." | ¿Llega a la alerta correcta? ¿Entiende los gráficos? (ver `guia_visualizacion_cairo.md`) |
| Empresa | "Cargue el cronograma con la plantilla y registre la bitácora de hoy." | ¿Entiende el formato? ¿Qué errores comete? |
| Administración | "Cree una obra nueva con su ubicación y asígnele un auditor." · "Exporte el seguimiento." | ¿Completa el alta sin errores? |

Para cada tarea se registran tres cosas: si la completó (sí, con ayuda o no), el tiempo que le tomó y una frase
sobre la experiencia. Al final se puede pasar la escala SUS (10 preguntas, puntaje de 0 a 100) para comparar
versiones.
