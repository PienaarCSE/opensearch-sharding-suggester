"""Unit tests for calculate_recommendation (engine.py) and POST /api/recommend (main.py)."""

from fastapi.testclient import TestClient

from backend.engine import calculate_recommendation
from backend.models import RecommendationRequest, RolloverConfig


def _make_request(**overrides) -> RecommendationRequest:
    defaults = dict(
        data_size_gb=500.0,
        num_data_nodes=6,
        memory_per_node_gb=128.0,
        workload_profile="balanced",
        retention_period_days=30,
        rollover_enabled=False,
        rollover_config=None,
    )
    defaults.update(overrides)
    return RecommendationRequest(**defaults)


# ── calculate_recommendation tests ───────────────────────────────────


class TestCalculateRecommendation:
    def test_returns_all_fields(self):
        req = _make_request()
        resp = calculate_recommendation(req)
        assert resp.primary_shards > 0
        assert resp.replicas >= 0
        assert resp.projected_shard_size_gb > 0
        assert isinstance(resp.warnings, list)
        assert isinstance(resp.hardware_suggestions, list)
        assert resp.rollover_strategy_suggestion is not None

    def test_even_distribution(self):
        req = _make_request(num_data_nodes=7)
        resp = calculate_recommendation(req)
        assert resp.primary_shards % 7 == 0

    def test_rollover_enabled(self):
        req = _make_request(
            rollover_enabled=True,
            rollover_config=RolloverConfig(size_gb=40.0),
        )
        resp = calculate_recommendation(req)
        assert resp.primary_shards > 0
        assert resp.rollover_strategy_suggestion.strategy_type in ("size", "age")

    def test_read_heavy_replicas(self):
        req = _make_request(workload_profile="read-heavy")
        resp = calculate_recommendation(req)
        assert resp.replicas >= 1

    def test_write_heavy_replicas(self):
        req = _make_request(workload_profile="write-heavy", num_data_nodes=5)
        resp = calculate_recommendation(req)
        assert resp.replicas >= 0

    def test_warnings_generated_when_applicable(self):
        req = _make_request(data_size_gb=1000.0, num_data_nodes=2, memory_per_node_gb=10.0)
        resp = calculate_recommendation(req)
        assert any("Data-to-memory ratio" in w for w in resp.warnings)

    def test_rollover_strategy_always_present(self):
        req = _make_request(rollover_enabled=False)
        resp = calculate_recommendation(req)
        assert resp.rollover_strategy_suggestion is not None
        assert resp.rollover_strategy_suggestion.threshold_value > 0


# ── POST /api/recommend endpoint tests ───────────────────────────────


class TestRecommendEndpoint:
    def setup_method(self):
        from backend.main import app
        self.client = TestClient(app)

    def test_valid_request_returns_200(self):
        payload = {
            "data_size_gb": 500.0,
            "num_data_nodes": 6,
            "memory_per_node_gb": 128.0,
            "workload_profile": "balanced",
            "retention_period_days": 30,
            "rollover_enabled": False,
        }
        resp = self.client.post("/api/recommend", json=payload)
        assert resp.status_code == 200
        body = resp.json()
        assert "primary_shards" in body
        assert "replicas" in body
        assert "projected_shard_size_gb" in body
        assert "warnings" in body
        assert "hardware_suggestions" in body
        assert "rollover_strategy_suggestion" in body

    def test_invalid_request_returns_422(self):
        payload = {"data_size_gb": -1, "num_data_nodes": 6}
        resp = self.client.post("/api/recommend", json=payload)
        assert resp.status_code == 422

    def test_missing_fields_returns_422(self):
        resp = self.client.post("/api/recommend", json={})
        assert resp.status_code == 422

    def test_rollover_enabled_without_config_returns_422(self):
        payload = {
            "data_size_gb": 500.0,
            "num_data_nodes": 6,
            "memory_per_node_gb": 128.0,
            "retention_period_days": 30,
            "rollover_enabled": True,
        }
        resp = self.client.post("/api/recommend", json=payload)
        assert resp.status_code == 422

    def test_response_types(self):
        payload = {
            "data_size_gb": 180.0,
            "num_data_nodes": 6,
            "memory_per_node_gb": 64.0,
            "retention_period_days": 30,
            "rollover_enabled": False,
        }
        resp = self.client.post("/api/recommend", json=payload)
        assert resp.status_code == 200
        body = resp.json()
        assert isinstance(body["primary_shards"], int)
        assert isinstance(body["replicas"], int)
        assert isinstance(body["projected_shard_size_gb"], float)
        assert isinstance(body["warnings"], list)
        assert isinstance(body["hardware_suggestions"], list)
        suggestion = body["rollover_strategy_suggestion"]
        assert suggestion["strategy_type"] in ("size", "age")
        assert suggestion["threshold_value"] > 0
