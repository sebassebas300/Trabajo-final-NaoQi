from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.config.settings import CLASS_TRANSLATIONS, DEFAULT_CATEGORIES, DEFAULT_CONFIDENCE, MODEL_SEARCH_PATHS, TARGET_CLASSES


@dataclass
class Detection:
    yolo_class: str
    name_es: str
    confidence: float
    bbox: tuple[int, int, int, int]
    category: str
    source: str = "YOLOv8"
    learned: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "yolo_class": self.yolo_class,
            "name_es": self.name_es,
            "confidence": self.confidence,
            "bbox": self.bbox,
            "category": self.category,
            "source": self.source,
            "learned": self.learned,
        }


class VisionAgent:
    """YOLOv8 perception with manual fallback."""

    def __init__(self, learning_agent=None, memory_agent=None, confidence: float = DEFAULT_CONFIDENCE) -> None:
        self.learning_agent = learning_agent
        self.memory_agent = memory_agent
        self.confidence = confidence
        self.model = None
        self.model_path = self.find_model_path()
        self.model_error = ""

    def find_model_path(self) -> Path | None:
        for path in MODEL_SEARCH_PATHS:
            if path.exists():
                return path
        return None

    @property
    def status(self) -> str:
        if self.model:
            return f"YOLOv8 listo ({self.model_path})"
        if self.model_error:
            return f"YOLOv8 no disponible: {self.model_error}"
        return "YOLOv8 pendiente de carga"

    def load_model(self) -> bool:
        if self.model:
            return True
        try:
            from ultralytics import YOLO

            self.model = YOLO(str(self.model_path) if self.model_path else "yolov8n.pt")
            return True
        except Exception as exc:
            self.model_error = str(exc)
            if self.memory_agent:
                self.memory_agent.save_event("vision_model_error", {"error": self.model_error})
            return False

    def detect(self, image_bgr: Any, confidence: float | None = None) -> tuple[list[dict[str, Any]], Any]:
        if image_bgr is None:
            return [], image_bgr
        conf = self.confidence if confidence is None else float(confidence)
        if not self.load_model():
            return [], image_bgr
        detections: list[dict[str, Any]] = []
        try:
            results = self.model.predict(image_bgr, conf=conf, verbose=False)[0]
            names = results.names
            if results.boxes is not None:
                for box in results.boxes:
                    class_id = int(box.cls[0].item())
                    yolo_class = names[class_id] if isinstance(names, dict) else names[class_id]
                    if yolo_class not in TARGET_CLASSES:
                        continue
                    confidence_value = float(box.conf[0].item())
                    x1, y1, x2, y2 = [int(v) for v in box.xyxy[0].tolist()]
                    name_es = CLASS_TRANSLATIONS.get(yolo_class, yolo_class)
                    detection = Detection(
                        yolo_class=yolo_class,
                        name_es=name_es,
                        confidence=round(confidence_value, 4),
                        bbox=(x1, y1, x2, y2),
                        category=DEFAULT_CATEGORIES.get(name_es, "Sin categoria"),
                    ).to_dict()
                    if self.learning_agent:
                        detection = self.learning_agent.apply_to_detection(detection)
                    detections.append(detection)
            annotated = self.draw_detections(image_bgr.copy(), detections)
            if self.memory_agent:
                self.memory_agent.save_event("vision_detection", {"count": len(detections), "detections": detections})
            return detections, annotated
        except Exception as exc:
            if self.memory_agent:
                self.memory_agent.save_event("vision_detection_error", {"error": str(exc)})
            return [], image_bgr

    def draw_detections(self, image_bgr: Any, detections: list[dict[str, Any]]) -> Any:
        try:
            import cv2
        except Exception:
            return image_bgr
        for detection in detections:
            x1, y1, x2, y2 = detection.get("bbox", (0, 0, 0, 0))
            label = f"{detection.get('name_es')} {float(detection.get('confidence', 0))*100:.0f}%"
            cv2.rectangle(image_bgr, (x1, y1), (x2, y2), (30, 180, 90), 2)
            cv2.putText(image_bgr, label, (x1, max(y1 - 8, 16)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (30, 180, 90), 2)
        return image_bgr

    def manual_detection(self, object_name: str, category: str | None = None) -> dict[str, Any]:
        object_name = object_name.strip().lower()
        reverse = {v: k for k, v in CLASS_TRANSLATIONS.items()}
        yolo_class = reverse.get(object_name, object_name)
        category = category or DEFAULT_CATEGORIES.get(object_name, "Sin categoria")
        detection = {
            "yolo_class": yolo_class,
            "name_es": object_name,
            "confidence": 1.0,
            "bbox": (0, 0, 0, 0),
            "category": category,
            "source": "registro manual",
            "learned": False,
        }
        if self.learning_agent:
            detection = self.learning_agent.apply_to_detection(detection)
        if self.memory_agent:
            self.memory_agent.save_event("manual_detection", detection)
        return detection
