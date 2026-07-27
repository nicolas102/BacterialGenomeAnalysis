import os
from pathlib import Path

# Package directory.
PACKAGE_ROOT = Path(__file__).resolve().parent

# Project root directory (BacterialGenomeAnalysis/).
PROJECT_ROOT = PACKAGE_ROOT.parent

# Base path for external databases.
DATA_DB = PROJECT_ROOT / "data" / "db"

