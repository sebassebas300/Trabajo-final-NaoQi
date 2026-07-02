from __future__ import annotations

from collections import Counter
from typing import Any


class OrchestratorAgent:
    """Coordinates perception, inventory, learning, speech and NAO actions."""

    def __init__(
        self,
        vision_agent,
        speech_agent,
        inventory_agent,
        memory_agent,
        learning_agent,
        nao_adapter,
        motor_agent,
        llm_agent=None,
    ) -> None:
        self.vision_agent = vision_agent
        self.speech_agent = speech_agent
        self.inventory_agent = inventory_agent
        self.memory_agent = memory_agent
        self.learning_agent = learning_agent
        self.nao_adapter = nao_adapter
        self.motor_agent = motor_agent
        self.llm_agent = llm_agent
        self.current_detections: list[dict[str, Any]] = []
        self.last_response = "Sistema iniciado."

    @property
    def llm_status(self) -> str:
        return self.llm_agent.status if self.llm_agent else "Modo fallback sin LLM"

    def process_image(self, image_bgr: Any, confidence: float | None = None) -> tuple[list[dict[str, Any]], Any, str]:
        detections, annotated = self.vision_agent.detect(image_bgr, confidence=confidence)
        self.current_detections = detections
        decision = self.evaluate_rules(detections)
        self.memory_agent.save_event("orchestrator_perception", {"decision": decision, "count": len(detections)})
        if detections:
            first = detections[0]
            self.nao_adapter.look_at_object(first.get("name_es", "objeto"))
            bbox = first.get("bbox")
            try:
                image_width = image_bgr.shape[1]
                self.motor_agent.orient_to_bbox(bbox, image_width)
            except Exception:
                pass
        return detections, annotated, decision

    def add_manual_object(self, object_name: str, category: str | None = None) -> tuple[dict[str, Any], str]:
        detection = self.vision_agent.manual_detection(object_name, category)
        self.current_detections.append(detection)
        self.memory_agent.save_event("manual_object_added", detection)
        message = f"Agregue {detection['name_es']} como {detection['category']} mediante registro manual."
        return detection, message

    def evaluate_rules(self, detections: list[dict[str, Any]]) -> str:
        names = [d.get("name_es", "") for d in detections]
        if not detections:
            return "No detecto objetos de interes. Puedes intentar con otra imagen o registrar manualmente."
        messages = []
        if "persona" in names:
            messages.append("Detecto una persona. Modo interaccion humano-robot activado.")
        if any(name in names for name in ["cuchara", "tenedor"]):
            messages.append("Detecto utensilios de cocina. Puedo registrarlos en el inventario.")
        if "cepillo de dientes" in names:
            messages.append("Detecto un objeto de higiene personal.")
        if len(detections) > 1:
            messages.append("Detecto multiples objetos. Recomiendo clasificarlos y registrarlos.")
        if not messages:
            messages.append("Objetos detectados listos para clasificacion.")
        return " ".join(messages)

    def classify_current(self) -> str:
        if not self.current_detections:
            return "No hay objetos detectados para clasificar."
        parts = [f"{d['name_es']} -> {d['category']}" for d in self.current_detections]
        return "Clasificacion de objetos: " + ", ".join(parts) + "."

    def describe_current(self) -> str:
        if not self.current_detections:
            return "No detecto objetos de interes. Puedes intentar con otra imagen o registrar manualmente."
        names = [d["name_es"] for d in self.current_detections]
        if len(names) == 1:
            return f"Detecte {names[0]}. {self.evaluate_rules(self.current_detections)}"
        return f"Detecte {', '.join(names[:-1])} y {names[-1]}. {self.evaluate_rules(self.current_detections)}"

    @staticmethod
    def _join_spanish(items: list[str]) -> str:
        if not items:
            return ""
        if len(items) == 1:
            return items[0]
        return ", ".join(items[:-1]) + " y " + items[-1]

    @staticmethod
    def _format_registration_item(name: str, count: int) -> str:
        if count == 1:
            return f"1 {name}"
        return f"{count} unidades de {name}"

    def format_registered_observation(self, detections: list[dict[str, Any]]) -> str:
        counts = Counter(d.get("name_es", "objeto") for d in detections)
        parts = [self._format_registration_item(name, count) for name, count in counts.items()]
        if len(parts) == 1:
            return f"Se registró {parts[0]}."
        return f"Se registraron {self._join_spanish(parts)}."

    def register_observed_detections(self, detections: list[dict[str, Any]] | None = None, speak: bool = True) -> str:
        detections = detections if detections is not None else self.current_detections
        if not detections:
            response = "No detecte objetos de interes para registrar en esta captura."
            self.memory_agent.save_event("auto_inventory_empty", {"message": response})
            return response

        for detection in detections:
            self.inventory_agent.register_object(
                detection.get("name_es") or detection.get("object_name") or detection.get("yolo_class", ""),
                detection.get("category"),
                float(detection.get("confidence", 0.0)),
                detection.get("source", "YOLOv8"),
            )
        response = self.format_registered_observation(detections)
        self.memory_agent.save_event("auto_inventory_register", {"message": response, "detections": detections})
        self.last_response = response
        self.nao_adapter.point_to_object(detections[0].get("name_es", "objeto"))
        if speak and not getattr(self.inventory_agent, "announce_callback", None):
            self.nao_adapter.speak(response)
        return response

    def process_and_register_observation(
        self, image_bgr: Any, confidence: float | None = None
    ) -> tuple[list[dict[str, Any]], Any, str]:
        detections, annotated, decision = self.process_image(image_bgr, confidence=confidence)
        if detections:
            response = self.register_observed_detections(detections, speak=True)
        else:
            response = decision
        return detections, annotated, response

    def save_correction(self, object_name: str, category: str) -> str:
        object_name = object_name.strip().lower()
        if not object_name and self.current_detections:
            object_name = self.current_detections[0].get("name_es", "")
        if not object_name:
            return "No pude guardar la correccion porque no hay objeto seleccionado."
        learned = self.learning_agent.save_correction(object_name, category)
        self.inventory_agent.correct_category(object_name, category)
        for detection in self.current_detections:
            if detection.get("name_es", "").lower() == object_name:
                detection["category"] = category
                detection["learned"] = True
        response = f"Correccion guardada. {learned}"
        self.memory_agent.save_event("correction_response", {"object": object_name, "category": category})
        return response

    def handle_command(self, command: str) -> str:
        context = {
            "detections": self.current_detections,
            "inventory": self.inventory_agent.get_inventory(),
            "llm_status": self.llm_status,
        }
        intent = self.llm_agent.interpret(command, context) if self.llm_agent else {"intent": "unknown"}
        intent_name = intent.get("intent", "unknown")
        self.memory_agent.save_event(
            "react_trace",
            {"thought": "interpretar comando", "action": intent_name, "command": command, "intent": intent},
        )

        if intent_name == "detect":
            response = self.describe_current()
        elif intent_name == "register":
            response = self.register_observed_detections(self.current_detections, speak=True)
        elif intent_name == "inventory":
            response = "Inventario actual: " + " | ".join(self.inventory_agent.list_inventory_lines())
            self.nao_adapter.report_inventory()
        elif intent_name == "classify":
            response = self.classify_current()
        elif intent_name == "correct":
            response = self.save_correction(intent.get("object_name", ""), intent.get("category", ""))
        elif intent_name == "report":
            report = self.inventory_agent.generate_report()
            response = self.llm_agent.generate_inventory_report(report) if self.llm_agent else report
            self.nao_adapter.report_inventory()
        elif intent_name == "clear":
            response = self.inventory_agent.clear_inventory()
        elif intent_name == "scan":
            response = self.nao_adapter.scan_environment()
        elif intent_name == "stop":
            response = self.nao_adapter.emergency_stop()
        else:
            response = "Comando no reconocido. Puedes pedir: muestra inventario, registra detecciones, genera reporte o corrige objeto como categoria."

        self.last_response = response
        self.memory_agent.save_event("react_trace", {"thought": "responder al usuario", "action": "speak", "result": response})
        if intent_name != "register":
            self.nao_adapter.speak(response)
        return response
