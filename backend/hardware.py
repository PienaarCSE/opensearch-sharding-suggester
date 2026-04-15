"""Hardware evaluator for OpenSearch sharding recommendations.

Evaluates whether the current hardware can achieve even shard distribution
within the 10-50 GB shard size target range. If not, generates alternative
hardware suggestions.

Node counts must be multiples of the number of AZs for even AZ distribution.
When an instance type is provided, suggests alternative instance types from
the same or similar families.

Requirements: 12.1, 12.2, 12.3, 12.5
"""

import math

from backend.engine import compute_jvm_heap_gb, compute_primary_shards
from backend.instance_types import INSTANCE_TYPES, get_instance_spec
from backend.models import HardwareSuggestion, RecommendationRequest


def _find_instance_type_for_memory(min_memory_gb: float, current_family: str | None) -> tuple[str | None, float]:
    """Find the smallest instance type with at least min_memory_gb.

    Prefers the same family as current. Returns (instance_type, memory_gb) or (None, min_memory_gb).
    """
    candidates = []
    for name, spec in INSTANCE_TYPES.items():
        if spec.memory_gb >= min_memory_gb:
            family = name.split(".")[0]
            same_family = 1 if (current_family and family == current_family) else 0
            candidates.append((same_family, spec.memory_gb, name))

    if not candidates:
        return None, min_memory_gb

    # Sort: prefer same family first, then smallest memory
    candidates.sort(key=lambda c: (-c[0], c[1]))
    return candidates[0][2], candidates[0][1]


