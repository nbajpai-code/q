"""Tests for the pure-Python quantum statevector simulator."""

from __future__ import annotations

import math

import pytest

from quantum_sim.simulator import (
    QuantumCircuit,
    build_bell_pair,
    build_ghz_state,
    run_grover_search,
    summarize_circuit,
)


def test_bell_pair_entanglement_and_sampling() -> None:
    qc = build_bell_pair()
    assert math.isclose(qc.norm_squared(), 1.0, rel_tol=1e-9)
    probs = qc.probabilities()
    assert set(probs.keys()) == {"00", "11"}
    assert math.isclose(probs["00"], 0.5, abs_tol=1e-6)
    assert math.isclose(probs["11"], 0.5, abs_tol=1e-6)

    samples = qc.sample(shots=500, seed=7)
    assert sum(samples.values()) == 500
    assert set(samples.keys()) == {"00", "11"}


def test_ghz_and_multi_qubit_gates() -> None:
    ghz = build_ghz_state(4)
    probs = ghz.probabilities()
    assert set(probs.keys()) == {"0000", "1111"}
    assert math.isclose(probs["0000"], 0.5, abs_tol=1e-6)

    # Verify SWAP and Toffoli (CCX)
    qc = QuantumCircuit(3).x(0).x(1).toffoli(0, 1, 2).swap(0, 2)
    assert qc.probabilities() == {"111": 1.0}

    # Verify CZ phase kickback with Hadamard sandwich equals CNOT
    qc_cz = QuantumCircuit(2).x(0).h(1).cz(0, 1).h(1)
    assert qc_cz.probabilities() == {"11": 1.0}


def test_grover_search_amplifies_target_state() -> None:
    result = run_grover_search(num_qubits=4, marked_bitstring="1011")
    assert result["most_likely_state"] == "1011"
    assert result["target_probability"] > 0.95
    assert math.isclose(result["norm_squared"], 1.0, rel_tol=1e-9)


def test_validation_and_summary() -> None:
    with pytest.raises(ValueError):
        QuantumCircuit(0)
    with pytest.raises(ValueError):
        QuantumCircuit(2).cnot(1, 1)
    summary = summarize_circuit(build_bell_pair(), shots=100, seed=1)
    assert summary["gate_count"] == 2
    assert sum(summary["samples"].values()) == 100
