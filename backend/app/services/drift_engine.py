"""Statistical drift engine computing PSI and two-sample Kolmogorov-Smirnov scores."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import stats

from app.config import settings


EPSILON = 1e-6


@dataclass(frozen=True)
class FeatureDriftResult:
    """Drift statistics for a single numeric feature or prediction score."""

    feature_name: str
    feature_kind: str
    psi: float
    ks_statistic: float
    ks_pvalue: float
    status: str
    baseline_mean: float
    current_mean: float
    baseline_std: float
    current_std: float


@dataclass(frozen=True)
class BatchDriftResult:
    """Aggregated drift outcome for a monitoring batch."""

    features: list[FeatureDriftResult]
    overall_status: str
    max_psi: float
    max_ks: float
    drifted_feature_count: int


def _as_array(values: np.ndarray | list[float]) -> np.ndarray:
    array = np.asarray(values, dtype=float)
    if array.ndim != 1:
        raise ValueError("Drift inputs must be one-dimensional numeric arrays.")
    if array.size == 0:
        raise ValueError("Drift inputs must contain at least one observation.")
    if not np.isfinite(array).all():
        raise ValueError("Drift inputs must be finite numeric values.")
    return array


def population_stability_index(
    baseline: np.ndarray | list[float],
    current: np.ndarray | list[float],
    bins: int = 10,
) -> float:
    """Compute PSI using quantile bins derived from the baseline distribution.

    PSI = sum((actual_pct - expected_pct) * ln(actual_pct / expected_pct))
    Empty bins are floored with a small epsilon so the logarithm remains defined.
    """
    expected = _as_array(baseline)
    actual = _as_array(current)
    if bins < 2:
        raise ValueError("PSI requires at least two bins.")

    quantiles = np.linspace(0.0, 1.0, bins + 1)
    edges = np.unique(np.quantile(expected, quantiles))
    if edges.size < 2:
        # Degenerate baseline: treat any shift in the current mean as drift.
        return 0.0 if np.isclose(expected.mean(), actual.mean()) else 1.0

    edges[0] = -np.inf
    edges[-1] = np.inf

    expected_counts, _ = np.histogram(expected, bins=edges)
    actual_counts, _ = np.histogram(actual, bins=edges)

    expected_pct = expected_counts / expected_counts.sum()
    actual_pct = actual_counts / actual_counts.sum()
    expected_pct = np.clip(expected_pct, EPSILON, None)
    actual_pct = np.clip(actual_pct, EPSILON, None)
    expected_pct = expected_pct / expected_pct.sum()
    actual_pct = actual_pct / actual_pct.sum()

    psi = np.sum((actual_pct - expected_pct) * np.log(actual_pct / expected_pct))
    return float(max(psi, 0.0))


def ks_two_sample(
    baseline: np.ndarray | list[float],
    current: np.ndarray | list[float],
) -> tuple[float, float]:
    """Return the two-sample KS statistic and p-value."""
    expected = _as_array(baseline)
    actual = _as_array(current)
    result = stats.ks_2samp(expected, actual, alternative="two-sided", method="auto")
    return float(result.statistic), float(result.pvalue)


def classify_drift(psi: float, ks_statistic: float, ks_pvalue: float) -> str:
    """Map PSI and KS scores onto stable / warning / critical."""
    psi_critical = psi >= settings.drift_psi_critical
    ks_critical = ks_statistic >= settings.drift_ks_critical and ks_pvalue < settings.drift_ks_pvalue_alpha
    if psi_critical or ks_critical:
        return "critical"

    psi_warning = psi >= settings.drift_psi_warning
    ks_warning = ks_statistic >= settings.drift_ks_warning and ks_pvalue < settings.drift_ks_pvalue_alpha
    if psi_warning or ks_warning:
        return "warning"
    return "stable"


def evaluate_feature(
    feature_name: str,
    baseline: np.ndarray | list[float],
    current: np.ndarray | list[float],
    feature_kind: str = "feature",
    bins: int = 10,
) -> FeatureDriftResult:
    """Compute PSI, KS, and summary statistics for one feature."""
    expected = _as_array(baseline)
    actual = _as_array(current)
    psi = population_stability_index(expected, actual, bins=bins)
    ks_statistic, ks_pvalue = ks_two_sample(expected, actual)
    status = classify_drift(psi, ks_statistic, ks_pvalue)
    return FeatureDriftResult(
        feature_name=feature_name,
        feature_kind=feature_kind,
        psi=round(psi, 6),
        ks_statistic=round(ks_statistic, 6),
        ks_pvalue=round(ks_pvalue, 8),
        status=status,
        baseline_mean=round(float(expected.mean()), 6),
        current_mean=round(float(actual.mean()), 6),
        baseline_std=round(float(expected.std(ddof=1) if expected.size > 1 else 0.0), 6),
        current_std=round(float(actual.std(ddof=1) if actual.size > 1 else 0.0), 6),
    )


def evaluate_batch(
    baseline_features: dict[str, np.ndarray | list[float]],
    current_features: dict[str, np.ndarray | list[float]],
    feature_kinds: dict[str, str] | None = None,
    bins: int = 10,
) -> BatchDriftResult:
    """Evaluate drift for every shared feature and roll up a batch status."""
    kinds = feature_kinds or {}
    missing = set(baseline_features) - set(current_features)
    if missing:
        raise ValueError(f"Current batch is missing features: {sorted(missing)}")

    results = [
        evaluate_feature(
            feature_name=name,
            baseline=baseline_features[name],
            current=current_features[name],
            feature_kind=kinds.get(name, "feature"),
            bins=bins,
        )
        for name in baseline_features
    ]
    results.sort(key=lambda item: item.psi, reverse=True)

    statuses = {item.status for item in results}
    if "critical" in statuses:
        overall = "critical"
    elif "warning" in statuses:
        overall = "warning"
    else:
        overall = "stable"

    drifted = sum(1 for item in results if item.status != "stable")
    return BatchDriftResult(
        features=results,
        overall_status=overall,
        max_psi=max((item.psi for item in results), default=0.0),
        max_ks=max((item.ks_statistic for item in results), default=0.0),
        drifted_feature_count=drifted,
    )


FEATURE_KINDS = {
    "transaction_amount": "feature",
    "merchant_risk_score": "feature",
    "hour_of_day": "feature",
    "device_trust": "feature",
    "velocity_1h": "feature",
    "account_age_days": "feature",
    "prediction_score": "prediction",
}


def generate_baseline_sample(sample_size: int = 4000, seed: int = 42) -> dict[str, np.ndarray]:
    """Generate a realistic fraud-scoring baseline distribution."""
    rng = np.random.default_rng(seed)
    transaction_amount = rng.lognormal(mean=3.4, sigma=0.55, size=sample_size)
    merchant_risk_score = np.clip(rng.beta(2.2, 5.5, size=sample_size), 0.0, 1.0)
    hour_of_day = rng.integers(0, 24, size=sample_size).astype(float)
    device_trust = np.clip(rng.normal(0.78, 0.12, size=sample_size), 0.0, 1.0)
    velocity_1h = rng.poisson(lam=1.6, size=sample_size).astype(float)
    account_age_days = rng.gamma(shape=4.0, scale=90.0, size=sample_size)
    logits = (
        -2.4
        + 0.012 * transaction_amount
        + 2.1 * merchant_risk_score
        - 1.4 * device_trust
        + 0.18 * velocity_1h
        - 0.0008 * account_age_days
    )
    prediction_score = 1.0 / (1.0 + np.exp(-logits))
    return {
        "transaction_amount": transaction_amount,
        "merchant_risk_score": merchant_risk_score,
        "hour_of_day": hour_of_day,
        "device_trust": device_trust,
        "velocity_1h": velocity_1h,
        "account_age_days": account_age_days,
        "prediction_score": prediction_score,
    }


def generate_current_sample(
    sample_size: int = 2500,
    intensity: str = "moderate",
    seed: int | None = None,
) -> dict[str, np.ndarray]:
    """Generate a live scoring batch with configurable distribution shift."""
    rng = np.random.default_rng(seed)
    shifts = {
        "mild": {
            "amount_mean": 3.43,
            "amount_sigma": 0.56,
            "risk_a": 2.25,
            "risk_b": 5.4,
            "trust_mean": 0.77,
            "velocity_lam": 1.7,
            "age_scale": 88.0,
        },
        "moderate": {
            "amount_mean": 3.50,
            "amount_sigma": 0.58,
            "risk_a": 2.40,
            "risk_b": 5.15,
            "trust_mean": 0.75,
            "velocity_lam": 1.95,
            "age_scale": 84.0,
        },
        "severe": {
            "amount_mean": 3.68,
            "amount_sigma": 0.66,
            "risk_a": 2.95,
            "risk_b": 4.35,
            "trust_mean": 0.68,
            "velocity_lam": 2.6,
            "age_scale": 70.0,
        },
    }
    if intensity not in shifts:
        raise ValueError(f"Unknown drift intensity: {intensity}")
    cfg = shifts[intensity]

    transaction_amount = rng.lognormal(mean=cfg["amount_mean"], sigma=cfg["amount_sigma"], size=sample_size)
    merchant_risk_score = np.clip(rng.beta(cfg["risk_a"], cfg["risk_b"], size=sample_size), 0.0, 1.0)
    hour_weights = np.ones(24)
    if intensity == "moderate":
        hour_weights = np.array(
            [0.035, 0.03, 0.03, 0.03, 0.035, 0.035, 0.04, 0.045, 0.045, 0.045, 0.045, 0.045,
             0.045, 0.045, 0.045, 0.045, 0.045, 0.05, 0.05, 0.05, 0.045, 0.04, 0.035, 0.035]
        )
    elif intensity == "severe":
        hour_weights = np.array(
            [0.05, 0.05, 0.05, 0.045, 0.04, 0.035, 0.035, 0.035, 0.035, 0.035, 0.035, 0.035,
             0.035, 0.035, 0.04, 0.04, 0.045, 0.05, 0.055, 0.055, 0.05, 0.045, 0.045, 0.05]
        )
    hour_weights = hour_weights / hour_weights.sum()
    hour_of_day = rng.choice(np.arange(24), size=sample_size, p=hour_weights).astype(float)
    device_trust = np.clip(rng.normal(cfg["trust_mean"], 0.14, size=sample_size), 0.0, 1.0)
    velocity_1h = rng.poisson(lam=cfg["velocity_lam"], size=sample_size).astype(float)
    account_age_days = rng.gamma(shape=3.4, scale=cfg["age_scale"], size=sample_size)
    logits = (
        -2.4
        + 0.012 * transaction_amount
        + 2.1 * merchant_risk_score
        - 1.4 * device_trust
        + 0.18 * velocity_1h
        - 0.0008 * account_age_days
    )
    prediction_score = 1.0 / (1.0 + np.exp(-logits))
    return {
        "transaction_amount": transaction_amount,
        "merchant_risk_score": merchant_risk_score,
        "hour_of_day": hour_of_day,
        "device_trust": device_trust,
        "velocity_1h": velocity_1h,
        "account_age_days": account_age_days,
        "prediction_score": prediction_score,
    }
