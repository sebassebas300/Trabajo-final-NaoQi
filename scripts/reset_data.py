from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config.settings import INVENTORY_PATH, LEARNING_PATH, MEMORY_PATH
from src.utils.file_utils import save_json


def main() -> None:
    save_json(INVENTORY_PATH, {})
    save_json(MEMORY_PATH, [])
    save_json(LEARNING_PATH, {})
    print("Datos reiniciados: inventario, memoria y aprendizaje.")


if __name__ == "__main__":
    main()
