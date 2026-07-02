from __future__ import annotations

from dataclasses import dataclass


@dataclass
class PIDController:
    kp: float = 0.45
    ki: float = 0.02
    kd: float = 0.10
    integral: float = 0.0
    previous_error: float = 0.0

    def update(self, target: float, current: float, dt: float = 1.0) -> float:
        error = target - current
        self.integral += error * dt
        derivative = (error - self.previous_error) / dt if dt else 0.0
        self.previous_error = error
        return self.kp * error + self.ki * self.integral + self.kd * derivative


class MotorControlAgent:
    """Simple simulated head orientation control toward an object's center."""

    def __init__(self, memory_agent=None) -> None:
        self.memory_agent = memory_agent
        self.pid = PIDController()
        self.orientation = 0.0

    def orient_to_bbox(self, bbox: tuple[int, int, int, int] | list[int], image_width: int) -> dict:
        if not bbox or image_width <= 0:
            return {"orientation": self.orientation, "message": "Sin bbox para orientar cabeza simulada."}
        x1, _, x2, _ = bbox
        center_x = (float(x1) + float(x2)) / 2.0
        normalized_target = ((center_x / image_width) - 0.5) * 2.0
        delta = self.pid.update(normalized_target, self.orientation)
        self.orientation = max(-1.0, min(1.0, self.orientation + delta))
        result = {
            "target": round(normalized_target, 3),
            "orientation": round(self.orientation, 3),
            "message": f"Movimiento simulado: cabeza orientada a {self.orientation:.2f}.",
        }
        if self.memory_agent:
            self.memory_agent.save_event("motor_orientation", result)
        return result
