"""Tests for the NIST PQC Migration Readiness Auditor."""

from __future__ import annotations

import pytest

from quantum_sim.pqc_audit import (
    CryptoAsset,
    evaluate_pqc_inventory,
    sample_enterprise_inventory,
)


def test_enterprise_inventory_flags_hndl_and_attestation() -> None:
    report = evaluate_pqc_inventory(sample_enterprise_inventory(), crqc_horizon_years=10)
    assert report["total_assets"] == 5
    assert report["shor_vulnerable_count"] == 2
    assert report["hndl_urgent_count"] == 2
    assert report["readiness_tier"] == "URGENT_MIGRATION_REQUIRED"
    assert len(report["attestation_sha256"]) == 64

    # Attestation must be deterministic for identical inputs
    report2 = evaluate_pqc_inventory(sample_enterprise_inventory(), crqc_horizon_years=10)
    assert report["attestation_sha256"] == report2["attestation_sha256"]


def test_pqc_compliant_inventory_scores_100() -> None:
    assets = [
        CryptoAsset("kem-1", "edge", "ML-KEM-1024", "key_exchange", 15, 1),
        CryptoAsset("sig-1", "ca", "ML-DSA-87", "signature", 15, 1),
        CryptoAsset("sym-1", "db", "AES-256", "symmetric", 15, 1),
        CryptoAsset("hash-1", "log", "SHA-384", "hash", 15, 1),
    ]
    report = evaluate_pqc_inventory(assets, crqc_horizon_years=8)
    assert report["readiness_score"] == 100.0
    assert report["readiness_tier"] == "PQC_READY"
    assert report["hndl_urgent_count"] == 0


def test_invalid_horizon_rejected() -> None:
    with pytest.raises(ValueError):
        evaluate_pqc_inventory([], crqc_horizon_years=0)
