"""Unit tests for the PSI and KS drift engine."""

import numpy as np
import pytest

from app.services.drift_engine import (
    classify_drift,
    evaluate_batch,
    evaluate_feature,
    generate_baseline_sample,
    generate_current_sample,
    ks_two_sample,
    population_stability_index,
)


def test_psi_is_near_zero_for_identical_distributions() -> None:
    rng = np.random.default_rng(7)
    sample = rng.normal(0.0, 1.0, size=2000)
    psi = population_stability_index(sample, sample.copy())
    assert psi < 0.02


def test_psi_increases_when_distribution_shifts() -> None:
    rng = np.random.default_rng(11)
    baseline = rng.normal(0.0, 1.0, size=2500)
    shifted = rng.normal(1.4, 1.1, size=2500)
    psi = population_stability_index(baseline, shifted)
    assert psi > 0.25


def test_ks_detects_shifted_samples() -> None:
    rng = np.random.default_rng(3)
    baseline = rng.normal(0.0, 1.0, size=1500)
    shifted = rng.normal(0.8, 1.0, size=1500)
    statistic, pvalue = ks_two_sample(baseline, shifted)
    assert statistic > 0.2
    assert pvalue < 0.01


def test_ks_is_small_for_matching_samples() -> None:
    rng = np.random.default_rng(5)
    baseline = rng.normal(10.0, 2.0, size=1800)
    current = rng.normal(10.0, 2.0, size=1800)
    statistic, pvalue = ks_two_sample(baseline, current)
    assert statistic < 0.08
    assert pvalue > 0.01


def test_classify_drift_thresholds() -> None:
    assert classify_drift(0.04, 0.03, 0.40) == "stable"
    assert classify_drift(0.12, 0.04, 0.40) == "warning"
    assert classify_drift(0.30, 0.05, 0.40) == "critical"
    assert classify_drift(0.04, 0.22, 0.001) == "critical"


def test_evaluate_feature_returns_summary_statistics() -> None:
    rng = np.random.default_rng(9)
    baseline = rng.normal(5.0, 1.0, size=800)
    current = rng.normal(6.2, 1.3, size=800)
    result = evaluate_feature("transaction_amount", baseline, current)
    assert result.feature_name == "transaction_amount"
    assert result.psi > 0.1
    assert result.current_mean > result.baseline_mean
    assert result.status in {"warning", "critical"}


def test_evaluate_batch_rolls_up_worst_status() -> None:
    rng = np.random.default_rng(13)
    baseline = {
        "stable_feature": rng.normal(0.0, 1.0, size=1200),
        "shifted_feature": rng.normal(0.0, 1.0, size=1200),
    }
    current = {
        "stable_feature": rng.normal(0.0, 1.0, size=1200),
        "shifted_feature": rng.normal(1.8, 1.0, size=1200),
    }
    result = evaluate_batch(baseline, current)
    assert result.overall_status == "critical"
    assert result.drifted_feature_count >= 1
    assert result.max_psi > 0.25


def test_generated_severe_batch_drifts_from_baseline() -> None:
    baseline = generate_baseline_sample(sample_size=2000, seed=42)
    current = generate_current_sample(sample_size=2000, intensity="severe", seed=99)
    result = evaluate_batch(baseline, current)
    assert result.overall_status in {"warning", "critical"}
    assert result.max_psi > 0.1


def test_psi_rejects_empty_arrays() -> None:
    with pytest.raises(ValueError):
        population_stability_index([], [1.0, 2.0])
