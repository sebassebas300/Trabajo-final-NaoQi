from src.agents.learning_agent import LearningAgent


def test_learning_applies_category_override(tmp_path):
    agent = LearningAgent(tmp_path / "learning.json")
    agent.save_correction("cuchara", "Categoria aprendida")
    detection = {"name_es": "cuchara", "category": "Utensilios de cocina"}
    updated = agent.apply_to_detection(detection)
    assert updated["category"] == "Categoria aprendida"
    assert updated["learned"] is True
