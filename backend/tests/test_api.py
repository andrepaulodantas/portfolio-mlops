"""API tests for registry, experiments, and drift workflows."""

from fastapi.testclient import TestClient


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "PulseML"


def test_overview_is_seeded(client: TestClient) -> None:
    response = client.get("/api/overview")
    assert response.status_code == 200
    payload = response.json()
    assert payload["registered_models"] == 3
    assert payload["production_models"] == 3
    assert payload["experiment_count"] == 3
    assert payload["run_count"] >= 16
    assert payload["latest_drift_status"] in {"stable", "warning", "critical"}


def test_list_models_includes_lifecycle_stages(client: TestClient) -> None:
    response = client.get("/api/models")
    assert response.status_code == 200
    models = response.json()
    names = {model["name"] for model in models}
    assert names == {"fraud-detector", "churn-predictor", "credit-risk-scorer"}
    fraud = next(model for model in models if model["name"] == "fraud-detector")
    stages = {version["stage"] for version in fraud["versions"]}
    assert stages == {"Staging", "Production", "Archived"}
    assert fraud["production_version"] == 4
    assert fraud["staging_version"] == 3


def test_promote_staging_version_to_production(client: TestClient) -> None:
    models = client.get("/api/models").json()
    fraud = next(model for model in models if model["name"] == "fraud-detector")
    staging = next(version for version in fraud["versions"] if version["stage"] == "Staging")
    production = next(version for version in fraud["versions"] if version["stage"] == "Production")

    response = client.post(
        f"/api/models/{fraud['id']}/versions/{staging['id']}/promote",
        json={"target_stage": "Production"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["current_stage"] == "Production"
    assert production["id"] in payload["archived_version_ids"]

    refreshed = client.get(f"/api/models/{fraud['id']}").json()
    stages = {version["version"]: version["stage"] for version in refreshed["versions"]}
    assert stages[staging["version"]] == "Production"
    assert stages[production["version"]] == "Archived"


def test_rollback_restores_previous_production_version(client: TestClient) -> None:
    models = client.get("/api/models").json()
    fraud = next(model for model in models if model["name"] == "fraud-detector")
    staging = next(version for version in fraud["versions"] if version["stage"] == "Staging")
    client.post(
        f"/api/models/{fraud['id']}/versions/{staging['id']}/promote",
        json={"target_stage": "Production"},
    )

    response = client.post(f"/api/models/{fraud['id']}/rollback")
    assert response.status_code == 200
    payload = response.json()
    assert payload["current_stage"] == "Production"
    assert payload["version"] == 4


def test_promote_unknown_version_returns_404(client: TestClient) -> None:
    response = client.post(
        "/api/models/1/versions/9999/promote",
        json={"target_stage": "Production"},
    )
    assert response.status_code == 404


def test_list_experiments_and_compare_runs(client: TestClient) -> None:
    experiments = client.get("/api/experiments").json()
    assert len(experiments) == 3
    fraud_exp = next(item for item in experiments if item["name"] == "fraud-detector-hpo")
    assert fraud_exp["run_count"] == 6
    run_ids = [run["id"] for run in fraud_exp["runs"][:3]]

    compare = client.post("/api/experiments/compare", json={"run_ids": run_ids})
    assert compare.status_code == 200
    payload = compare.json()
    assert len(payload["runs"]) == 3
    assert "roc_auc" in payload["metric_series"]
    assert "learning_rate" in payload["hyperparameter_keys"]


def test_compare_requires_two_runs(client: TestClient) -> None:
    response = client.post("/api/experiments/compare", json={"run_ids": [1]})
    assert response.status_code == 422


def test_latest_drift_contains_psi_and_ks(client: TestClient) -> None:
    response = client.get("/api/drift/latest")
    assert response.status_code == 200
    payload = response.json()
    assert payload["model_name"] == "fraud-detector"
    assert payload["metrics"]
    metric = payload["metrics"][0]
    assert "psi" in metric
    assert "ks_statistic" in metric
    assert "ks_pvalue" in metric
    feature_names = {item["feature_name"] for item in payload["metrics"]}
    assert "prediction_score" in feature_names
    assert "transaction_amount" in feature_names


def test_drift_history_is_ordered(client: TestClient) -> None:
    response = client.get("/api/drift/history")
    assert response.status_code == 200
    history = response.json()
    assert len(history) >= 7
    timestamps = [item["created_at"] for item in history]
    assert timestamps == sorted(timestamps)


def test_simulate_drift_creates_new_batch(client: TestClient) -> None:
    before = client.get("/api/drift/history").json()
    response = client.post(
        "/api/drift/simulate",
        json={"intensity": "severe", "sample_size": 1200},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["sample_size"] == 1200
    assert payload["overall_status"] in {"warning", "critical"}
    assert payload["metrics"]
    after = client.get("/api/drift/history").json()
    assert len(after) == len(before) + 1
    latest = client.get("/api/drift/latest").json()
    assert latest["id"] == payload["id"]
