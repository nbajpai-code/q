"""Surface-code quantum error correction logical error-rate & physical-qubit overhead estimator."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Dict


@dataclass(frozen=True)
class SurfaceCodeEstimate:
    """Fault-tolerant surface-code resource estimate for a target logical error rate."""

    physical_error_rate: float
    threshold_error_rate: float
    target_logical_error_rate: float
    logical_qubits: int
    required_code_distance: int
    achieved_logical_error_rate: float
    physical_qubits_per_logical: int
    total_physical_qubits: int

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


def estimate_surface_code_resources(
    physical_error_rate: float,
    target_logical_error_rate: float = 1e-12,
    logical_qubits: int = 100,
    threshold_error_rate: float = 0.01,
) -> SurfaceCodeEstimate:
    """Estimate odd code distance d and 2*d^2 physical qubits per logical qubit.

    Uses standard rotated surface-code scaling p_L ≈ 0.1 * (p / p_th)^((d + 1) / 2).
    """
    if not (0.0 < physical_error_rate < threshold_error_rate):
        raise ValueError("physical_error_rate must lie strictly between 0 and threshold_error_rate.")
    if not (0.0 < target_logical_error_rate < 1.0):
        raise ValueError("target_logical_error_rate must be in (0, 1).")
    if logical_qubits <= 0:
        raise ValueError("logical_qubits must be positive.")

    ratio = physical_error_rate / threshold_error_rate
    d = 3
    achieved = 0.1 * (ratio ** ((d + 1) / 2.0))
    while achieved > target_logical_error_rate and d < 101:
        d += 2
        achieved = 0.1 * (ratio ** ((d + 1) / 2.0))

    # Rotated planar surface code uses d^2 data + (d^2 - 1) ancilla ≈ 2 * d^2 physical qubits
    phys_per_log = 2 * (d * d)
    return SurfaceCodeEstimate(
        physical_error_rate=physical_error_rate,
        threshold_error_rate=threshold_error_rate,
        target_logical_error_rate=target_logical_error_rate,
        logical_qubits=logical_qubits,
        required_code_distance=d,
        achieved_logical_error_rate=achieved,
        physical_qubits_per_logical=phys_per_log,
        total_physical_qubits=phys_per_log * logical_qubits,
    )
