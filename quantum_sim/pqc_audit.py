"""NIST Post-Quantum Cryptography (PQC) Migration Readiness Auditor.

Zero-dependency (Python 3.9+ stdlib) cryptographic inventory evaluator mapping
legacy asymmetric & symmetric primitives to NIST FIPS 203 (ML-KEM), FIPS 204
(ML-DSA), and FIPS 205 (SLH-DSA), with Mosca's inequality Harvest-Now-Decrypt-Later
(HNDL) risk scoring and canonical SHA-256 attestation digests.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Sequence


@dataclass(frozen=True)
class CryptoAsset:
    """Represents a cryptographic primitive deployed in an enterprise system."""

    asset_id: str
    service: str
    algorithm: str
    usage: str  # key_exchange | signature | symmetric | hash
    data_retention_years: int = 5
    migration_years: int = 2


@dataclass(frozen=True)
class MigrationRule:
    quantum_threat: str  # shor_broken | grover_weakened | quantum_resistant
    severity: str  # critical | high | medium | low
    nist_replacement: str
    standard: str
    rationale: str


ALGORITHM_RULES: Dict[str, MigrationRule] = {
    "RSA-2048": MigrationRule(
        quantum_threat="shor_broken",
        severity="critical",
        nist_replacement="ML-KEM-768 (KEM) / ML-DSA-65 (Sign)",
        standard="NIST FIPS 203 / FIPS 204",
        rationale="Factoring broken in polynomial time by Shor's algorithm.",
    ),
    "RSA-3072": MigrationRule(
        quantum_threat="shor_broken",
        severity="critical",
        nist_replacement="ML-KEM-768 (KEM) / ML-DSA-65 (Sign)",
        standard="NIST FIPS 203 / FIPS 204",
        rationale="All classical RSA key sizes are vulnerable to Shor's algorithm.",
    ),
    "RSA-4096": MigrationRule(
        quantum_threat="shor_broken",
        severity="high",
        nist_replacement="ML-KEM-1024 (KEM) / ML-DSA-87 (Sign)",
        standard="NIST FIPS 203 / FIPS 204",
        rationale="Larger RSA moduli do not prevent polynomial-time Shor attacks.",
    ),
    "ECDSA-P256": MigrationRule(
        quantum_threat="shor_broken",
        severity="critical",
        nist_replacement="ML-DSA-65 or SLH-DSA-SHA2-128f",
        standard="NIST FIPS 204 / FIPS 205",
        rationale="Elliptic-curve discrete log broken by Shor's algorithm.",
    ),
    "ECDSA-P384": MigrationRule(
        quantum_threat="shor_broken",
        severity="high",
        nist_replacement="ML-DSA-87 or SLH-DSA-SHA2-192f",
        standard="NIST FIPS 204 / FIPS 205",
        rationale="Elliptic-curve discrete log broken by Shor's algorithm.",
    ),
    "ED25519": MigrationRule(
        quantum_threat="shor_broken",
        severity="high",
        nist_replacement="ML-DSA-65",
        standard="NIST FIPS 204",
        rationale="Twisted Edwards ECDLP is broken by Shor's algorithm.",
    ),
    "ECDH-X25519": MigrationRule(
        quantum_threat="shor_broken",
        severity="critical",
        nist_replacement="X25519MLKEM768 (hybrid) -> ML-KEM-768",
        standard="NIST FIPS 203",
        rationale="Key exchange traffic is directly exposed to Harvest-Now-Decrypt-Later.",
    ),
    "DH-2048": MigrationRule(
        quantum_threat="shor_broken",
        severity="critical",
        nist_replacement="ML-KEM-768",
        standard="NIST FIPS 203",
        rationale="Finite-field discrete log broken by Shor's algorithm.",
    ),
    "AES-128": MigrationRule(
        quantum_threat="grover_weakened",
        severity="medium",
        nist_replacement="AES-256-GCM",
        standard="NIST SP 800-38D / CNSA 2.0",
        rationale="Grover's algorithm halves effective symmetric security margin to ~64 bits.",
    ),
    "AES-256": MigrationRule(
        quantum_threat="quantum_resistant",
        severity="low",
        nist_replacement="Retain AES-256-GCM",
        standard="CNSA 2.0",
        rationale="Retains 128-bit post-quantum security margin against Grover's algorithm.",
    ),
    "SHA-256": MigrationRule(
        quantum_threat="grover_weakened",
        severity="low",
        nist_replacement="SHA-384 / SHA3-384 for CNSA 2.0 high-assurance",
        standard="FIPS 180-4 / FIPS 202",
        rationale="Acceptable for most uses; upgrade to 384-bit hashes for long-lived roots.",
    ),
    "SHA-384": MigrationRule(
        quantum_threat="quantum_resistant",
        severity="low",
        nist_replacement="Retain SHA-384",
        standard="CNSA 2.0",
        rationale="Meets CNSA 2.0 post-quantum hash strength.",
    ),
    "ML-KEM-768": MigrationRule(
        quantum_threat="quantum_resistant",
        severity="low",
        nist_replacement="Compliant (NIST FIPS 203)",
        standard="NIST FIPS 203",
        rationale="Standardized module-lattice key encapsulation mechanism.",
    ),
    "ML-KEM-1024": MigrationRule(
        quantum_threat="quantum_resistant",
        severity="low",
        nist_replacement="Compliant (NIST FIPS 203 / CNSA 2.0)",
        standard="NIST FIPS 203",
        rationale="CNSA 2.0 high-security lattice KEM.",
    ),
    "ML-DSA-65": MigrationRule(
        quantum_threat="quantum_resistant",
        severity="low",
        nist_replacement="Compliant (NIST FIPS 204)",
        standard="NIST FIPS 204",
        rationale="Standardized module-lattice digital signature algorithm.",
    ),
    "ML-DSA-87": MigrationRule(
        quantum_threat="quantum_resistant",
        severity="low",
        nist_replacement="Compliant (NIST FIPS 204 / CNSA 2.0)",
        standard="NIST FIPS 204",
        rationale="CNSA 2.0 high-security lattice digital signature algorithm.",
    ),
    "SLH-DSA-SHA2-128F": MigrationRule(
        quantum_threat="quantum_resistant",
        severity="low",
        nist_replacement="Compliant (NIST FIPS 205)",
        standard="NIST FIPS 205",
        rationale="Stateless hash-based signature scheme.",
    ),
}

SEVERITY_PENALTY = {"critical": 25.0, "high": 18.0, "medium": 8.0, "low": 0.0}


def evaluate_pqc_inventory(
    assets: Sequence[CryptoAsset],
    crqc_horizon_years: int = 10,
) -> Dict[str, Any]:
    """Evaluate cryptographic inventory for PQC readiness and HNDL exposure.

    Applies Mosca's inequality: if ``data_retention_years + migration_years > crqc_horizon_years``
    for any Shor-broken algorithm, flags urgent Harvest-Now-Decrypt-Later (HNDL) risk.
    """
    if crqc_horizon_years < 1:
        raise ValueError("crqc_horizon_years must be >= 1")

    findings: List[Dict[str, Any]] = []
    penalty_sum = 0.0
    hndl_urgent_count = 0
    shor_vulnerable_count = 0

    for asset in assets:
        algo_key = asset.algorithm.strip().upper()
        rule = ALGORITHM_RULES.get(
            algo_key,
            MigrationRule(
                quantum_threat="unknown",
                severity="medium",
                nist_replacement="Review against NIST FIPS 203/204/205",
                standard="NIST IR 8547",
                rationale="Unrecognized algorithm requires manual cryptographic review.",
            ),
        )
        mosca_span = asset.data_retention_years + asset.migration_years
        hndl_urgent = rule.quantum_threat == "shor_broken" and mosca_span > crqc_horizon_years
        if rule.quantum_threat == "shor_broken":
            shor_vulnerable_count += 1
        if hndl_urgent:
            hndl_urgent_count += 1

        item_penalty = SEVERITY_PENALTY.get(rule.severity, 10.0)
        if hndl_urgent:
            item_penalty += 10.0
        penalty_sum += item_penalty

        findings.append(
            {
                **asdict(asset),
                "normalized_algorithm": algo_key,
                "quantum_threat": rule.quantum_threat,
                "severity": "critical" if hndl_urgent else rule.severity,
                "hndl_urgent": hndl_urgent,
                "mosca_span_years": mosca_span,
                "nist_replacement": rule.nist_replacement,
                "standard": rule.standard,
                "rationale": rule.rationale,
            }
        )

    readiness_score = max(0.0, round(100.0 - penalty_sum, 2))
    if readiness_score >= 85.0 and hndl_urgent_count == 0:
        tier = "PQC_READY"
    elif readiness_score >= 60.0 and hndl_urgent_count == 0:
        tier = "TRANSITION_IN_PROGRESS"
    else:
        tier = "URGENT_MIGRATION_REQUIRED"

    report_core = {
        "crqc_horizon_years": crqc_horizon_years,
        "total_assets": len(assets),
        "shor_vulnerable_count": shor_vulnerable_count,
        "hndl_urgent_count": hndl_urgent_count,
        "readiness_score": readiness_score,
        "readiness_tier": tier,
        "findings": findings,
    }
    canonical = json.dumps(report_core, sort_keys=True, separators=(",", ":")).encode("utf-8")
    attestation_sha256 = hashlib.sha256(canonical).hexdigest()

    return {
        **report_core,
        "attestation_sha256": attestation_sha256,
    }


def sample_enterprise_inventory() -> List[CryptoAsset]:
    """Return a realistic mixed enterprise cryptographic inventory for demos/CLI."""
    return [
        CryptoAsset("tls-edge-01", "api-gateway", "ECDH-X25519", "key_exchange", 10, 3),
        CryptoAsset("pki-root-01", "enterprise-ca", "RSA-2048", "signature", 12, 3),
        CryptoAsset("kms-data-01", "billing-vault", "AES-256", "symmetric", 10, 1),
        CryptoAsset("mesh-kem-01", "zero-trust-mesh", "ML-KEM-768", "key_exchange", 10, 1),
        CryptoAsset("code-sign-01", "release-pipeline", "ML-DSA-65", "signature", 7, 1),
    ]
