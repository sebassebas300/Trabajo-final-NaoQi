from __future__ import annotations

import os
import sys
from pathlib import Path

try:
    from dotenv import load_dotenv
except Exception:  # pragma: no cover - optional at import time
    load_dotenv = None


def _project_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def _resource_root() -> Path:
    bundle = getattr(sys, "_MEIPASS", None)
    return Path(bundle) if bundle else PROJECT_ROOT


PROJECT_ROOT = _project_root()
RESOURCE_ROOT = _resource_root()

if load_dotenv:
    load_dotenv(PROJECT_ROOT / ".env")

DATA_DIR = PROJECT_ROOT / "data"
MODELS_DIR = RESOURCE_ROOT / "models"
LOGS_DIR = PROJECT_ROOT / "logs"

INVENTORY_PATH = DATA_DIR / "inventory.json"
MEMORY_PATH = DATA_DIR / "memory.json"
LEARNING_PATH = DATA_DIR / "learning_corrections.json"

MODEL_SEARCH_PATHS = [
    MODELS_DIR / "yolov8n.pt",
    PROJECT_ROOT / "yolov8n.pt",
    Path.cwd() / "yolov8n.pt",
]

TARGET_CLASSES = {"person", "toothbrush", "spoon", "fork"}

CLASS_TRANSLATIONS = {
    "person": "persona",
    "toothbrush": "cepillo de dientes",
    "spoon": "cuchara",
    "fork": "tenedor",
}

DEFAULT_CATEGORIES = {
    "persona": "Persona",
    "cepillo de dientes": "Higiene personal",
    "cuchara": "Utensilios de cocina",
    "tenedor": "Utensilios de cocina",
}

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4.1-mini")
DEFAULT_CONFIDENCE = float(os.getenv("YOLO_CONFIDENCE", "0.30"))
