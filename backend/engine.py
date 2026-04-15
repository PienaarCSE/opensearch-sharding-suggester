"""Core calculation engine for OpenSearch sharding recommendations."""

import math

from backend.models import RecommendationRequest, RecommendationResponse


def is_opensearch_optimized(instance_type: str | None) -> bool:
    """Check if instance type is an OpenSearch Optimized family (OR1/OR2/OM2/OI2).

    These instances use segment replication where primaries build segments
    and replicate them directly to replicas. Having 1 primary per node
    ensures each node actively participates in indexing and segment
    replication rather than passively receiving pre-built segments.
    """
    if not instance_type:
        return False
    family = instance_type.split(".")[0].lower()
    return family in ("or1", "or2", "om2", "oi2")


def compute_jvm_heap_gb(memory_gb: float) -> float:
    """Compute JVM heap size for an OpenSearch node.

    OpenSearch best practice: set heap to half of instance memory,
    capped at 32 GB to stay within compressed ordinary object pointers
    (compressed oops) threshold for optimal GC performance.
    """
    return min(memory_gb / 2, 32.0)


def compute_per_index_data_size(request: RecommendationRequest) -> float:
    """Determine effective data size per index, accounting for rollover.

    - If rollover disabled: return data_size_gb
    - If rollover enabled: compute candidate from size_gb (direct) and
      age_days (data_size_gb / (retention_period_days / age_days)),
      return the minimum candidate.

    Requirements: 11.1, 11.2, 11.3
    """
    if not request.rollover_enabled or request.rollover_config is None:
        return request.data_size_gb

    candidates: list[float] = []

    if request.rollover_config.size_gb is not None:
        candidates.append(request.rollover_config.size_gb)

    if request.rollover_config.age_days is not None:
        num_periods = request.retention_period_days / request.rollover_config.age_days
        candidate = request.data_size_gb / num_periods
        candidates.append(candidate)

    # Model validator guarantees at least one threshold is set
    return min(candidates)


def compute_primary_shards(
    per_index_size: float,
    num_nodes: int,
    is_or_instance: bool = False,
    replicas: int = 1,
) -> int:
    """Calculate primary shard count for even distribution across nodes.

    - Target shard size: 30 GB (midpoint of 10-50 GB)
    - raw_shards = ceil(per_index_size / 30)

    For OR instances (segment replication): primaries MUST be a multiple of
    num_nodes so each node has equal primary shards.

    For non-OR instances: total_shards (primaries * (1 + replicas)) should be
    a multiple of num_nodes, since any node can hold a primary or replica.
    E.g., 20 primaries × 2 (1+1 replica) = 40 total shards across 40 nodes = 1 per node.

    In both cases, prefer the candidate closest to 30 GB shard size that
    stays within the 10-50 GB range.

    Requirements: 6.1, 6.2, 6.4
    """
    target_shard_size = 30.0
    raw_shards = math.ceil(per_index_size / target_shard_size)

    # Generate candidate shard counts for even distribution
    candidates: list[int] = []

    if is_or_instance:
        # OR instances: primaries must be a multiple of num_nodes
        _add_multiples_of(raw_shards, num_nodes, candidates)
    else:
        # Non-OR: primaries must be a multiple of num_nodes (best case)
        _add_multiples_of(raw_shards, num_nodes, candidates)
        # Also: total_shards = primaries * (1 + replicas) is a multiple of num_nodes
        # i.e., primaries is a multiple of num_nodes / gcd(num_nodes, 1+replicas)
        total_factor = 1 + replicas
        g = math.gcd(num_nodes, total_factor)
        step = num_nodes // g  # smallest primary increment for even total distribution
        if step != num_nodes:  # only if this gives us different candidates
            _add_multiples_of(raw_shards, step, candidates)

    # Deduplicate and filter to valid range
    seen: set[int] = set()
    best: int | None = None
    best_distance = float("inf")

    for c in candidates:
        if c in seen or c < 1:
            continue
        seen.add(c)
        shard_size = per_index_size / c
        if 10.0 <= shard_size <= 50.0:
            distance = abs(shard_size - target_shard_size)
            if distance < best_distance:
                best = c
                best_distance = distance

    if best is not None:
        return best

    # Fallback: nothing in range — pick the candidate closest to 30 GB
    # even if outside range (warnings will fire)
    fallback: int | None = None
    fallback_distance = float("inf")
    for c in seen:
        if c < 1:
            continue
        shard_size = per_index_size / c
        distance = abs(shard_size - target_shard_size)
        if distance < fallback_distance:
            fallback = c
            fallback_distance = distance

    return fallback if fallback is not None else num_nodes


