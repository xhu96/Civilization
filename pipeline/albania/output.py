"""Location of the static JSON files for individual builders and staged full builds."""
import os
from pathlib import Path

WEB_DATA = Path(__file__).resolve().parents[2] / "web/data"
OUTPUT = Path(os.environ.get("ALBCIV_DATA_OUTPUT", WEB_DATA))
