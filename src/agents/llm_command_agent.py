from __future__ import annotations

import json
import re
from typing import Any

from src.config.settings import LLM_MODEL, LLM_PROVIDER, OPENAI_API_KEY


class LLMCommandAgent:
    """Optional LLM intent parser and natural language response generator."""

    def __init__(self, memory_agent=None) -> None:
        self.memory_agent = memory_agent
        self.provider = LLM_PROVIDER
        self.model = LLM_MODEL
        self.enabled = bool(OPENAI_API_KEY)
        self.client = None
        if self.enabled:
            try:
                from openai import OpenAI

                self.client = OpenAI(api_key=OPENAI_API_KEY)
            except Exception as exc:
                self.enabled = False
                if self.memory_agent:
                    self.memory_agent.save_event("llm_unavailable", {"error": str(exc)})

    @property
    def status(self) -> str:
        return f"LLM activo: {self.provider}/{self.model}" if self.enabled else "Modo fallback sin LLM"

    def interpret(self, command: str, context: dict[str, Any]) -> dict[str, Any] | None:
        if not self.enabled or not self.client:
            return self.rule_based_intent(command)
        prompt = (
            "Interpreta el comando para un robot de inventario. Devuelve SOLO JSON con "
            "intent, object_name, category. Intents validos: detect, register, inventory, "
            "classify, correct, report, clear, scan, stop, unknown.\n"
            f"Comando: {command}\nContexto: {json.dumps(context, ensure_ascii=False)}"
        )
        try:
            response = self.client.responses.create(
                model=self.model,
                input=prompt,
                temperature=0,
            )
            text = response.output_text.strip()
            return json.loads(text)
        except Exception as exc:
            if self.memory_agent:
                self.memory_agent.save_event("llm_error", {"error": str(exc)})
            return self.rule_based_intent(command)

    def rule_based_intent(self, command: str) -> dict[str, Any]:
        original = command.strip()
        text = original.lower()
        if not text:
            return {"intent": "unknown", "object_name": "", "category": ""}
        if any(word in text for word in ["detente", "parar", "stop", "emergencia"]):
            return {"intent": "stop", "object_name": "", "category": ""}
        if "limpia" in text and "inventario" in text:
            return {"intent": "clear", "object_name": "", "category": ""}
        if "reporte" in text:
            return {"intent": "report", "object_name": "", "category": ""}
        if "inventario" in text and any(word in text for word in ["muestra", "mostrar", "que hay", "qué hay"]):
            return {"intent": "inventory", "object_name": "", "category": ""}
        if any(phrase in text for phrase in ["que objetos ves", "qué objetos ves", "que ves", "qué ves"]):
            return {"intent": "detect", "object_name": "", "category": ""}
        if "clasifica" in text:
            return {"intent": "classify", "object_name": "", "category": ""}
        if "escanea" in text or "scan" in text:
            return {"intent": "scan", "object_name": "", "category": ""}
        if "corrige" in text and "como" in text:
            match = re.search(r"corrige\s+(.*?)\s+como\s+(.+)$", original, flags=re.IGNORECASE)
            if match:
                obj = match.group(1).strip()
                if obj.lower() in {"este objeto", "esto", "objeto"}:
                    obj = ""
                return {"intent": "correct", "object_name": obj, "category": match.group(2).strip()}
        if "registra" in text or "registrar" in text:
            return {"intent": "register", "object_name": "", "category": ""}
        return {"intent": "unknown", "object_name": "", "category": ""}

    def generate_inventory_report(self, inventory_report: str) -> str:
        if not self.enabled or not self.client:
            return inventory_report
        try:
            response = self.client.responses.create(
                model=self.model,
                input=f"Convierte este reporte en una frase natural breve de robot NAO: {inventory_report}",
                temperature=0.2,
            )
            return response.output_text.strip()
        except Exception:
            return inventory_report
