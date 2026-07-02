from __future__ import annotations

from src.robot.nao_adapter import NaoAdapter


class SimulatedNaoAdapter(NaoAdapter):
    """Local NAO simulation used when no physical robot is available."""

    def __init__(self, speech_agent=None, memory_agent=None) -> None:
        self.speech_agent = speech_agent
        self.memory_agent = memory_agent
        self.status = "idle"
        self.last_action = "NAO en espera."

    def _set_action(self, status: str, action: str) -> str:
        self.status = status
        self.last_action = action
        if self.memory_agent:
            self.memory_agent.save_event("nao_action", {"status": status, "action": action})
        return action

    def speak(self, text: str) -> str:
        self._set_action("speaking", f"NAO reporta: {text}")
        if self.speech_agent:
            self.speech_agent.speak(text)
        return self.last_action

    def look_at_object(self, object_name: str) -> str:
        return self._set_action("scanning", f"NAO mira el objeto: {object_name}.")

    def point_to_object(self, object_name: str) -> str:
        return self._set_action("pointing", f"NAO senala el objeto: {object_name}.")

    def scan_environment(self) -> str:
        return self._set_action("scanning", "NAO ejecuta escaneo del entorno.")

    def idle(self) -> str:
        return self._set_action("idle", "NAO vuelve a estado idle.")

    def emergency_stop(self) -> str:
        return self._set_action("stopped", "NAO detenido por seguridad.")

    def report_inventory(self) -> str:
        return self._set_action("speaking", "NAO reporta inventario.")
