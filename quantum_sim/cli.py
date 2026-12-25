"""Command-line interface for quantum_sim (statevector simulator & NIST PQC auditor)."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Sequence

from quantum_sim import __version__
from quantum_sim.pqc_audit import evaluate_pqc_inventory, sample_enterprise_inventory
from quantum_sim.simulator import build_bell_pair, run_grover_search, summarize_circuit


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="quantum-cli",
        description="Pure-Python Quantum Statevector Simulator & NIST PQC Readiness Auditor",
    )
    parser.add_argument("--version", action="version", version=f"quantum-cli {__version__}")

    sub = parser.add_subparsers(dest="command")

    bell_p = sub.add_parser("bell", help="Simulate a 2-qubit Bell entangled state")
    bell_p.add_argument("--shots", type=int, default=1024)
    bell_p.add_argument("--seed", type=int, default=42)

    grover_p = sub.add_parser("grover", help="Run Grover's search for a marked bitstring")
    grover_p.add_argument("--qubits", type=int, default=4)
    grover_p.add_argument("--target", type=str, default="1011")

    pqc_p = sub.add_parser("pqc-audit", help="Run NIST FIPS 203/204/205 PQC readiness audit")
    pqc_p.add_argument("--horizon", type=int, default=10, help="Estimated CRQC horizon in years")

    args = parser.parse_args(argv)
    if args.command == "bell":
        result = summarize_circuit(build_bell_pair(), shots=args.shots, seed=args.seed)
    elif args.command == "grover":
        result = run_grover_search(num_qubits=args.qubits, marked_bitstring=args.target)
    elif args.command == "pqc-audit":
        result = evaluate_pqc_inventory(sample_enterprise_inventory(), crqc_horizon_years=args.horizon)
    else:
        parser.print_help()
        return 0

    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
