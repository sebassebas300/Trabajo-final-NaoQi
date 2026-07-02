from src.agents.memory_agent import MemoryAgent


def test_memory_saves_recent_events(tmp_path):
    agent = MemoryAgent(tmp_path / "memory.json")
    agent.save_event("test", {"value": 1})
    recent = agent.recent_events()
    assert recent[-1]["type"] == "test"
    assert recent[-1]["payload"]["value"] == 1
