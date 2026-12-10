#!/bin/sh
# Arranque del contenedor (Docker / Cloud Run). Se ejecuta al INICIAR, no al construir la imagen, para que los
# usuarios iniciales se creen con las variables de entorno del despliegue (ADMIN_PASS, AUDITOR_PASS...).
# Antes, make_data.py corría en el build: creaba la base con admin/admin dentro de la imagen y ADMIN_PASS se ignoraba.
set -e

# En línea no se permite arrancar con las claves de fábrica.
if [ -z "$ADMIN_PASS" ] || [ "$ADMIN_PASS" = "admin" ] || [ -z "$AUDITOR_PASS" ] || [ "$AUDITOR_PASS" = "demo" ] || [ -z "$SECRET_KEY" ]; then
  echo "ERROR: defina ADMIN_PASS, AUDITOR_PASS (distintas de las de fábrica) y SECRET_KEY antes de publicar dIAra." >&2
  exit 1
fi

# Datos de ejemplo de las obras (solo la primera vez en este contenedor).
if [ ! -f data/diara.db ]; then
  python backend/make_data.py
  # Empresa ejecutora de ejemplo para probar el perfil contratista (DEMO_CONTRATISTA=1 y CONTRATISTA_PASS).
  if [ "$DEMO_CONTRATISTA" = "1" ]; then
    if [ -z "$CONTRATISTA_PASS" ] || [ "$CONTRATISTA_PASS" = "demo" ]; then
      echo "ERROR: con DEMO_CONTRATISTA=1 defina CONTRATISTA_PASS (distinta de 'demo')." >&2
      exit 1
    fi
    python backend/demo_contratista.py
  fi
fi

# --forwarded-allow-ips: detrás del proxy HTTPS de Cloud Run, para que la cookie de sesión salga marcada como "secure".
exec uvicorn api:app --app-dir backend --host 0.0.0.0 --port "${PORT:-8080}" --proxy-headers --forwarded-allow-ips "*"
