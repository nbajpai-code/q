"""Zero-dependency N-qubit quantum statevector simulator (Python 3.9+ stdlib).

Supports single-qubit gates (H, X, Y, Z, S, T), two-qubit gates (CNOT, CZ, SWAP),
three-qubit Toffoli (CCX), exact probability distributions, seeded projective
measurement sampling, Bell/GHZ entanglement circuits, and Grover's search.
"""

from __future__ import annotations

import cmath
import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Sequence, Tuple

SQRT2_INV = 1.0 / math.sqrt(2.0)

SINGLE_QUBIT_GATES: Dict[str, Tuple[Tuple[complex, complex], Tuple[complex, complex]]] = {
    "I": ((1 + 0j, 0j), (0j, 1 + 0j)),
    "X": ((0j, 1 + 0j), (1 + 0j, 0j)),
    "Y": ((0j, -1j), (1j, 0j)),
    "Z": ((1 + 0j, 0j), (0j, -1 + 0j)),
    "H": ((SQRT2_INV + 0j, SQRT2_INV + 0j), (SQRT2_INV + 0j, -SQRT2_INV + 0j)),
    "S": ((1 + 0j, 0j), (0j, 1j)),
    "T": ((1 + 0j, 0j), (0j, cmath.exp(1j * math.pi / 4.0))),
}


@dataclass
class QuantumCircuit:
    """Mutable N-qubit quantum circuit backed by a complex statevector."""

    num_qubits: int
    state: List[complex] = field(init=False)
    operations: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.num_qubits < 1 or self.num_qubits > 14:
            raise ValueError("num_qubits must be between 1 and 14 for pure-Python simulation")
        self.state = [0j] * (1 << self.num_qubits)
        self.state[0] = 1.0 + 0j

    def _validate_qubit(self, q: int) -> None:
        if not (0 <= q < self.num_qubits):
            raise ValueError(f"Qubit index {q} out of range [0, {self.num_qubits - 1}]")

    def _bit_mask(self, q: int) -> int:
        # Big-endian bit ordering so qubit 0 is the most significant bit in bitstrings.
        return 1 << (self.num_qubits - 1 - q)

    def apply_single(self, gate: str, target: int) -> "QuantumCircuit":
        """Apply a named single-qubit unitary gate to `target`."""
        if gate not in SINGLE_QUBIT_GATES:
            raise ValueError(f"Unsupported single-qubit gate: {gate}")
        self._validate_qubit(target)
        (u00, u01), (u10, u11) = SINGLE_QUBIT_GATES[gate]
        mask = self._bit_mask(target)
        n = len(self.state)
        for i in range(n):
            if (i & mask) == 0:
                j = i | mask
                a0 = self.state[i]
                a1 = self.state[j]
                self.state[i] = u00 * a0 + u01 * a1
                self.state[j] = u10 * a0 + u11 * a1
        self.operations.append(f"{gate}({target})")
        return self

    def h(self, target: int) -> "QuantumCircuit":
        return self.apply_single("H", target)

    def x(self, target: int) -> "QuantumCircuit":
        return self.apply_single("X", target)

    def y(self, target: int) -> "QuantumCircuit":
        return self.apply_single("Y", target)

    def z(self, target: int) -> "QuantumCircuit":
        return self.apply_single("Z", target)

    def s(self, target: int) -> "QuantumCircuit":
        return self.apply_single("S", target)

    def t(self, target: int) -> "QuantumCircuit":
        return self.apply_single("T", target)

    def cnot(self, control: int, target: int) -> "QuantumCircuit":
        """Apply Controlled-NOT (CX) gate."""
        self._validate_qubit(control)
        self._validate_qubit(target)
        if control == target:
            raise ValueError("control and target qubits must differ")
        c_mask = self._bit_mask(control)
        t_mask = self._bit_mask(target)
        for i in range(len(self.state)):
            if (i & c_mask) and not (i & t_mask):
                j = i | t_mask
                self.state[i], self.state[j] = self.state[j], self.state[i]
        self.operations.append(f"CNOT({control},{target})")
        return self

    def cz(self, control: int, target: int) -> "QuantumCircuit":
        """Apply Controlled-Z phase flip gate."""
        self._validate_qubit(control)
        self._validate_qubit(target)
        if control == target:
            raise ValueError("control and target qubits must differ")
        c_mask = self._bit_mask(control)
        t_mask = self._bit_mask(target)
        for i in range(len(self.state)):
            if (i & c_mask) and (i & t_mask):
                self.state[i] = -self.state[i]
        self.operations.append(f"CZ({control},{target})")
        return self

    def swap(self, q1: int, q2: int) -> "QuantumCircuit":
        """Swap two qubits."""
        self._validate_qubit(q1)
        self._validate_qubit(q2)
        if q1 == q2:
            return self
        m1 = self._bit_mask(q1)
        m2 = self._bit_mask(q2)
        for i in range(len(self.state)):
            b1 = bool(i & m1)
            b2 = bool(i & m2)
            if b1 and not b2:
                j = (i ^ m1) | m2
                self.state[i], self.state[j] = self.state[j], self.state[i]
        self.operations.append(f"SWAP({q1},{q2})")
        return self

    def toffoli(self, control1: int, control2: int, target: int) -> "QuantumCircuit":
        """Apply Toffoli (CCX) three-qubit controlled-controlled-NOT gate."""
        for q in (control1, control2, target):
            self._validate_qubit(q)
        if len({control1, control2, target}) != 3:
            raise ValueError("control1, control2, and target must be distinct qubits")
        c1 = self._bit_mask(control1)
        c2 = self._bit_mask(control2)
        tm = self._bit_mask(target)
        for i in range(len(self.state)):
            if (i & c1) and (i & c2) and not (i & tm):
                j = i | tm
                self.state[i], self.state[j] = self.state[j], self.state[i]
        self.operations.append(f"CCX({control1},{control2},{target})")
        return self

    def norm_squared(self) -> float:
        """Return sum of |amplitude|^2 (should equal 1.0 for unitary evolution)."""
        return sum(abs(a) ** 2 for a in self.state)

    def probabilities(self, min_prob: float = 1e-12) -> Dict[str, float]:
        """Return measurement probabilities keyed by bitstring."""
        probs: Dict[str, float] = {}
        for idx, amp in enumerate(self.state):
            p = abs(amp) ** 2
            if p >= min_prob:
                bitstring = format(idx, f"0{self.num_qubits}b")
                probs[bitstring] = round(p, 10)
        return probs

    def sample(self, shots: int = 1024, seed: int = 42) -> Dict[str, int]:
        """Sample computational-basis measurement outcomes deterministically."""
        if shots < 1:
            raise ValueError("shots must be >= 1")
        rng = random.Random(seed)  # nosec B311 - deterministic quantum simulation sampling
        weights = [abs(a) ** 2 for a in self.state]
        outcomes = rng.choices(range(len(self.state)), weights=weights, k=shots)
        counts: Dict[str, int] = {}
        for idx in outcomes:
            key = format(idx, f"0{self.num_qubits}b")
            counts[key] = counts.get(key, 0) + 1
        return dict(sorted(counts.items()))


