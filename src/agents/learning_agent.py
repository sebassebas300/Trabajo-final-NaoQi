from __future__ import annotations

from src.config.settings import LEARNING_PATH
from src.utils.file_utils import load_json, save_json


class LearningAgent:
    """Stores user feedback and reapplies category corrections."""

    def __init__(self, learning_path=LEARNING_PATH, memory_agent=None) -> None:
        self.learning_path = learning_path
        self.memory_agent = memory_agent
        self.corrections: dict[str, str] = load_json(self.learning_path, {})

    @staticmethod
    def _key(object_name: str) -> str:
        return object_name.strip().lower()

    def save_correction(self, object_name: str, category: str) -> str:
        key = self._key(object_name)
        category = category.strip()
        if not key or not category:
            return "No se guardo la correccion: objeto o categoria vacia."
        self.corrections[key] = category
        save_json(self.learning_path, self.corrections)
        if self.memory_agent:
            self.memory_agent.save_event(
                "learning_correction",
                {"object": object_name, "category": category},
            )
        return "He aprendido una nueva clasificacion para futuras detecciones."

    def get_category_override(self, object_name: str) -> str | None:
        return self.corrections.get(self._key(object_name))

    def apply_to_detection(self, detection: dict) -> dict:
        updated = dict(detection)
        names = [
            updated.get("name_es", ""),
            updated.get("yolo_class", ""),
            updated.get("object_name", ""),
        ]
        for name in names:
            override = self.get_category_override(str(name))
            if override:
                updated["category"] = override
                updated["learned"] = True
                return updated
        updated["learned"] = bool(updated.get("learned", False))
        return updated
