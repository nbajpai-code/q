# Changelog

All notable changes to this project are documented in this file.

## [1.0.0] - 2026-12-25

### Added
- **Quantum Statevector Simulator** (`quantum_sim/simulator.py`): zero-dependency N-qubit statevector engine supporting H, X, Y, Z, S, T, CNOT, CZ, SWAP, Toffoli (CCX), Bell/GHZ entangled states, Grover's search, exact probabilities, and seeded measurement sampling.
- **NIST PQC Readiness Auditor** (`quantum_sim/pqc_audit.py`): maps legacy primitives to NIST FIPS 203 (ML-KEM), FIPS 204 (ML-DSA), and FIPS 205 (SLH-DSA), evaluates Mosca's inequality Harvest-Now-Decrypt-Later (HNDL) risk, and emits canonical SHA-256 attestation digests.
- **Packaged CLI** (`quantum-cli` via `pyproject.toml` and `quantum_sim/cli.py`): `--version`, `bell`, `grover`, and `pqc-audit` commands.
- **CI & Automated Release Pipeline** (`.github/workflows/ci.yml`, `.github/workflows/release.yml`): Ruff, Bandit, pytest, wheel/sdist build, clean install smoke test, `SHA256SUMS.txt`, and GitHub Release publishing.
- **Security Policy** (`SECURITY.md`).