def evaluate_hardware(
    request: RecommendationRequest, per_index_size: float
) -> list[HardwareSuggestion]:
    """Evaluate hardware and generate suggestions if needed.

    - Computes primary shards for current config
    - If projected shard size is within 10-50 GB: return empty list
    - Otherwise, scan candidate node counts (multiples of num_azs) and find configs that work
    - Suggests instance type changes when memory is insufficient
    - Sort by proximity to current node count (smallest change first)
    """
    current_nodes = request.num_data_nodes
    num_azs = request.num_azs
    current_family = None
    if request.instance_type:
        current_family = request.instance_type.split(".")[0]

    from backend.engine import is_opensearch_optimized
    is_or = is_opensearch_optimized(request.instance_type)
    expected_replicas = 2 if request.workload_profile == "read-heavy" else 1

    primary_shards = compute_primary_shards(
        per_index_size, current_nodes,
        is_or_instance=is_or, replicas=expected_replicas,
    )
    projected_shard_size = per_index_size / primary_shards if primary_shards > 0 else 0

    # If current config is within target range, check if fewer nodes could
    # produce a better shard size (closer to 30 GB). This catches cases like
    # 40 nodes for 200 GB where 20p×1r works but fewer nodes (e.g., 7 nodes
    # with 7p×1r at ~28.6 GB) would be closer to optimal.
    shard_size_in_range = 10 <= projected_shard_size <= 50
    shard_size_suboptimal = shard_size_in_range and abs(projected_shard_size - 30) > 10

    if shard_size_in_range and not shard_size_suboptimal:
        return []

    # Build set of candidate node counts — all must be multiples of num_azs
    candidates: set[int] = set()

    # Scan multiples of num_azs around current node count
    # Go wider when shards are too small (need fewer nodes) or too large (need more)
    if projected_shard_size < 10 or shard_size_suboptimal:
        # Shards too small or suboptimal — scan downward to fewer nodes
        n = current_nodes - num_azs
        while n >= num_azs:
            candidates.add(n)
            n -= num_azs
        # Also include num_azs itself (minimum viable)
        candidates.add(num_azs)
    if projected_shard_size > 50:
        # Shards too large — scan upward to more nodes
        max_nodes = max(current_nodes * 3, math.ceil(per_index_size / 10))
        n = current_nodes + num_azs
        while n <= max_nodes:
            candidates.add(n)
            n += num_azs

    # Always include nearby multiples of num_azs (±1 to ±5 steps)
    for step in range(-5, 6):
        candidate = current_nodes + step * num_azs
        if candidate >= num_azs and candidate != current_nodes:
            candidates.add(candidate)

    # Divisors of ideal shard count that are multiples of num_azs
    ideal_shards = math.ceil(per_index_size / 30)
    if ideal_shards >= 1:
        for i in range(1, ideal_shards + 1):
            if ideal_shards % i == 0 and i % num_azs == 0:
                candidates.add(i)

    # Build a list of (candidate_nodes, suggested_instance, suggested_memory) combos.
    # For each candidate node count we generate:
    #   1. A "same instance" option (fewer/more nodes, same instance type)
    #   2. A "capacity-equivalent" option when reducing nodes — pair with a
    #      larger instance so total cluster resources stay comparable.
    #      E.g., 30 × xlarge (32 GB) → 15 × 2xlarge (64 GB) = same 960 GB total
    #      NOT 20 × 2xlarge — that's 1280 GB, over-provisioned.
    combos: list[tuple[int, str | None, float]] = []

    current_total_mem = current_nodes * request.memory_per_node_gb

    for candidate_nodes in candidates:
        if candidate_nodes % num_azs != 0:
            continue

        shard_count = compute_primary_shards(
            per_index_size, candidate_nodes,
            is_or_instance=is_or, replicas=expected_replicas,
        )
        shard_size = per_index_size / shard_count if shard_count > 0 else 0

        if not (10 <= shard_size <= 50):
            continue

        # For suboptimal-but-in-range scenarios, only keep candidates that
        # produce a shard size closer to 30 GB than the current config
        if shard_size_suboptimal:
            current_distance = abs(projected_shard_size - 30)
            candidate_distance = abs(shard_size - 30)
            if candidate_distance >= current_distance:
                continue

        # Option 1: same instance type, just change node count
        combos.append((candidate_nodes, request.instance_type, request.memory_per_node_gb))

    # Option 2: capacity-equivalent combos with larger instances.
    # Two approaches:
    #   A) For each larger instance in the same family, compute the equivalent
    #      node count that preserves total cluster memory, then check shard sizes.
    #   B) For each candidate node count that already produces good shard sizes
    #      (from Option 1), find the instance in the same family where
    #      candidate_nodes × instance_mem ≈ current_total_mem.
    #      This ensures the node count is driven by shard math, not just memory math.
    if request.instance_type and current_family:
        # Gather all instances in the same family that are larger
        family_instances = [
            (name, spec) for name, spec in INSTANCE_TYPES.items()
            if name.startswith(f"{current_family}.")
            and spec.memory_gb > request.memory_per_node_gb
        ]

        # Approach A: memory-driven node count
        for inst_name, inst_spec in family_instances:
            equiv_nodes_raw = current_total_mem / inst_spec.memory_gb
            equiv_nodes = round(equiv_nodes_raw / num_azs) * num_azs
            if equiv_nodes < num_azs:
                equiv_nodes = num_azs
            if equiv_nodes == current_nodes:
                continue  # same node count, not useful

            shard_count = compute_primary_shards(
                per_index_size, equiv_nodes,
                is_or_instance=is_or, replicas=expected_replicas,
            )
            shard_size = per_index_size / shard_count if shard_count > 0 else 0
            if not (10 <= shard_size <= 50):
                continue

            if shard_size_suboptimal:
                current_distance = abs(projected_shard_size - 30)
                candidate_distance = abs(shard_size - 30)
                if candidate_distance >= current_distance:
                    continue

            combos.append((equiv_nodes, inst_name, inst_spec.memory_gb))

        # Approach B: shard-driven node count — for each good node count from
        # Option 1, find the instance that preserves total cluster memory.
        # Collect the distinct node counts already found in Option 1 combos.
        good_node_counts = {c[0] for c in combos if c[0] != current_nodes}
        for candidate_nodes in good_node_counts:
            target_mem_per_node = current_total_mem / candidate_nodes
            # Find the smallest instance in the family with at least that memory
            best_inst = None
            best_mem = float("inf")
            for inst_name, inst_spec in family_instances:
                if inst_spec.memory_gb >= target_mem_per_node and inst_spec.memory_gb < best_mem:
                    best_inst = inst_name
                    best_mem = inst_spec.memory_gb
            if best_inst and best_mem != request.memory_per_node_gb:
                combos.append((candidate_nodes, best_inst, best_mem))

    # Deduplicate by (nodes, instance)
    seen: set[tuple[int, str | None]] = set()
    suggestions: list[HardwareSuggestion] = []

    for candidate_nodes, suggested_instance, suggested_memory in combos:
        key = (candidate_nodes, suggested_instance)
        if key in seen:
            continue
        seen.add(key)

        shard_count = compute_primary_shards(
            per_index_size, candidate_nodes,
            is_or_instance=is_or, replicas=expected_replicas,
        )
        shard_size = per_index_size / shard_count if shard_count > 0 else 0

        shards_per_node = shard_count // candidate_nodes
        nodes_per_az = candidate_nodes // num_azs

        # Build verbose reason text explaining *why* this config works
        jvm_heap = compute_jvm_heap_gb(suggested_memory)
        total_heap = jvm_heap * candidate_nodes

        reason_lines: list[str] = []

        # Explain the problem with current config
        if shard_size_suboptimal:
            reason_lines.append(
                f"Your current {current_nodes}-node setup produces shards of ~{round(projected_shard_size, 1)} GB. "
                f"While within the 10–50 GB range, this is far from the optimal ~30 GB target. "
                f"Fewer nodes could achieve a better shard size."
            )
        elif projected_shard_size < 10:
            reason_lines.append(
                f"Your current {current_nodes}-node setup produces shards of ~{round(projected_shard_size, 1)} GB, "
                f"which is below the recommended 10 GB minimum. Small shards create excessive overhead "
                f"from segment merges, file handles, and cluster state management."
            )
        else:
            reason_lines.append(
                f"Your current {current_nodes}-node setup produces shards of ~{round(projected_shard_size, 1)} GB, "
                f"which exceeds the recommended 50 GB maximum. Large shards slow down recovery, "
                f"increase merge times, and can cause uneven resource utilization."
            )

        # Explain what this suggestion changes
        node_delta = candidate_nodes - current_nodes
        if node_delta < 0:
            reason_lines.append(
                f"By reducing to {candidate_nodes} nodes ({abs(node_delta)} fewer), "
                f"each node handles more data, producing {shard_count} primary shards "
                f"at {round(shard_size, 1)} GB each — well within the 10–50 GB target range."
            )
        elif node_delta > 0:
            reason_lines.append(
                f"By scaling to {candidate_nodes} nodes ({node_delta} more), "
                f"the data spreads across more nodes, producing {shard_count} primary shards "
                f"at {round(shard_size, 1)} GB each — well within the 10–50 GB target range."
            )
        else:
            reason_lines.append(
                f"With {candidate_nodes} nodes, this produces {shard_count} primary shards "
                f"at {round(shard_size, 1)} GB each — within the 10–50 GB target range."
            )

        # AZ distribution detail
        reason_lines.append(
            f"Shards distribute evenly: {shards_per_node} per node across "
            f"{num_azs} AZ{'s' if num_azs > 1 else ''} ({nodes_per_az} node{'s' if nodes_per_az > 1 else ''} per AZ)."
        )

        # Instance type upgrade note
        if suggested_instance and suggested_instance != request.instance_type:
            spec = get_instance_spec(suggested_instance)
            if spec:
                reason_lines.append(
                    f"This configuration requires upgrading to {suggested_instance} "
                    f"({spec.memory_gb} GB memory, {spec.vcpus} vCPUs) to ensure sufficient "
                    f"memory headroom for caching and JVM heap."
                )

        # JVM heap context
        reason_lines.append(
            f"JVM heap: {jvm_heap:.1f} GB per node ({total_heap:.1f} GB cluster total), "
            f"supporting up to ~{int(jvm_heap * 20)} shards per node before heap pressure becomes a concern."
        )

        reason = " ".join(reason_lines)

        # Compute resource change highlights
        current_jvm = compute_jvm_heap_gb(request.memory_per_node_gb)
        current_total_heap = current_jvm * current_nodes
        current_total_memory = request.memory_per_node_gb * current_nodes
        suggested_total_memory = suggested_memory * candidate_nodes

        resource_changes: list[str] = []
        requires_testing = False

        # Node count change
        if candidate_nodes != current_nodes:
            delta = candidate_nodes - current_nodes
            direction = "increase" if delta > 0 else "decrease"
            resource_changes.append(
                f"Node count {direction}: {current_nodes} → {candidate_nodes} ({'+' if delta > 0 else ''}{delta})"
            )
            requires_testing = True

        # Total cluster memory change
        mem_delta = suggested_total_memory - current_total_memory
        if abs(mem_delta) > 0.5:
            direction = "increase" if mem_delta > 0 else "decrease"
            resource_changes.append(
                f"Total cluster memory {direction}: {current_total_memory:.0f} GB → {suggested_total_memory:.0f} GB ({'+' if mem_delta > 0 else ''}{mem_delta:.0f} GB)"
            )
            if mem_delta < 0:
                requires_testing = True

        # Total JVM heap change
        heap_delta = total_heap - current_total_heap
        per_node_heap_delta = jvm_heap - current_jvm

        # When per-node and total move in opposite directions, explain the relationship
        if abs(heap_delta) > 0.5 and abs(per_node_heap_delta) > 0.5:
            if heap_delta < 0 and per_node_heap_delta > 0:
                resource_changes.append(
                    f"JVM heap per node increase: {current_jvm:.1f} GB → {jvm_heap:.1f} GB (larger instance), "
                    f"but total cluster JVM heap decrease: {current_total_heap:.1f} GB → {total_heap:.1f} GB "
                    f"({heap_delta:+.1f} GB) due to fewer nodes"
                )
                requires_testing = True
            elif heap_delta > 0 and per_node_heap_delta < 0:
                resource_changes.append(
                    f"JVM heap per node decrease: {current_jvm:.1f} GB → {jvm_heap:.1f} GB (smaller instance), "
                    f"but total cluster JVM heap increase: {current_total_heap:.1f} GB → {total_heap:.1f} GB "
                    f"({heap_delta:+.1f} GB) due to more nodes"
                )
                requires_testing = True
            else:
                # Both move in the same direction — show separately
                direction = "increase" if heap_delta > 0 else "decrease"
                resource_changes.append(
                    f"Total cluster JVM heap {direction}: {current_total_heap:.1f} GB → {total_heap:.1f} GB ({heap_delta:+.1f} GB)"
                )
                direction = "increase" if per_node_heap_delta > 0 else "decrease"
                resource_changes.append(
                    f"JVM heap per node {direction}: {current_jvm:.1f} GB → {jvm_heap:.1f} GB"
                )
                if heap_delta < 0:
                    requires_testing = True
        elif abs(heap_delta) > 0.5:
            direction = "increase" if heap_delta > 0 else "decrease"
            resource_changes.append(
                f"Total cluster JVM heap {direction}: {current_total_heap:.1f} GB → {total_heap:.1f} GB ({heap_delta:+.1f} GB)"
            )
            if heap_delta < 0:
                requires_testing = True
        elif abs(per_node_heap_delta) > 0.5:
            direction = "increase" if per_node_heap_delta > 0 else "decrease"
            resource_changes.append(
                f"JVM heap per node {direction}: {current_jvm:.1f} GB → {jvm_heap:.1f} GB"
            )

        # Instance type change
        if suggested_instance and suggested_instance != request.instance_type:
            resource_changes.append(
                f"Instance type change: {request.instance_type or 'N/A'} → {suggested_instance}"
            )
            requires_testing = True

        suggestions.append(
            HardwareSuggestion(
                suggested_num_data_nodes=candidate_nodes,
                suggested_instance_type=suggested_instance,
                suggested_memory_per_node_gb=suggested_memory,
                jvm_heap_per_node_gb=round(jvm_heap, 2),
                total_cluster_heap_gb=round(total_heap, 2),
                resulting_primary_shards=shard_count,
                resulting_shard_size_gb=round(shard_size, 2),
                reason=reason,
                resource_changes=resource_changes,
                requires_testing=requires_testing,
            )
        )

    # Sort: for suboptimal scenarios, prefer capacity-equivalent suggestions
    # (larger instance + fewer nodes preserving total memory) over raw
    # node-reduction suggestions that cut cluster resources.
    # Within each group, prefer shard size closest to 30 GB.
    if shard_size_suboptimal:
        suggestions.sort(key=lambda s: (
            # Prefer capacity-equivalent (different instance) over same-instance
            0 if s.suggested_instance_type != request.instance_type else 1,
            abs(s.resulting_shard_size_gb - 30),
            abs(s.suggested_num_data_nodes - current_nodes),
        ))
    else:
        suggestions.sort(key=lambda s: abs(s.suggested_num_data_nodes - current_nodes))

    # Return at most 2 suggestions — the closest alternatives
    return suggestions[:2]
