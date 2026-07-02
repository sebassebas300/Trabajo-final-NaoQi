from __future__ import annotations

import tempfile
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.agents.inventory_agent import InventoryAgent
from src.agents.learning_agent import LearningAgent
from src.agents.llm_command_agent import LLMCommandAgent
from src.agents.memory_agent import MemoryAgent
from src.agents.motor_control_agent import MotorControlAgent
from src.agents.orchestrator_agent import OrchestratorAgent
from src.agents.speech_agent import SpeechAgent
from src.agents.vision_agent import VisionAgent
from src.robot.simulated_nao_adapter import SimulatedNaoAdapter


def build_test_orchestrator(tmp: Path) -> OrchestratorAgent:
    memory = MemoryAgent(tmp / "memory.json")
    learning = LearningAgent(tmp / "learning.json", memory_agent=memory)
    inventory = InventoryAgent(tmp / "inventory.json", memory_agent=memory)
    speech = SpeechAgent(memory_agent=memory, enable_tts=False)
    nao = SimulatedNaoAdapter(speech_agent=speech, memory_agent=memory)
    inventory.announce_callback = lambda text: nao.speak(text)
    motor = MotorControlAgent(memory_agent=memory)
    vision = VisionAgent(learning_agent=learning, memory_agent=memory)
    llm = LLMCommandAgent(memory_agent=memory)
    llm.enabled = False
    llm.client = None
    return OrchestratorAgent(vision, speech, inventory, memory, learning, nao, motor, llm)


def main() -> None:
    with tempfile.TemporaryDirectory() as temp_dir:
        tmp = Path(temp_dir)
        orchestrator = build_test_orchestrator(tmp)

        assert orchestrator.inventory_agent.register_object("cuchara", "Utensilios de cocina")
        assert orchestrator.inventory_agent.register_object("tenedor", "Utensilios de cocina")
        assert orchestrator.inventory_agent.register_object("cepillo de dientes", "Higiene personal")
        assert orchestrator.inventory_agent.register_object("persona", "Persona")

        event = orchestrator.memory_agent.save_event("smoke", {"ok": True})
        assert event["type"] == "smoke"

        correction = orchestrator.learning_agent.save_correction("cuchara", "Cocina corregida")
        assert "aprendido" in correction.lower()

        response = orchestrator.handle_command("Muestra el inventario")
        assert "Inventario actual" in response
        assert "cuchara" in response

        action = orchestrator.nao_adapter.scan_environment()
        assert "escaneo" in action.lower()

    print("Smoke test OK: agentes, inventario, memoria, aprendizaje, orquestador y NAO simulado funcionan.")


if __name__ == "__main__":
    main()
