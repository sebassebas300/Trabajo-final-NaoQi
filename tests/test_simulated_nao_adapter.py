from src.robot.simulated_nao_adapter import SimulatedNaoAdapter


def test_simulated_nao_actions():
    nao = SimulatedNaoAdapter()
    assert "mira" in nao.look_at_object("cuchara")
    assert nao.status == "scanning"
    assert "detenido" in nao.emergency_stop()
    assert nao.status == "stopped"
