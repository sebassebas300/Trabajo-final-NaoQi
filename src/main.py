from __future__ import annotations

import os

from src.agents.inventory_agent import InventoryAgent
from src.agents.learning_agent import LearningAgent
from src.agents.llm_command_agent import LLMCommandAgent
from src.agents.memory_agent import MemoryAgent
from src.agents.motor_control_agent import MotorControlAgent
from src.agents.orchestrator_agent import OrchestratorAgent
from src.agents.speech_agent import SpeechAgent
from src.agents.vision_agent import VisionAgent
from src.gui.desktop_app import DesktopApp
from src.robot.simulated_nao_adapter import SimulatedNaoAdapter


def build_orchestrator() -> OrchestratorAgent:
    memory = MemoryAgent()
    learning = LearningAgent(memory_agent=memory)
    speech = SpeechAgent(memory_agent=memory)
    nao = SimulatedNaoAdapter(speech_agent=speech, memory_agent=memory)
    motor = MotorControlAgent(memory_agent=memory)
    vision = VisionAgent(learning_agent=learning, memory_agent=memory)
    inventory = InventoryAgent(memory_agent=memory)
    inventory.announce_callback = lambda text: nao.speak(text)
    llm = LLMCommandAgent(memory_agent=memory)
    return OrchestratorAgent(
        vision_agent=vision,
        speech_agent=speech,
        inventory_agent=inventory,
        memory_agent=memory,
        learning_agent=learning,
        nao_adapter=nao,
        motor_agent=motor,
        llm_agent=llm,
    )


def main() -> None:
    orchestrator = build_orchestrator()
    if os.getenv("NAO_AGENT_HEADLESS_CHECK") == "1":
        print("NAO-Agent headless check OK")
        print(f"LLM mode: {orchestrator.llm_status}")
        return
    app = DesktopApp(orchestrator)
    app.run()