def _add_multiples_of(raw_shards: int, step: int, out: list[int]) -> None:
    """Add rounded-up and rounded-down multiples of step around raw_shards."""
    rounded_up = math.ceil(raw_shards / step) * step
    rounded_down = (raw_shards // step) * step
    if rounded_up > 0:
        out.append(rounded_up)
    if rounded_down > 0:
        out.append(rounded_down)
    # Also include step itself as a minimum
    out.append(step)


def compute_primary_shards_best_effort(per_index_size: float, num_nodes: int) -> int:
    """Calculate primary shard count without requiring a multiple of num_nodes.

    Used for lower-priority (smaller) indices in multi-index scenarios where
    even distribution across all indices isn't achievable within the 10-50 GB
    shard size range. Picks the shard count closest to 30 GB per shard.

    Still prefers multiples of num_nodes when possible, but falls back to
    the raw shard count if rounding would push shard size outside 10-50 GB.
    """
    target_shard_size = 30.0

    raw_shards = max(1, math.ceil(per_index_size / target_shard_size))

    # Try the even-distribution path first
    rounded_up = math.ceil(raw_shards / num_nodes) * num_nodes
    shard_size_up = per_index_size / rounded_up if rounded_up > 0 else 0
    if 10.0 <= shard_size_up <= 50.0:
        return rounded_up

    rounded_down = (raw_shards // num_nodes) * num_nodes
    if rounded_down > 0:
        shard_size_down = per_index_size / rounded_down
        if 10.0 <= shard_size_down <= 50.0:
            return rounded_down

    # Even distribution not possible within best practices — use raw count
    return raw_shards


def compute_replicas(
    workload_profile: str, primary_shards: int, num_nodes: int
) -> int:
    """Determine replica count based on workload profile.

    - Balanced: 1 replica
    - Read-heavy: 2 replicas (more read throughput)
    - Write-heavy: 1 replica (minimum for durability)
    - Constrain: primary_shards * (1 + replicas) <= 1000 * num_nodes;
      reduce replicas if exceeded

    Requirements: 7.1, 7.2, 7.3, 7.4
    """
    if workload_profile == "read-heavy":
        replicas = 2
    elif workload_profile == "write-heavy":
        replicas = 1
    else:
        # balanced
        replicas = 1

    # Constrain by per-node shard limit
    max_total_shards = 1000 * num_nodes
    while replicas > 0 and primary_shards * (1 + replicas) > max_total_shards:
        replicas -= 1

    return replicas

def generate_warnings(
    request: RecommendationRequest,
    primary_shards: int,
    replicas: int,
    projected_shard_size: float,
) -> list[str]:
    """Produce warning messages for problematic configurations.

    Checks warning conditions:
    1. shard size < 10 GB
    2. shard size > 50 GB
    3. total shards per node > 1000
    4a. total on-disk data exceeds cluster storage (when storage_per_node_gb provided)
    4b. data-to-memory ratio > 3:1 (caching performance)
    5. rollover enabled AND rollover_config.size_gb > 50
    6. shards per node exceeds JVM heap capacity

    Requirements: 9.1, 9.2, 9.3, 9.4, 9.5
    """
    warnings: list[str] = []

    # Node/AZ distribution check
    if request.num_azs > 1 and request.num_data_nodes % request.num_azs != 0:
        warnings.append(
            f"Number of data nodes ({request.num_data_nodes}) is not evenly divisible by "
            f"the number of AZs ({request.num_azs}). For balanced fault tolerance, "
            f"node count should be a multiple of {request.num_azs} "
            f"(e.g., {request.num_azs * (request.num_data_nodes // request.num_azs)} or "
            f"{request.num_azs * (request.num_data_nodes // request.num_azs + 1)})."
        )

    # 9.1: Shard size below minimum
    if projected_shard_size < 10:
        warnings.append(
            "Shard size is below the recommended minimum of 10 GB. Consider fewer shards."
        )

    # 9.2: Shard size above maximum
    if projected_shard_size > 50:
        warnings.append(
            "Shard size exceeds the recommended maximum of 50 GB. Consider more shards."
        )

    # 9.3: Total shards per node exceeds 1000
    total_shards = primary_shards * (1 + replicas)
    shards_per_node = total_shards / request.num_data_nodes
    if shards_per_node > 1000:
        warnings.append(
            "Total shards per node exceeds 1000. This may degrade cluster performance."
        )

    # 9.4a: Storage capacity check (when user provides storage info)
    if request.storage_per_node_gb is not None:
        total_storage = request.num_data_nodes * request.storage_per_node_gb
        # Account for replicas: total on-disk data = data_size * (1 + replicas)
        total_on_disk = request.data_size_gb * (1 + replicas)
        if total_on_disk > total_storage:
            warnings.append(
                f"Total on-disk data ({total_on_disk:.0f} GB incl. replicas) exceeds "
                f"cluster storage capacity ({total_storage:.0f} GB). "
                f"Consider larger volumes or more nodes."
            )

    # 9.4b: Memory-to-data ratio warning (caching performance)
    total_memory = request.num_data_nodes * request.memory_per_node_gb
    data_to_memory_ratio = request.data_size_gb / total_memory if total_memory > 0 else float('inf')
    if data_to_memory_ratio > 3:
        warnings.append(
            f"Data-to-memory ratio is {data_to_memory_ratio:.1f}:1 "
            f"({request.data_size_gb:.0f} GB data vs {total_memory:.0f} GB total memory). "
            f"Ratios above 3:1 may degrade search and caching performance. "
            f"Consider larger instances or more nodes."
        )

    # 9.5: Rollover size threshold exceeds 50 GB
    if (
        request.rollover_enabled
        and request.rollover_config is not None
        and request.rollover_config.size_gb is not None
        and request.rollover_config.size_gb > 50
    ):
        warnings.append(
            "Rollover size threshold exceeds 50 GB, which may produce oversized shards."
        )

    # 9.6: Total shards per node may exceed JVM heap capacity
    # Rule of thumb: ~20 shards per GB of heap is a safe upper bound
    jvm_heap = compute_jvm_heap_gb(request.memory_per_node_gb)
    total_shards = primary_shards * (1 + replicas)
    shards_per_node_count = total_shards / request.num_data_nodes
    recommended_max_shards = jvm_heap * 20
    if shards_per_node_count > recommended_max_shards:
        warnings.append(
            f"Total shards per node ({int(shards_per_node_count)}) may exceed "
            f"JVM heap capacity ({jvm_heap:.0f} GB heap supports ~{int(recommended_max_shards)} shards). "
            f"Consider fewer shards or larger instances."
        )

    # 9.7: OpenSearch Optimized instance — check 1 primary per node
    if is_opensearch_optimized(request.instance_type):
        primaries_per_node = primary_shards / request.num_data_nodes
        if primaries_per_node < 1:
            warnings.append(
                f"OpenSearch Optimized instances ({request.instance_type}) perform best with "
                f"at least 1 primary shard per node. Currently {primary_shards} primaries across "
                f"{request.num_data_nodes} nodes ({primaries_per_node:.1f} per node). "
                f"Consider increasing primary shard count to at least {request.num_data_nodes}."
            )

    return warnings



def calculate_recommendation(
    request: RecommendationRequest,
) -> RecommendationResponse:
    """Orchestrate the full recommendation pipeline.

    Steps:
    1. compute_per_index_data_size
    2. compute_primary_shards
    3. compute_replicas
    4. compute projected shard size
    5. generate_warnings
    6. evaluate_hardware
    7. evaluate_rollover_strategy

    Requirements: 6.1, 6.2, 6.3, 6.4, 7.1, 10.2
    """
    # Lazy imports to avoid circular dependencies
    from backend.hardware import evaluate_hardware
    from backend.rollover_strategy import evaluate_rollover_strategy
    from backend.instance_types import evaluate_instance_suggestion
    from backend.models import InstanceSuggestion

    per_index_size = compute_per_index_data_size(request)

    # Pre-compute expected replicas based on workload profile
    # (before shard count is known — replica count is workload-driven)
    expected_replicas = 2 if request.workload_profile == "read-heavy" else 1

    primary_shards = compute_primary_shards(
        per_index_size, request.num_data_nodes,
        is_or_instance=is_opensearch_optimized(request.instance_type),
        replicas=expected_replicas,
    )
    replicas = compute_replicas(
        request.workload_profile, primary_shards, request.num_data_nodes
    )
    projected_shard_size = per_index_size / primary_shards if primary_shards > 0 else 0.0

    warnings = generate_warnings(request, primary_shards, replicas, projected_shard_size)
    hardware_suggestions = evaluate_hardware(request, per_index_size)

    # Determine the reason for hardware suggestions so the frontend
    # can show appropriate messaging
    hardware_suggestion_reason = None
    if hardware_suggestions:
        shard_size_in_range = 10 <= projected_shard_size <= 50
        if shard_size_in_range:
            hardware_suggestion_reason = "suboptimal"
        else:
            hardware_suggestion_reason = "out_of_range"

    rollover_strategy_suggestion = evaluate_rollover_strategy(request)
    instance_suggestions_raw = evaluate_instance_suggestion(
        request.instance_type, request.workload_profile
    )
    instance_suggestions = [
        InstanceSuggestion(
            suggestion_type=s["type"],
            suggested_family=s["suggested_family"],
            suggested_instance=s.get("suggested_instance"),
            reason=s["reason"],
        )
        for s in instance_suggestions_raw
    ]

    jvm_heap = compute_jvm_heap_gb(request.memory_per_node_gb)

    # Build human-readable explanation of the recommendation
    explanation_parts: list[str] = []

    total_shards = primary_shards * (1 + replicas)
    shards_per_node = primary_shards // request.num_data_nodes

    explanation_parts.append(
        f"With {request.data_size_gb:.0f} GB of data across {request.num_data_nodes} nodes, "
        f"we recommend {primary_shards} primary shards ({shards_per_node} per node) "
        f"targeting ~30 GB per shard. "
        f"Your projected shard size is {projected_shard_size:.1f} GB."
    )

    if request.workload_profile == "read-heavy":
        explanation_parts.append(
            f"{replicas} replicas for your read-heavy workload — "
            f"each replica serves as an additional copy that can handle search queries, "
            f"effectively tripling read throughput. "
            f"Total shards on cluster: {total_shards} ({primary_shards} primary + "
            f"{primary_shards * replicas} replica)."
        )
    elif request.workload_profile == "write-heavy":
        explanation_parts.append(
            f"{replicas} replica for your write-heavy workload — "
            f"this minimizes write amplification while still ensuring data durability "
            f"in case of node failure. "
            f"Total shards on cluster: {total_shards}."
        )
    else:
        explanation_parts.append(
            f"{replicas} replica provides a good balance between read performance "
            f"and write overhead for your balanced workload. "
            f"Total shards on cluster: {total_shards} ({primary_shards} primary + "
            f"{primary_shards * replicas} replica)."
        )

    nodes_per_az = request.num_data_nodes // request.num_azs
    explanation_parts.append(
        f"Nodes are evenly distributed: {nodes_per_az} per AZ across "
        f"{request.num_azs} AZ{'s' if request.num_azs > 1 else ''}."
    )

    explanation_parts.append(
        f"JVM heap is set to {jvm_heap:.1f} GB per node "
        f"(half of {request.memory_per_node_gb:.0f} GB memory, capped at 32 GB), "
        f"giving {jvm_heap * request.num_data_nodes:.1f} GB cluster-wide."
    )

    explanation = " ".join(explanation_parts)

    return RecommendationResponse(
        primary_shards=primary_shards,
        replicas=replicas,
        projected_shard_size_gb=round(projected_shard_size, 2),
        jvm_heap_per_node_gb=round(jvm_heap, 2),
        total_cluster_heap_gb=round(jvm_heap * request.num_data_nodes, 2),
        explanation=explanation,
        warnings=warnings,
        hardware_suggestions=hardware_suggestions,
        hardware_suggestion_reason=hardware_suggestion_reason,
        rollover_strategy_suggestion=rollover_strategy_suggestion,
        instance_suggestions=instance_suggestions,
    )


def calculate_multi_index_recommendation(
    request: "MultiIndexRequest",
) -> "MultiIndexResponse":
    """Calculate recommendations for multiple indices on a shared cluster.

    Returns per-index recommendations plus a cluster-wide summary with
    shard distribution across nodes.
    """
    from backend.models import (
        MultiIndexRequest,
        MultiIndexResponse,
        IndexRecommendation,
        ClusterSummary,
        RecommendationRequest,
        RolloverStrategySuggestion,
        InstanceSuggestion,
    )
    from backend.rollover_strategy import evaluate_rollover_strategy
    from backend.instance_types import evaluate_instance_suggestion

    cluster = request.cluster
    jvm_heap = compute_jvm_heap_gb(cluster.memory_per_node_gb)
    is_or = is_opensearch_optimized(cluster.instance_type)

    # Sort indices by effective data size (largest first) so the biggest
    # indices get priority for even shard distribution.  Smaller indices
    # fall back to best-effort when even distribution would violate the
    # 10-50 GB shard size range.
    sorted_indices = sorted(
        request.indices,
        key=lambda idx: idx.data_size_gb,
        reverse=True,
    )

    index_results: list[IndexRecommendation] = []
    total_primary_shards = 0
    total_shards = 0
    total_data_gb = 0.0

    for priority_rank, idx_config in enumerate(sorted_indices):
        # Build a single-index request to reuse existing logic
        single_request = RecommendationRequest(
            data_size_gb=idx_config.data_size_gb,
            num_data_nodes=cluster.num_data_nodes,
            memory_per_node_gb=cluster.memory_per_node_gb,
            instance_type=cluster.instance_type,
            storage_per_node_gb=cluster.storage_per_node_gb,
            num_azs=cluster.num_azs,
            workload_profile=cluster.workload_profile,
            retention_period_days=idx_config.retention_period_days,
            rollover_enabled=idx_config.rollover_enabled,
            rollover_config=idx_config.rollover_config,
        )

        expected_replicas = 2 if cluster.workload_profile == "read-heavy" else 1
        num_nodes = cluster.num_data_nodes

        # Compute daily ingest rate for rolling indices
        daily_ingest: float | None = None
        if idx_config.rollover_enabled and idx_config.retention_period_days > 0:
            daily_ingest = round(idx_config.data_size_gb / idx_config.retention_period_days, 2)

        # ── Rolling indices: shard strategy based purely on daily ingest ──
        if idx_config.rollover_enabled and daily_ingest is not None and daily_ingest > 0:
            from backend.rollover_strategy import _score
            import math as _math

            # Track best age-based and size-based candidates separately
            best_age_shards = 1
            best_age_days = 1
            best_age_per_index = daily_ingest
            best_age_shard_size = daily_ingest
            best_age_score = _score(best_age_shard_size, 1, num_nodes)

            best_size_shards = 0
            best_size_days = 0.0
            best_size_per_index = 0.0
            best_size_shard_size = 0.0
            best_size_score = float('inf')

            # Strategy 1: Age-based — find rollover period in whole days
            for multiplier in range(1, 6):
                candidate_shards = num_nodes * multiplier
                ideal_days = candidate_shards * 30 / daily_ingest
                for days in set([max(1, int(ideal_days)), max(1, round(ideal_days)), max(1, int(ideal_days) + 1)]):
                    if days > 30:
                        continue
                    per_index = daily_ingest * days
                    shard_count = compute_primary_shards(
                        per_index, num_nodes,
                        is_or_instance=is_or, replicas=expected_replicas,
                    )
                    shard_size = per_index / shard_count if shard_count > 0 else 0
                    score = _score(shard_size, shard_count, num_nodes)
                    if score < best_age_score:
                        best_age_score = score
                        best_age_shards = shard_count
                        best_age_days = days
                        best_age_per_index = per_index
                        best_age_shard_size = shard_size

            # Strategy 2: Size-based — fixed GB threshold
            for multiplier in range(1, 4):
                threshold = num_nodes * multiplier * 30
                days_to_reach = threshold / daily_ingest
                if days_to_reach > 30:
                    continue
                shard_count = num_nodes * multiplier
                shard_size = threshold / shard_count
                score = _score(shard_size, shard_count, num_nodes)
                if score < best_size_score:
                    best_size_score = score
                    best_size_shards = shard_count
                    best_size_days = days_to_reach
                    best_size_per_index = threshold
                    best_size_shard_size = shard_size

            # Strategy 3: Best-effort for smaller indices (< 20 GB/day)
            if daily_ingest < 20:
                for days in [1, 3, 5, 7, 14, 21, 30]:
                    per_index = daily_ingest * days
                    if per_index < 0.01:
                        continue
                    raw_ceil = max(1, _math.ceil(per_index / 30))
                    raw_floor = max(1, _math.floor(per_index / 30))
                    for shard_count in set([
                        compute_primary_shards_best_effort(per_index, num_nodes),
                        raw_ceil, raw_floor, 1,
                    ]):
                        if shard_count < 1:
                            continue
                        shard_size = per_index / shard_count
                        score = _score(shard_size, shard_count, num_nodes)
                        if score < best_age_score:
                            best_age_score = score
                            best_age_shards = shard_count
                            best_age_days = days
                            best_age_per_index = per_index
                            best_age_shard_size = shard_size

            # Decide between age-based and size-based, respecting user preference
            age_close_enough = 20 <= best_age_shard_size <= 40
            no_size_candidate = best_size_score == float('inf')
            no_age_candidate = best_age_score > 100  # outside 10-50 GB range

            rollover_pref = cluster.rollover_preference  # "time", "size", or None (auto)

            if rollover_pref == "time":
                # User prefers time-based — use it unless completely unusable
                use_age = not no_age_candidate or no_size_candidate
            elif rollover_pref == "size":
                # User prefers size-based — use it unless no candidate exists
                use_age = no_size_candidate
            else:
                # Auto: prefer age-based when close enough
                use_age = age_close_enough or no_size_candidate or best_age_score <= best_size_score

            if use_age:
                primary_shards = best_age_shards
                best_days: float = best_age_days
                best_per_index = best_age_per_index
                best_shard_size = best_age_shard_size
                best_strategy = "age"
            else:
                primary_shards = best_size_shards
                best_days = best_size_days
                best_per_index = best_size_per_index
                best_shard_size = best_size_shard_size
                best_strategy = "size"

            projected_shard_size = best_shard_size
            replicas = compute_replicas(
                cluster.workload_profile, primary_shards, num_nodes
            )
            idx_total_shards = primary_shards * (1 + replicas)

            # Build rollover suggestion and alternate
            alternate_suggestion = None
            if best_strategy == "size":
                rollover_suggestion = RolloverStrategySuggestion(
                    strategy_type="size",
                    threshold_value=round(best_per_index, 1),
                    threshold_unit="GB",
                    resulting_primary_shards=primary_shards,
                    resulting_shard_size_gb=round(best_shard_size, 2),
                    explanation=(
                        f"Size-based rollover at {round(best_per_index, 1)} GB "
                        f"(~{best_days:.1f} day{'s' if best_days != 1 else ''} at {daily_ingest:.1f} GB/day) "
                        f"with {primary_shards} primary shards at {round(best_shard_size, 1)} GB each."
                    ),
                )
                # Alternate: age-based
                if best_age_score < 200:  # has a viable age candidate
                    alt_days = max(1, round(best_age_days))
                    alternate_suggestion = RolloverStrategySuggestion(
                        strategy_type="age",
                        threshold_value=float(alt_days),
                        threshold_unit="days",
                        resulting_primary_shards=best_age_shards,
                        resulting_shard_size_gb=round(best_age_shard_size, 2),
                        explanation=(
                            f"Alternate: roll every {alt_days} day{'s' if alt_days != 1 else ''} "
                            f"({round(best_age_per_index, 1)} GB per index) with {best_age_shards} primary shards "
                            f"at {round(best_age_shard_size, 1)} GB each."
                        ),
                    )
            else:
                days_int = max(1, round(best_days))
                rollover_suggestion = RolloverStrategySuggestion(
                    strategy_type="age",
                    threshold_value=float(days_int),
                    threshold_unit="days",
                    resulting_primary_shards=primary_shards,
                    resulting_shard_size_gb=round(best_shard_size, 2),
                    explanation=(
                        f"Roll every {days_int} day{'s' if days_int != 1 else ''} "
                        f"({round(best_per_index, 1)} GB per index) with {primary_shards} primary shards "
                        f"at {round(best_shard_size, 1)} GB each."
                    ),
                )
                # Alternate: size-based
                if best_size_score < float('inf'):
                    alt_size_days = best_size_per_index / daily_ingest if daily_ingest > 0 else 0
                    alternate_suggestion = RolloverStrategySuggestion(
                        strategy_type="size",
                        threshold_value=round(best_size_per_index, 1),
                        threshold_unit="GB",
                        resulting_primary_shards=best_size_shards,
                        resulting_shard_size_gb=round(best_size_shard_size, 2),
                        explanation=(
                            f"Alternate: size-based rollover at {round(best_size_per_index, 1)} GB "
                            f"(~{alt_size_days:.1f} day{'s' if alt_size_days != 1 else ''} at {daily_ingest:.1f} GB/day) "
                            f"with {best_size_shards} primary shards at {round(best_size_shard_size, 1)} GB each."
                        ),
                    )

            warnings = generate_warnings(single_request, primary_shards, replicas, projected_shard_size)
            warnings = [w for w in warnings if "not evenly divisible by" not in w]

        # ── Static indices: existing logic ──
        else:
            per_index_size = compute_per_index_data_size(single_request)

            primary_shards_even = compute_primary_shards(
                per_index_size, num_nodes, is_or_instance=is_or,
                replicas=expected_replicas,
            )
            shard_size_even = per_index_size / primary_shards_even if primary_shards_even > 0 else 0.0
            even_in_range = 10.0 <= shard_size_even <= 50.0

            if even_in_range:
                primary_shards = primary_shards_even
            else:
                if priority_rank == 0:
                    primary_shards = primary_shards_even
                else:
                    primary_shards = compute_primary_shards_best_effort(
                        per_index_size, num_nodes
                    )

            replicas = compute_replicas(
                cluster.workload_profile, primary_shards, num_nodes
            )
            idx_total_shards = primary_shards * (1 + replicas)
            projected_shard_size = per_index_size / primary_shards if primary_shards > 0 else 0.0

            warnings = generate_warnings(single_request, primary_shards, replicas, projected_shard_size)
            warnings = [w for w in warnings if "not evenly divisible by" not in w]

            rollover_suggestion = None
            alternate_suggestion = None

        # Build explanation
        is_even = primary_shards % cluster.num_data_nodes == 0
        shards_per_node = primary_shards // cluster.num_data_nodes if is_even else 0
        if is_even:
            explanation = (
                f"{primary_shards} primary shards ({shards_per_node} per node) "
                f"with {replicas} replica{'s' if replicas != 1 else ''}, "
                f"totaling {idx_total_shards} shards. "
                f"Projected shard size: {projected_shard_size:.1f} GB."
            )
        else:
            explanation = (
                f"{primary_shards} primary shards "
                f"with {replicas} replica{'s' if replicas != 1 else ''}, "
                f"totaling {idx_total_shards} shards. "
                f"Projected shard size: {projected_shard_size:.1f} GB. "
                f"Note: even distribution across {cluster.num_data_nodes} nodes was relaxed "
                f"to keep shard size within the 10–50 GB best practice range."
            )

        index_results.append(
            IndexRecommendation(
                index_name=idx_config.name,
                primary_shards=primary_shards,
                replicas=replicas,
                total_shards=idx_total_shards,
                projected_shard_size_gb=round(projected_shard_size, 2),
                daily_ingest_gb=daily_ingest,
                explanation=explanation,
                warnings=warnings,
                rollover_strategy_suggestion=rollover_suggestion,
                alternate_rollover_suggestion=alternate_suggestion if idx_config.rollover_enabled else None,
            )
        )

        total_primary_shards += primary_shards
        total_shards += idx_total_shards
        total_data_gb += idx_config.data_size_gb

    # Cluster-wide summary
    shards_per_node = total_shards / cluster.num_data_nodes
    cluster_warnings: list[str] = []

    # Node/AZ distribution check
    if cluster.num_azs > 1 and cluster.num_data_nodes % cluster.num_azs != 0:
        cluster_warnings.append(
            f"Number of data nodes ({cluster.num_data_nodes}) is not evenly divisible by "
            f"the number of AZs ({cluster.num_azs}). For balanced fault tolerance, "
            f"node count should be a multiple of {cluster.num_azs} "
            f"(e.g., {cluster.num_azs * (cluster.num_data_nodes // cluster.num_azs)} or "
            f"{cluster.num_azs * (cluster.num_data_nodes // cluster.num_azs + 1)})."
        )

    # Check cluster-wide shard limits
    if shards_per_node > 1000:
        cluster_warnings.append(
            f"Total shards per node ({shards_per_node:.0f}) exceeds 1000. "
            f"This may degrade cluster performance."
        )

    recommended_max_shards = jvm_heap * 20
    if shards_per_node > recommended_max_shards:
        cluster_warnings.append(
            f"Total shards per node ({shards_per_node:.0f}) may exceed "
            f"JVM heap capacity ({jvm_heap:.0f} GB heap supports ~{int(recommended_max_shards)} shards)."
        )

    # Storage check
    if cluster.storage_per_node_gb:
        total_storage = cluster.num_data_nodes * cluster.storage_per_node_gb
        # Estimate total on-disk with average replica count
        avg_replicas = (total_shards / total_primary_shards - 1) if total_primary_shards > 0 else 1
        total_on_disk = total_data_gb * (1 + avg_replicas)
        if total_on_disk > total_storage:
            cluster_warnings.append(
                f"Total on-disk data (~{total_on_disk:.0f} GB incl. replicas) exceeds "
                f"cluster storage capacity ({total_storage:.0f} GB)."
            )

    # Calculate shard distribution per node (for diagram)
    # Distribute total shards as evenly as possible
    base_shards = total_shards // cluster.num_data_nodes
    remainder = total_shards % cluster.num_data_nodes
    node_shard_distribution = [
        base_shards + (1 if i < remainder else 0)
        for i in range(cluster.num_data_nodes)
    ]

    # Instance upgrade suggestions
    instance_suggestions_raw = evaluate_instance_suggestion(
        cluster.instance_type, cluster.workload_profile
    )
    instance_suggestions = [
        InstanceSuggestion(
            suggestion_type=s["type"],
            suggested_family=s["suggested_family"],
            suggested_instance=s.get("suggested_instance"),
            reason=s["reason"],
        )
        for s in instance_suggestions_raw
    ]

    cluster_summary = ClusterSummary(
        total_primary_shards=total_primary_shards,
        total_shards=total_shards,
        total_data_gb=round(total_data_gb, 2),
        shards_per_node=round(shards_per_node, 2),
        jvm_heap_per_node_gb=round(jvm_heap, 2),
        total_cluster_heap_gb=round(jvm_heap * cluster.num_data_nodes, 2),
        cluster_warnings=cluster_warnings,
        node_shard_distribution=node_shard_distribution,
        instance_suggestions=instance_suggestions,
    )

    # Sort results by daily ingest rate (highest first), falling back to
    # total data size for static indices
    index_results.sort(
        key=lambda r: r.daily_ingest_gb if r.daily_ingest_gb is not None else 0,
        reverse=True,
    )

    return MultiIndexResponse(
        indices=index_results,
        cluster_summary=cluster_summary,
    )
