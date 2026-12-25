"""Noisy single-qubit quantum channels (depolarizing, T1/T2 decoherence) and fidelity budget."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Dict


@dataclass(frozen=True)
class NoiseFidelityReport:
    """Simulated circuit fidelity under depolarizing gate error and T1/T2 decoherence."""

    gate_depth: int
    two_qubit_error: float
    circuit_time_us: float
    t1_us: float
    t2_us: float
    gate_fidelity: float
    coherence_fidelity: float
    total_estimated_fidelity: float
    nisq_viable: bool

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


def depolarizing_state_fidelity(initial_fidelity: float, error_prob: float, steps: int = 1) -> float:
    """Apply single-qubit depolarizing channel iteratively: F' = (1 - p)*F + p/2."""
    if not (0.0 <= initial_fidelity <= 1.0):
        raise ValueError("initial_fidelity must be in [0.0, 1.0].")
    if not (0.0 <= error_prob <= 1.0):
        raise ValueError("error_prob must be in [0.0, 1.0].")
    if steps < 0:
        raise ValueError("steps must be non-negative.")

    f = initial_fidelity
    for _ in range(steps):
        f = (1.0 - error_prob) * f + 0.5 * error_prob
    return round(f, 6)


def estimate_circuit_fidelity(
    gate_depth: int,
    two_qubit_error: float = 0.005,
    gate_time_ns: float = 100.0,
    t1_us: float = 150.0,
    t2_us: float = 100.0,
) -> NoiseFidelityReport:
    """Estimate combined gate-error and T1/T2 thermal relaxation fidelity for a NISQ circuit."""
    if gate_depth <= 0 or gate_time_ns <= 0 or t1_us <= 0 or t2_us <= 0:
        raise ValueError("gate_depth, gate_time_ns, t1_us, and t2_us must be positive.")
    if not (0.0 <= two_qubit_error <= 1.0):
        raise ValueError("two_qubit_error must be in [0.0, 1.0].")

    circuit_time_us = (gate_depth * gate_time_ns) / 1000.0
    gate_fid = (1.0 - two_qubit_error) ** gate_depth
    # Combined T1/T2 exponential decoherence approximation
    coh_fid = 0.5 * (math.exp(-circuit_time_us / t1_us) + math.exp(-circuit_time_us / t2_us))
    total_fid = gate_fid * coh_fid

    return NoiseFidelityReport(
        gate_depth=gate_depth,
        two_qubit_error=two_qubit_error,
        circuit_time_us=round(circuit_time_us, 4),
        t1_us=t1_us,
        t2_us=t2_us,
        gate_fidelity=round(gate_fid, 5),
        coherence_fidelity=round(coh_fid, 5),
        total_estimated_fidelity=round(total_fid, 5),
        nisq_viable=total_fid >= 0.50,
    )
