from src.agents.inventory_agent import InventoryAgent


def test_inventory_register_report_and_clear(tmp_path):
    agent = InventoryAgent(tmp_path / "inventory.json")
    assert "cuchara" in agent.register_object("cuchara", "Utensilios de cocina")
    assert agent.get_inventory()["cuchara"]["count"] == 1
    assert "Total: 1" in agent.generate_report()
    assert "limpiado" in agent.clear_inventory()
    assert agent.get_inventory() == {}
