"""Unit tests for quantum_sim.surface_code."""

import pytest

from quantum_sim.surface_code import estimate_surface_code_resources


def test_surface_code_scales_down_with_better_physical_qubits() -> None:
    noisy = estimate_surface_code_resources(physical_error_rate=0.005, target_logical_error_rate=1e-9, logical_qubits=10)
    clean = estimate_surface_code_resources(physical_error_rate=0.001, target_logical_error_rate=1e-9, logical_qubits=10)
    assert noisy.achieved_logical_error_rate <= 1e-9
    assert clean.achieved_logical_error_rate <= 1e-9
    assert clean.required_code_distance < noisy.required_code_distance
    assert clean.total_physical_qubits < noisy.total_physical_qubits


def test_surface_code_above_threshold_raises() -> None:
    with pytest.raises(ValueError):
        estimate_surface_code_resources(physical_error_rate=0.02, threshold_error_rate=0.01)
