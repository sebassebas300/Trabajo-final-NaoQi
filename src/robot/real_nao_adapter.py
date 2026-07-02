from __future__ import annotations

from src.robot.nao_adapter import NaoAdapter


class RealNaoAdapter(NaoAdapter):
    """Placeholder for future NAOqi integration.

    This class deliberately avoids importing NAOqi at module import time so the
    desktop demo works on machines without the physical robot SDK.
    """

    def __init__(self, ip: str = "127.0.0.1", port: int = 9559) -> None:
        self.ip = ip
        self.port = port
        self.connected = False
        self.status = "unavailable"
        self.last_action = "NAOqi no inicializado. Use SimulatedNaoAdapter para la demo local."

    def _not_ready(self, action: str) -> str:
        self.last_action = f"Integracion NAOqi futura: {action}. SDK no requerido para esta demo."
        return self.last_action

    def speak(self, text: str) -> str:
        return self._not_ready(f"hablar '{text}'")

    def look_at_object(self, object_name: str) -> str:
        return self._not_ready(f"mirar {object_name}")

    def point_to_object(self, object_name: str) -> str:
        return self._not_ready(f"senalar {object_name}")

    def scan_environment(self) -> str:
        return self._not_ready("escanear entorno")

    def idle(self) -> str:
        return self._not_ready("idle")

    def emergency_stop(self) -> str:
        return self._not_ready("parada de emergencia")
