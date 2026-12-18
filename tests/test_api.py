import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import app


client = TestClient(app)


def test_config_exposes_both_deployments():
    response = client.get("/api/config")
    assert response.status_code == 200
    assert response.json()["base_model"] == "gpt-4-1-mini-base"
    assert response.json()["fine_tuned_model"] == "bfsi-disputes-ft"


def test_metrics_expose_fair_comparison():
    response = client.get("/api/metrics")
    assert response.status_code == 200
    metrics = response.json()
    assert metrics["base"]["cases"] == metrics["fine_tuned"]["cases"] == 18
    assert metrics["base"]["pass_rate"] == 0.8888888888888888
    assert metrics["fine_tuned"]["pass_rate"] == 1.0


def test_project_endpoint_is_required_for_model_calls():
    with pytest.raises(RuntimeError, match="AZURE_AI_PROJECT_ENDPOINT is required"):
        Settings(project_endpoint="").require_project_endpoint()
