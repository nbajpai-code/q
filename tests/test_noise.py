"""Unit tests for quantum_sim.noise."""

import pytest

from quantum_sim.noise import depolarizing_state_fidelity, estimate_circuit_fidelity


def test_depolarizing_channel_decays_toward_maximally_mixed() -> None:
    f1 = depolarizing_state_fidelity(1.0, 0.1, steps=1)
    assert f1 == 0.95
    f_inf = depolarizing_state_fidelity(1.0, 0.2, steps=100)
    assert abs(f_inf - 0.5) < 1e-5


def test_estimate_circuit_fidelity_shallow_vs_deep() -> None:
    shallow = estimate_circuit_fidelity(gate_depth=20, two_qubit_error=0.002)
    deep = estimate_circuit_fidelity(gate_depth=500, two_qubit_error=0.01)
    assert shallow.nisq_viable is True
    assert deep.nisq_viable is False
    assert shallow.total_estimated_fidelity > deep.total_estimated_fidelity


def test_noise_invalid_inputs() -> None:
    with pytest.raises(ValueError):
        estimate_circuit_fidelity(0)
    with pytest.raises(ValueError):
        depolarizing_state_fidelity(1.2, 0.1)
