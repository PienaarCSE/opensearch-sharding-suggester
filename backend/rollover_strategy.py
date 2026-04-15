"""Rollover strategy evaluator for OpenSearch sharding recommendations.

Evaluates both size-based and age-based rollover strategies and recommends
the one producing the best shard distribution (closest to 30 GB shard size
with even distribution across data nodes).

Requirements: 14.1, 14.2, 14.3, 14.4
"""

from backend.engine import compute_primary_shards, is_opensearch_optimized
from backend.models import RecommendationRequest, RolloverStrategySuggestion


def _score(shard_size: float, shard_count: int = 0, num_nodes: int = 0) -> float:
    """Score a shard configuration: lower is better.

    Primary factor: distance from 30 GB target.
    Penalty: +100 if outside 10-50 GB range.
    Tiebreaker: slight preference for fewer shards (less cluster overhead).
    """
    score = abs(shard_size - 30.0)
    if shard_size < 10.0 or shard_size > 50.0:
        score += 100.0
    # Tiebreaker: prefer fewer shards when shard sizes are similar.
    # Each extra multiple of num_nodes adds 3.0 to the score, strongly
    # preferring 1× node count (e.g., 20 shards on 20 nodes) over 2×
    # (40 shards). This is especially important for OR instances where
    # 1 primary per node is the most efficient configuration.
    if num_nodes > 0 and shard_count > num_nodes:
        extra_multiples = (shard_count // num_nodes) - 1
        score += extra_multiples * 3.0
    return score


def _evaluate_size_based(
    num_data_nodes: int,
) -> tuple[float, int, float, float]:
    """Evaluate size-based rollover strategy.

    Iterate candidate shard counts (multiples of num_data_nodes).
    For each shard count, the target shard size of 30 GB gives
    threshold = shard_count * 30. The resulting shard size is
    threshold / shard_count = 30 GB exactly for that target.

    But we also scan target sizes in the 10-50 GB range to find
    the best threshold. For each candidate shard count and target
    shard size, threshold = shard_count * target_shard_size, and
    resulting shard size = threshold / shard_count = target_shard_size.

    The best candidate is the one with shard size closest to 30 GB.

    Returns: (threshold_gb, shard_count, shard_size, score)
    """
    best_threshold = 0.0
    best_shard_count = num_data_nodes
    best_shard_size = 30.0
    best_score = float("inf")

    # Iterate multiples of num_data_nodes as candidate shard counts
    # Reasonable upper bound: up to 100x nodes
    max_multiplier = 100
    for multiplier in range(1, max_multiplier + 1):
        shard_count = multiplier * num_data_nodes

        # Scan target shard sizes in 10-50 GB range
        # The threshold = shard_count * target_shard_size
        # The resulting shard_size = threshold / shard_count = target_shard_size
        # So we just need to find the target_shard_size closest to 30 GB
        # which is simply 30 GB itself (always in range).
        # But to be thorough, we pick 30 GB as the target.
        target_shard_size = 30.0
        threshold = shard_count * target_shard_size
        shard_size = threshold / shard_count  # = 30.0

        score = _score(shard_size, shard_count, num_data_nodes)
        if score < best_score:
            best_score = score
            best_threshold = threshold
            best_shard_count = shard_count
            best_shard_size = shard_size

    return (best_threshold, best_shard_count, best_shard_size, best_score)


def _evaluate_age_based(
    data_size_gb: float,
    retention_period_days: int,
    num_data_nodes: int,
    is_or_instance: bool = False,
    replicas: int = 1,
) -> tuple[int, int, float, float]:
    """Evaluate age-based rollover strategy.

    Iterate candidate rollover ages (1 day to retention_period_days).
    For each age, compute per_index_size = data_size_gb / (retention_period_days / age),
    then compute shard count as nearest multiple of num_data_nodes.
    Pick the age whose resulting shard size is closest to 30 GB.

    Returns: (age_days, shard_count, shard_size, score)
    """
    best_age = 1
    best_shard_count = num_data_nodes
    best_shard_size = 0.0
    best_score = float("inf")

    for age in range(1, retention_period_days + 1):
        num_periods = retention_period_days / age
        per_index_size = data_size_gb / num_periods

        shard_count = compute_primary_shards(
            per_index_size, num_data_nodes,
            is_or_instance=is_or_instance, replicas=replicas,
        )
        shard_size = per_index_size / shard_count if shard_count > 0 else 0.0

        score = _score(shard_size, shard_count, num_data_nodes)
        if score < best_score:
            best_score = score
            best_age = age
            best_shard_count = shard_count
            best_shard_size = shard_size

    return (best_age, best_shard_count, best_shard_size, best_score)


def evaluate_rollover_strategy(
    request: RecommendationRequest,
) -> RolloverStrategySuggestion:
    """Evaluate both rollover strategies and return the best one.

    Always runs regardless of whether the user has configured rollover.
    Compares size-based and age-based strategies, selecting the one
    with the lowest score (closest to 30 GB shard size, penalizing
    sizes outside 10-50 GB range).
    """
    num_nodes = request.num_data_nodes

    # Evaluate size-based strategy
    size_threshold, size_shards, size_shard_size, size_score = _evaluate_size_based(
        num_nodes
    )

    is_or = is_opensearch_optimized(request.instance_type)
    expected_replicas = 2 if request.workload_profile == "read-heavy" else 1

    # Evaluate age-based strategy
    age_days, age_shards, age_shard_size, age_score = _evaluate_age_based(
        request.data_size_gb, request.retention_period_days, num_nodes,
        is_or_instance=is_or, replicas=expected_replicas,
    )

    # Prefer age-based rollover — it's simpler to reason about operationally.
    # Only fall back to size-based if age-based produces shards outside 10-50 GB,
    # or if size-based produces significantly fewer shards (better distribution).
    age_within_range = 10.0 <= age_shard_size <= 50.0
    size_within_range = 10.0 <= size_shard_size <= 50.0

    # If size-based produces fewer shards while both are in range, prefer size-based
    # (fewer shards = simpler cluster, less overhead)
    size_much_fewer_shards = (
        size_within_range and age_within_range
        and size_shards < age_shards * 0.5  # size-based uses less than half the shards
    )

    use_age = (age_within_range and not size_much_fewer_shards) or (not size_within_range and age_score <= size_score)

    if use_age:
        shards_per_node = age_shards // num_nodes
        explanation = (
            f"Age-based rollover at {age_days} day{'s' if age_days != 1 else ''} produces "
            f"{age_shards} primary shards evenly distributed across your "
            f"{num_nodes} nodes with {round(age_shard_size, 1)} GB shard size. "
            f"Time-based rollover is preferred for predictable index lifecycle management."
        )
        return RolloverStrategySuggestion(
            strategy_type="age",
            threshold_value=float(age_days),
            threshold_unit="days",
            resulting_primary_shards=age_shards,
            resulting_shard_size_gb=round(age_shard_size, 2),
            explanation=explanation,
        )
    else:
        shards_per_node = size_shards // num_nodes
        explanation = (
            f"Size-based rollover at {round(size_threshold, 1)} GB produces "
            f"{size_shards} primary shards evenly distributed across your "
            f"{num_nodes} nodes with {round(size_shard_size, 1)} GB shard size. "
            f"Size-based is recommended here because age-based rollover would produce "
            f"shards of {round(age_shard_size, 1)} GB, which falls outside the 10–50 GB best practice range."
        )
        return RolloverStrategySuggestion(
            strategy_type="size",
            threshold_value=round(size_threshold, 1),
            threshold_unit="GB",
            resulting_primary_shards=size_shards,
            resulting_shard_size_gb=round(size_shard_size, 2),
            explanation=explanation,
        )
