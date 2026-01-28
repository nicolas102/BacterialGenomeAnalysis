import os
from pathlib import Path

# Ruta al paquete modules/
PACKAGE_ROOT = Path(__file__).resolve().parent

# Ruta al root del proyecto (BacterialGenomeAnalysis/)
PROJECT_ROOT = PACKAGE_ROOT.parent

# Ruta base de bases de datos
DATA_DB = PROJECT_ROOT / "data" / "db"

