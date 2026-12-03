"""Carga un archivo de contrataciones (plantilla CSV o Excel) desde la línea de comandos. Hace lo mismo que el botón
"Cargar datos de contratación" de Administración → Proyectos (src/contratacion.py).

Uso (desde la carpeta diara/):
    python backend/cargar_contrataciones.py data/referencia/contrataciones_piloto.csv
    python backend/cargar_contrataciones.py --plantilla > plantilla.csv      (escribe la plantilla vacía con un ejemplo)

Todo lo cargado queda "Propuesto": una persona lo revisa y lo marca "Verificado" en el panel de la obra (sección
Contratación). Solo lo verificado genera las alertas K-xx. Volver a cargar el mismo archivo no duplica: actualiza."""
import json, sys
from pathlib import Path
from src import contratacion, contratista

if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    if sys.argv[1] == "--plantilla": sys.stdout.write(contratacion.plantilla()); sys.exit()
    ruta = Path(sys.argv[1])
    try: r = contratacion.cargar(ruta.name, ruta.read_bytes(), "linea-de-comandos")
    except contratista.ErrorContratista as e: sys.exit(f"ERROR: {e}")
    print(json.dumps(r, ensure_ascii=False))