def build_bell_pair() -> QuantumCircuit:
    """Construct the maximally entangled Bell state (|00> + |11>) / sqrt(2)."""
    qc = QuantumCircuit(2)
    return qc.h(0).cnot(0, 1)


def build_ghz_state(num_qubits: int = 3) -> QuantumCircuit:
    """Construct an N-qubit GHZ entangled state (|0...0> + |1...1>) / sqrt(2)."""
    if num_qubits < 2:
        raise ValueError("GHZ state requires at least 2 qubits")
    qc = QuantumCircuit(num_qubits)
    qc.h(0)
    for q in range(num_qubits - 1):
        qc.cnot(q, q + 1)
    return qc


def run_grover_search(
    num_qubits: int,
    marked_bitstring: str,
    iterations: int | None = None,
) -> Dict[str, object]:
    """Run Grover's amplitude amplification search for a single marked bitstring."""
    if len(marked_bitstring) != num_qubits or any(c not in "01" for c in marked_bitstring):
        raise ValueError(f"marked_bitstring must be a {num_qubits}-bit binary string")
    target_idx = int(marked_bitstring, 2)
    n_states = 1 << num_qubits
    if iterations is None:
        iterations = max(1, int(round((math.pi / 4.0) * math.sqrt(n_states))))

    qc = QuantumCircuit(num_qubits)
    for q in range(num_qubits):
        qc.h(q)

    for _ in range(iterations):
        # Phase oracle: flip sign of marked basis state.
        qc.state[target_idx] = -qc.state[target_idx]
        # Grover diffusion operator: inversion about the mean amplitude.
        mean_amp = sum(qc.state) / n_states
        qc.state = [2.0 * mean_amp - a for a in qc.state]
        qc.operations.append(f"GROVER_STEP({marked_bitstring})")

    probs = qc.probabilities()
    top_state = max(probs.items(), key=lambda kv: kv[1])
    return {
        "num_qubits": num_qubits,
        "marked_bitstring": marked_bitstring,
        "iterations": iterations,
        "target_probability": probs.get(marked_bitstring, 0.0),
        "most_likely_state": top_state[0],
        "most_likely_probability": top_state[1],
        "norm_squared": round(qc.norm_squared(), 12),
    }


def summarize_circuit(qc: QuantumCircuit, shots: int = 1024, seed: int = 42) -> Dict[str, object]:
    """Return a structured summary of circuit gates, probabilities, and sample counts."""
    return {
        "num_qubits": qc.num_qubits,
        "gate_count": len(qc.operations),
        "operations": list(qc.operations),
        "norm_squared": round(qc.norm_squared(), 12),
        "probabilities": qc.probabilities(),
        "samples": qc.sample(shots=shots, seed=seed),
    }


def list_supported_gates() -> Sequence[str]:
    """Return all supported gate names."""
    return (*SINGLE_QUBIT_GATES.keys(), "CNOT", "CZ", "SWAP", "CCX")
