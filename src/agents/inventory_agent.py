from __future__ import annotations

from collections import Counter
from typing import Any

from src.config.settings import DEFAULT_CATEGORIES, INVENTORY_PATH
from src.utils.file_utils import load_json, save_json


class InventoryAgent:
    """Maintains inventory counts by object and category."""

    def __init__(self, inventory_path=INVENTORY_PATH, memory_agent=None) -> None:
        self.inventory_path = inventory_path
        self.memory_agent = memory_agent
        self.inventory: dict[str, dict[str, Any]] = load_json(self.inventory_path, {})
        self.announce_callback = None

    def _save(self) -> None:
        save_json(self.inventory_path, self.inventory)

    def register_object(
        self,
        object_name: str,
        category: str | None = None,
        confidence: float = 0.0,
        source: str = "manual",
    ) -> str:
        object_name = object_name.strip().lower()
        if not object_name:
            return "No se registro ningun objeto porque el nombre esta vacio."
        category = (category or DEFAULT_CATEGORIES.get(object_name) or "Sin categoria").strip()
        entry = self.inventory.get(
            object_name,
            {"name": object_name, "category": category, "count": 0, "last_confidence": 0.0, "source": source},
        )
        entry["category"] = category
        entry["count"] = int(entry.get("count", 0)) + 1
        entry["last_confidence"] = round(float(confidence), 4)
        entry["source"] = source
        self.inventory[object_name] = entry
        self._save()
        if self.memory_agent:
            self.memory_agent.save_event("inventory_register", dict(entry))
        if self.announce_callback:
            try:
                self.announce_callback(
                    f"Se registró {object_name}. Cantidad total: {entry['count']}."
                )
            except Exception as exc:
                if self.memory_agent:
                    self.memory_agent.save_event(
                        "inventory_register_announce_error",
                        {"object": object_name, "error": str(exc)},
                    )
        return f"He registrado un {object_name} en la categoria {category}."

    def register_detections(self, detections: list[dict[str, Any]]) -> str:
        if not detections:
            return "No hay detecciones para registrar. Puedes agregar un objeto manualmente."
        messages = []
        for detection in detections:
            messages.append(
                self.register_object(
                    detection.get("name_es") or detection.get("object_name") or detection.get("yolo_class", ""),
                    detection.get("category"),
                    float(detection.get("confidence", 0.0)),
                    detection.get("source", "YOLOv8"),
                )
            )
        return " ".join(messages)

    def get_inventory(self) -> dict[str, dict[str, Any]]:
        return dict(self.inventory)

    def list_inventory_lines(self) -> list[str]:
        if not self.inventory:
            return ["Inventario vacio."]
        return [
            f"{info['name']} | {info['category']} | cantidad: {info['count']} | fuente: {info.get('source', '-')}"
            for info in self.inventory.values()
        ]

    def clear_inventory(self) -> str:
        self.inventory = {}
        self._save()
        if self.memory_agent:
            self.memory_agent.save_event("inventory_clear", {})
        return "Inventario limpiado correctamente."

    def delete_object(self, object_name: str) -> str:
        key = object_name.strip().lower()
        if key not in self.inventory:
            return f"No encontre {object_name} en el inventario."
        del self.inventory[key]
        self._save()
        if self.memory_agent:
            self.memory_agent.save_event("inventory_delete", {"object": key})
        return f"Elimine {key} del inventario."

    def correct_category(self, object_name: str, category: str) -> str:
        key = object_name.strip().lower()
        if key in self.inventory:
            self.inventory[key]["category"] = category.strip()
            self._save()
        if self.memory_agent:
            self.memory_agent.save_event("inventory_category_correction", {"object": key, "category": category})
        return f"Correccion guardada. A partir de ahora clasificare {key} como {category}."

    def generate_report(self) -> str:
        if not self.inventory:
            return "El inventario esta vacio."
        total = sum(int(info.get("count", 0)) for info in self.inventory.values())
        categories = Counter()
        for info in self.inventory.values():
            categories[str(info.get("category", "Sin categoria"))] += int(info.get("count", 0))
        category_text = ", ".join(f"{count} en {category}" for category, count in categories.items())
        object_text = "; ".join(
            f"{info['count']} {info['name']} ({info['category']})" for info in self.inventory.values()
        )
        return f"Reporte de inventario generado correctamente. Total: {total} objetos. Categorias: {category_text}. Detalle: {object_text}."
