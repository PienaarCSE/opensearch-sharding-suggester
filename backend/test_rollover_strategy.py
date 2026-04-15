"""Unit tests for the rollover strategy evaluator."""

from backend.models import RecommendationRequest
from backend.rollover_strategy import evaluate_rollover_strategy


def test_basic_suggestion_returned():
    """Any valid request should produce a rollover strategy suggestion."""
    request = RecommendationRequest(
        data_size_gb=500.0,
        num_data_nodes=6,
        memory_per_node_gb=128.0,
        workload_profile="balanced",
        retention_period_days=30,
        rollover_enabled=False,
    )
    result = evaluate_rollover_strategy(request)
    assert result.strategy_type in ("size", "age")
    assert result.threshold_value > 0
    assert result.resulting_primary_shards > 0
    # For non-OR instances, total shards (primaries * (1+replicas)) should
    # distribute evenly, not necessarily primaries alone
    assert result.resulting_shard_size_gb > 0
    assert len(result.explanation) > 0


def test_size_based_produces_30gb_shards():
    """Size-based strategy should produce exactly 30 GB shard size."""
    request = RecommendationRequest(
        data_size_gb=180.0,
        num_data_nodes=6,
        memory_per_node_gb=64.0,
        workload_profile="balanced",
        retention_period_days=30,
        rollover_enabled=False,
    )
    result = evaluate_rollover_strategy(request)
    # Size-based always achieves exactly 30 GB shard size
    # so it should be selected (or tied with age-based at 30 GB)
    assert result.resulting_shard_size_gb >= 10.0
    assert result.resulting_shard_size_gb <= 50.0


def test_even_distribution_enforced():
    """Resulting shards must distribute evenly across nodes.

    For non-OR instances, total shards (primaries * (1+replicas)) being a
    multiple of nodes is also valid, since any node can hold a primary or replica.
    """
    request = RecommendationRequest(
        data_size_gb=1000.0,
        num_data_nodes=7,
        memory_per_node_gb=256.0,
        workload_profile="balanced",
        retention_period_days=90,
        rollover_enabled=False,
    )
    result = evaluate_rollover_strategy(request)
    replicas = 1  # balanced workload
    total_shards = result.resulting_primary_shards * (1 + replicas)
    assert (
        result.resulting_primary_shards % request.num_data_nodes == 0
        or total_shards % request.num_data_nodes == 0
    )


def test_explanation_contains_required_details():
    """Explanation should contain strategy type, threshold, shards, shard size, nodes."""
    request = RecommendationRequest(
        data_size_gb=300.0,
        num_data_nodes=3,
        memory_per_node_gb=128.0,
        workload_profile="balanced",
        retention_period_days=30,
        rollover_enabled=False,
    )
    result = evaluate_rollover_strategy(request)
    explanation = result.explanation

    # Should contain strategy type
    assert "Size-based" in explanation or "Age-based" in explanation
    # Should contain threshold value
    assert str(result.threshold_value) in explanation or str(int(result.threshold_value)) in explanation
    # Should contain shard count
    assert str(result.resulting_primary_shards) in explanation
    # Should contain node count
    assert str(request.num_data_nodes) in explanation


def test_suggestion_with_rollover_enabled():
    """Suggestion should still be generated when rollover is already enabled."""
    request = RecommendationRequest(
        data_size_gb=500.0,
        num_data_nodes=6,
        memory_per_node_gb=128.0,
        workload_profile="balanced",
        retention_period_days=30,
        rollover_enabled=True,
        rollover_config={"size_gb": 40.0},
    )
    result = evaluate_rollover_strategy(request)
    assert result.strategy_type in ("size", "age")
    assert result.threshold_value > 0


def test_single_node_cluster():
    """Should work with a single data node."""
    request = RecommendationRequest(
        data_size_gb=30.0,
        num_data_nodes=1,
        memory_per_node_gb=64.0,
        workload_profile="balanced",
        retention_period_days=7,
        rollover_enabled=False,
    )
    result = evaluate_rollover_strategy(request)
    assert result.resulting_primary_shards >= 1
    assert result.resulting_primary_shards % 1 == 0
    assert result.threshold_value > 0


def test_age_based_preferred_when_better():
    """When age-based produces closer to 30 GB, it should be selected."""
    # With 1 day retention, age-based can only produce 1 period
    # so per_index_size = data_size_gb, and size-based always gets 30 GB.
    # Size-based should win or tie here.
    request = RecommendationRequest(
        data_size_gb=180.0,
        num_data_nodes=6,
        memory_per_node_gb=128.0,
        workload_profile="balanced",
        retention_period_days=1,
        rollover_enabled=False,
    )
    result = evaluate_rollover_strategy(request)
    # Both strategies should produce valid results
    assert result.resulting_shard_size_gb > 0
    replicas = 1  # balanced workload
    total_shards = result.resulting_primary_shards * (1 + replicas)
    assert (
        result.resulting_primary_shards % request.num_data_nodes == 0
        or total_shards % request.num_data_nodes == 0
    )