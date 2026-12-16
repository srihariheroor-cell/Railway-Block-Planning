"""Application configuration and assumptions loading."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.getenv("RAILWAY_DATA_DIR", str(PROJECT_ROOT / "data")))
ASSUMPTIONS_PATH = DATA_DIR / "assumptions.json"
DEFAULT_DB_PATH = PROJECT_ROOT / "backend" / "railway_planning.db"
DATABASE_URL = os.getenv("RAILWAY_DB_URL", f"sqlite:///{DEFAULT_DB_PATH.as_posix()}")

IST_TIMEZONE_NAME = "Asia/Kolkata"
IST_OFFSET_STRING = "+05:30"


def load_default_assumptions() -> Dict[str, Any]:
    """Load default prototype assumptions from data/assumptions.json."""
    with ASSUMPTIONS_PATH.open("r", encoding="utf-8") as handle:
        return json.load(handle)
