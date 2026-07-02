from scripts.smoke_test import build_test_orchestrator


def test_orchestrator_handles_inventory_command(tmp_path):
    orchestrator = build_test_orchestrator(tmp_path)
    orchestrator.inventory_agent.register_object("tenedor", "Utensilios de cocina")
    response = orchestrator.handle_command("Muestra el inventario")
    assert "tenedor" in response


def test_orchestrator_correction_uses_current_detection(tmp_path):
    orchestrator = build_test_orchestrator(tmp_path)
    orchestrator.add_manual_object("cuchara", "Utensilios de cocina")
    response = orchestrator.handle_command("Corrige este objeto como Cocina demo")
    assert "Correccion guardada" in response
    assert orchestrator.current_detections[0]["category"] == "Cocina demo"


def test_orchestrator_registers_observation_with_short_voice_message(tmp_path):
    orchestrator = build_test_orchestrator(tmp_path)
    spoken = []
    orchestrator.nao_adapter.speak = lambda text: spoken.append(text) or text
    detections = [
        {"name_es": "persona", "category": "Persona", "confidence": 0.9, "source": "YOLOv8"},
        {"name_es": "tenedor", "category": "Utensilios de cocina", "confidence": 0.8, "source": "YOLOv8"},
    ]
    response = orchestrator.register_observed_detections(detections, speak=True)
    assert response == "Se registraron 1 persona y 1 tenedor."
    inventory = orchestrator.inventory_agent.get_inventory()
    assert inventory["persona"]["count"] == 1
    assert inventory["tenedor"]["count"] == 1
    assert spoken == [
        "Se registró persona. Cantidad total: 1.",
        "Se registró tenedor. Cantidad total: 1.",
    ]
