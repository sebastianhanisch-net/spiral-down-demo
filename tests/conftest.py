"""Gemeinsames für alle Tests: der Demo-Ordner steht im Suchpfad."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
