"""OpenSearch instance type catalog.

Maps OpenSearch instance type names to their memory (GiB) and vCPU specs.
Instance names use the `.search` suffix convention (e.g., r6g.xlarge.search).

Organized by category:
- OpenSearch Optimized: OR1, OR2, OM2, OI2 (purpose-built for OpenSearch)
- Memory Optimized: R-series (high memory-to-CPU ratio)
- General Purpose: M-series (balanced compute/memory)
- Compute Optimized: C-series (high CPU-to-memory ratio)
- Storage Optimized: I-series, Im4gn (high-performance local storage)
- Burstable: T-series (dev/test workloads)
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class InstanceSpec:
    memory_gb: float
    vcpus: int
    category: str
    storage_gb: float | None = None  # Fixed local NVMe storage; None = EBS-only


# Categories for grouping in the UI
CATEGORIES = {
    "opensearch_optimized": "OpenSearch Optimized",
    "memory_optimized": "Memory Optimized",
    "general_purpose": "General Purpose",
    "compute_optimized": "Compute Optimized",
    "storage_optimized": "Storage Optimized",
    "burstable": "Burstable (Dev/Test)",
}

# Complete OpenSearch instance type catalog
INSTANCE_TYPES: dict[str, InstanceSpec] = {
    # ═══════════════════════════════════════════════════════════════════════════
    # OpenSearch Optimized - Purpose-built for OpenSearch workloads
    # ═══════════════════════════════════════════════════════════════════════════
    
    # OR1 - OpenSearch Optimized (1st gen)
    "or1.medium.search": InstanceSpec(memory_gb=8, vcpus=1, category="opensearch_optimized"),
    "or1.large.search": InstanceSpec(memory_gb=16, vcpus=2, category="opensearch_optimized"),
    "or1.xlarge.search": InstanceSpec(memory_gb=32, vcpus=4, category="opensearch_optimized"),
    "or1.2xlarge.search": InstanceSpec(memory_gb=64, vcpus=8, category="opensearch_optimized"),
    "or1.4xlarge.search": InstanceSpec(memory_gb=128, vcpus=16, category="opensearch_optimized"),
    "or1.8xlarge.search": InstanceSpec(memory_gb=256, vcpus=32, category="opensearch_optimized"),
    "or1.12xlarge.search": InstanceSpec(memory_gb=384, vcpus=48, category="opensearch_optimized"),
    "or1.16xlarge.search": InstanceSpec(memory_gb=512, vcpus=64, category="opensearch_optimized"),
    
    # OR2 - OpenSearch Optimized (2nd gen, 26% higher indexing throughput)
    "or2.medium.search": InstanceSpec(memory_gb=8, vcpus=1, category="opensearch_optimized"),
    "or2.large.search": InstanceSpec(memory_gb=16, vcpus=2, category="opensearch_optimized"),
    "or2.xlarge.search": InstanceSpec(memory_gb=32, vcpus=4, category="opensearch_optimized"),
    "or2.2xlarge.search": InstanceSpec(memory_gb=64, vcpus=8, category="opensearch_optimized"),
    "or2.4xlarge.search": InstanceSpec(memory_gb=128, vcpus=16, category="opensearch_optimized"),
    "or2.8xlarge.search": InstanceSpec(memory_gb=256, vcpus=32, category="opensearch_optimized"),
    "or2.12xlarge.search": InstanceSpec(memory_gb=384, vcpus=48, category="opensearch_optimized"),
    "or2.16xlarge.search": InstanceSpec(memory_gb=512, vcpus=64, category="opensearch_optimized"),
    
    # OM2 - OpenSearch Memory Optimized (2nd gen)
    "om2.large.search": InstanceSpec(memory_gb=16, vcpus=2, category="opensearch_optimized"),
    "om2.xlarge.search": InstanceSpec(memory_gb=32, vcpus=4, category="opensearch_optimized"),
    "om2.2xlarge.search": InstanceSpec(memory_gb=64, vcpus=8, category="opensearch_optimized"),
    "om2.4xlarge.search": InstanceSpec(memory_gb=128, vcpus=16, category="opensearch_optimized"),
    "om2.8xlarge.search": InstanceSpec(memory_gb=256, vcpus=32, category="opensearch_optimized"),
    "om2.12xlarge.search": InstanceSpec(memory_gb=384, vcpus=48, category="opensearch_optimized"),
    "om2.16xlarge.search": InstanceSpec(memory_gb=512, vcpus=64, category="opensearch_optimized"),
    
    # OI2 - OpenSearch I/O Optimized (NVMe storage)
    "oi2.large.search": InstanceSpec(memory_gb=16, vcpus=2, category="opensearch_optimized"),
    "oi2.xlarge.search": InstanceSpec(memory_gb=32, vcpus=4, category="opensearch_optimized"),
    "oi2.2xlarge.search": InstanceSpec(memory_gb=64, vcpus=8, category="opensearch_optimized"),
    "oi2.4xlarge.search": InstanceSpec(memory_gb=128, vcpus=16, category="opensearch_optimized"),
    "oi2.8xlarge.search": InstanceSpec(memory_gb=256, vcpus=32, category="opensearch_optimized"),
    "oi2.12xlarge.search": InstanceSpec(memory_gb=384, vcpus=48, category="opensearch_optimized"),
    "oi2.16xlarge.search": InstanceSpec(memory_gb=512, vcpus=64, category="opensearch_optimized"),
    "oi2.24xlarge.search": InstanceSpec(memory_gb=768, vcpus=96, category="opensearch_optimized"),
    "oi2.32xlarge.search": InstanceSpec(memory_gb=1024, vcpus=128, category="opensearch_optimized"),

    # ═══════════════════════════════════════════════════════════════════════════
    # Memory Optimized - High memory-to-CPU ratio
    # ═══════════════════════════════════════════════════════════════════════════
    
    # R8g - Memory optimized, Graviton4
    "r8g.medium.search": InstanceSpec(memory_gb=8, vcpus=1, category="memory_optimized"),
    "r8g.large.search": InstanceSpec(memory_gb=16, vcpus=2, category="memory_optimized"),
    "r8g.xlarge.search": InstanceSpec(memory_gb=32, vcpus=4, category="memory_optimized"),
    "r8g.2xlarge.search": InstanceSpec(memory_gb=64, vcpus=8, category="memory_optimized"),
    "r8g.4xlarge.search": InstanceSpec(memory_gb=128, vcpus=16, category="memory_optimized"),
    "r8g.8xlarge.search": InstanceSpec(memory_gb=256, vcpus=32, category="memory_optimized"),
    "r8g.12xlarge.search": InstanceSpec(memory_gb=384, vcpus=48, category="memory_optimized"),
    "r8g.16xlarge.search": InstanceSpec(memory_gb=512, vcpus=64, category="memory_optimized"),
    
    # R8gd - Memory optimized with local SSD, Graviton4
    "r8gd.medium.search": InstanceSpec(memory_gb=8, vcpus=1, category="memory_optimized", storage_gb=59),
    "r8gd.large.search": InstanceSpec(memory_gb=16, vcpus=2, category="memory_optimized", storage_gb=118),
    "r8gd.xlarge.search": InstanceSpec(memory_gb=32, vcpus=4, category="memory_optimized", storage_gb=237),
    "r8gd.2xlarge.search": InstanceSpec(memory_gb=64, vcpus=8, category="memory_optimized", storage_gb=474),
    "r8gd.4xlarge.search": InstanceSpec(memory_gb=128, vcpus=16, category="memory_optimized", storage_gb=950),
    "r8gd.8xlarge.search": InstanceSpec(memory_gb=256, vcpus=32, category="memory_optimized", storage_gb=1900),
    "r8gd.12xlarge.search": InstanceSpec(memory_gb=384, vcpus=48, category="memory_optimized", storage_gb=2850),
    "r8gd.16xlarge.search": InstanceSpec(memory_gb=512, vcpus=64, category="memory_optimized", storage_gb=3800),
    
    # R7g - Memory optimized, Graviton3
    "r7g.medium.search": InstanceSpec(memory_gb=8, vcpus=1, category="memory_optimized"),
    "r7g.large.search": InstanceSpec(memory_gb=16, vcpus=2, category="memory_optimized"),
    "r7g.xlarge.search": InstanceSpec(memory_gb=32, vcpus=4, category="memory_optimized"),
    "r7g.2xlarge.search": InstanceSpec(memory_gb=64, vcpus=8, category="memory_optimized"),
    "r7g.4xlarge.search": InstanceSpec(memory_gb=128, vcpus=16, category="memory_optimized"),
    "r7g.8xlarge.search": InstanceSpec(memory_gb=256, vcpus=32, category="memory_optimized"),
    "r7g.12xlarge.search": InstanceSpec(memory_gb=384, vcpus=48, category="memory_optimized"),
    "r7g.16xlarge.search": InstanceSpec(memory_gb=512, vcpus=64, category="memory_optimized"),
    
    # R7gd - Memory optimized with local SSD, Graviton3
    "r7gd.large.search": InstanceSpec(memory_gb=16, vcpus=2, category="memory_optimized", storage_gb=118),
    "r7gd.xlarge.search": InstanceSpec(memory_gb=32, vcpus=4, category="memory_optimized", storage_gb=237),
    "r7gd.2xlarge.search": InstanceSpec(memory_gb=64, vcpus=8, category="memory_optimized", storage_gb=474),
    "r7gd.4xlarge.search": InstanceSpec(memory_gb=128, vcpus=16, category="memory_optimized", storage_gb=950),
    "r7gd.8xlarge.search": InstanceSpec(memory_gb=256, vcpus=32, category="memory_optimized", storage_gb=1900),
    "r7gd.12xlarge.search": InstanceSpec(memory_gb=384, vcpus=48, category="memory_optimized", storage_gb=2850),
    "r7gd.16xlarge.search": InstanceSpec(memory_gb=512, vcpus=64, category="memory_optimized", storage_gb=3800),
    
    # R7i - Memory optimized, Intel
    "r7i.large.search": InstanceSpec(memory_gb=16, vcpus=2, category="memory_optimized"),
    "r7i.xlarge.search": InstanceSpec(memory_gb=32, vcpus=4, category="memory_optimized"),
    "r7i.2xlarge.search": InstanceSpec(memory_gb=64, vcpus=8, category="memory_optimized"),
    "r7i.4xlarge.search": InstanceSpec(memory_gb=128, vcpus=16, category="memory_optimized"),
    "r7i.8xlarge.search": InstanceSpec(memory_gb=256, vcpus=32, category="memory_optimized"),
    "r7i.12xlarge.search": InstanceSpec(memory_gb=384, vcpus=48, category="memory_optimized"),
    "r7i.16xlarge.search": InstanceSpec(memory_gb=512, vcpus=64, category="memory_optimized"),
    
    # R6g - Memory optimized, Graviton2
    "r6g.large.search": InstanceSpec(memory_gb=16, vcpus=2, category="memory_optimized"),
    "r6g.xlarge.search": InstanceSpec(memory_gb=32, vcpus=4, category="memory_optimized"),
    "r6g.2xlarge.search": InstanceSpec(memory_gb=64, vcpus=8, category="memory_optimized"),
    "r6g.4xlarge.search": InstanceSpec(memory_gb=128, vcpus=16, category="memory_optimized"),
    "r6g.8xlarge.search": InstanceSpec(memory_gb=256, vcpus=32, category="memory_optimized"),
    "r6g.12xlarge.search": InstanceSpec(memory_gb=384, vcpus=48, category="memory_optimized"),
    
    # R6gd - Memory optimized with local SSD, Graviton2
    "r6gd.large.search": InstanceSpec(memory_gb=16, vcpus=2, category="memory_optimized", storage_gb=118),
    "r6gd.xlarge.search": InstanceSpec(memory_gb=32, vcpus=4, category="memory_optimized", storage_gb=237),
    "r6gd.2xlarge.search": InstanceSpec(memory_gb=64, vcpus=8, category="memory_optimized", storage_gb=474),
    "r6gd.4xlarge.search": InstanceSpec(memory_gb=128, vcpus=16, category="memory_optimized", storage_gb=950),
    "r6gd.8xlarge.search": InstanceSpec(memory_gb=256, vcpus=32, category="memory_optimized", storage_gb=1900),
    "r6gd.12xlarge.search": InstanceSpec(memory_gb=384, vcpus=48, category="memory_optimized", storage_gb=2850),
    "r6gd.16xlarge.search": InstanceSpec(memory_gb=512, vcpus=64, category="memory_optimized", storage_gb=3800),
    
    # R5 - Memory optimized (previous gen)
    "r5.large.search": InstanceSpec(memory_gb=16, vcpus=2, category="memory_optimized"),
    "r5.xlarge.search": InstanceSpec(memory_gb=32, vcpus=4, category="memory_optimized"),
    "r5.2xlarge.search": InstanceSpec(memory_gb=64, vcpus=8, category="memory_optimized"),
    "r5.4xlarge.search": InstanceSpec(memory_gb=128, vcpus=16, category="memory_optimized"),
    "r5.12xlarge.search": InstanceSpec(memory_gb=384, vcpus=48, category="memory_optimized"),
    
    # R4 - Memory optimized (previous gen)
    "r4.large.search": InstanceSpec(memory_gb=15.25, vcpus=2, category="memory_optimized"),
    "r4.xlarge.search": InstanceSpec(memory_gb=30.5, vcpus=4, category="memory_optimized"),
    "r4.2xlarge.search": InstanceSpec(memory_gb=61, vcpus=8, category="memory_optimized"),
    "r4.4xlarge.search": InstanceSpec(memory_gb=122, vcpus=16, category="memory_optimized"),
    "r4.8xlarge.search": InstanceSpec(memory_gb=244, vcpus=32, category="memory_optimized"),
    "r4.16xlarge.search": InstanceSpec(memory_gb=488, vcpus=64, category="memory_optimized"),
    
    # R3 - Memory optimized (previous gen)
    "r3.large.search": InstanceSpec(memory_gb=15.25, vcpus=2, category="memory_optimized"),
    "r3.xlarge.search": InstanceSpec(memory_gb=30.5, vcpus=4, category="memory_optimized"),
    "r3.2xlarge.search": InstanceSpec(memory_gb=61, vcpus=8, category="memory_optimized"),
    "r3.4xlarge.search": InstanceSpec(memory_gb=122, vcpus=16, category="memory_optimized"),
    "r3.8xlarge.search": InstanceSpec(memory_gb=244, vcpus=32, category="memory_optimized"),

    # ═══════════════════════════════════════════════════════════════════════════
    # General Purpose - Balanced compute and memory
    # ═══════════════════════════════════════════════════════════════════════════
    
    # M8g - General purpose, Graviton4
    "m8g.medium.search": InstanceSpec(memory_gb=4, vcpus=1, category="general_purpose"),
    "m8g.large.search": InstanceSpec(memory_gb=8, vcpus=2, category="general_purpose"),
    "m8g.xlarge.search": InstanceSpec(memory_gb=16, vcpus=4, category="general_purpose"),
    "m8g.2xlarge.search": InstanceSpec(memory_gb=32, vcpus=8, category="general_purpose"),
    "m8g.4xlarge.search": InstanceSpec(memory_gb=64, vcpus=16, category="general_purpose"),
    "m8g.8xlarge.search": InstanceSpec(memory_gb=128, vcpus=32, category="general_purpose"),
    "m8g.12xlarge.search": InstanceSpec(memory_gb=192, vcpus=48, category="general_purpose"),
    "m8g.16xlarge.search": InstanceSpec(memory_gb=256, vcpus=64, category="general_purpose"),
    
    # M7g - General purpose, Graviton3
    "m7g.medium.search": InstanceSpec(memory_gb=4, vcpus=1, category="general_purpose"),
    "m7g.large.search": InstanceSpec(memory_gb=8, vcpus=2, category="general_purpose"),
    "m7g.xlarge.search": InstanceSpec(memory_gb=16, vcpus=4, category="general_purpose"),
    "m7g.2xlarge.search": InstanceSpec(memory_gb=32, vcpus=8, category="general_purpose"),
    "m7g.4xlarge.search": InstanceSpec(memory_gb=64, vcpus=16, category="general_purpose"),
    "m7g.8xlarge.search": InstanceSpec(memory_gb=128, vcpus=32, category="general_purpose"),
    "m7g.12xlarge.search": InstanceSpec(memory_gb=192, vcpus=48, category="general_purpose"),
    "m7g.16xlarge.search": InstanceSpec(memory_gb=256, vcpus=64, category="general_purpose"),
    
    # M7i - General purpose, Intel
    "m7i.large.search": InstanceSpec(memory_gb=8, vcpus=2, category="general_purpose"),
    "m7i.xlarge.search": InstanceSpec(memory_gb=16, vcpus=4, category="general_purpose"),
    "m7i.2xlarge.search": InstanceSpec(memory_gb=32, vcpus=8, category="general_purpose"),
    "m7i.4xlarge.search": InstanceSpec(memory_gb=64, vcpus=16, category="general_purpose"),
    "m7i.8xlarge.search": InstanceSpec(memory_gb=128, vcpus=32, category="general_purpose"),
    "m7i.12xlarge.search": InstanceSpec(memory_gb=192, vcpus=48, category="general_purpose"),
    "m7i.16xlarge.search": InstanceSpec(memory_gb=256, vcpus=64, category="general_purpose"),
    
    # M6g - General purpose, Graviton2
    "m6g.large.search": InstanceSpec(memory_gb=8, vcpus=2, category="general_purpose"),
    "m6g.xlarge.search": InstanceSpec(memory_gb=16, vcpus=4, category="general_purpose"),
    "m6g.2xlarge.search": InstanceSpec(memory_gb=32, vcpus=8, category="general_purpose"),
    "m6g.4xlarge.search": InstanceSpec(memory_gb=64, vcpus=16, category="general_purpose"),
    "m6g.8xlarge.search": InstanceSpec(memory_gb=128, vcpus=32, category="general_purpose"),
    "m6g.12xlarge.search": InstanceSpec(memory_gb=192, vcpus=48, category="general_purpose"),
    
    # M5 - General purpose (previous gen)
    "m5.large.search": InstanceSpec(memory_gb=8, vcpus=2, category="general_purpose"),
    "m5.xlarge.search": InstanceSpec(memory_gb=16, vcpus=4, category="general_purpose"),
    "m5.2xlarge.search": InstanceSpec(memory_gb=32, vcpus=8, category="general_purpose"),
    "m5.4xlarge.search": InstanceSpec(memory_gb=64, vcpus=16, category="general_purpose"),
    "m5.12xlarge.search": InstanceSpec(memory_gb=192, vcpus=48, category="general_purpose"),
    
    # M4 - General purpose (previous gen)
    "m4.large.search": InstanceSpec(memory_gb=8, vcpus=2, category="general_purpose"),
    "m4.xlarge.search": InstanceSpec(memory_gb=16, vcpus=4, category="general_purpose"),
    "m4.2xlarge.search": InstanceSpec(memory_gb=32, vcpus=8, category="general_purpose"),
    "m4.4xlarge.search": InstanceSpec(memory_gb=64, vcpus=16, category="general_purpose"),
    "m4.10xlarge.search": InstanceSpec(memory_gb=160, vcpus=40, category="general_purpose"),
    
    # M3 - General purpose (legacy)
    "m3.medium.search": InstanceSpec(memory_gb=3.75, vcpus=1, category="general_purpose"),
    "m3.large.search": InstanceSpec(memory_gb=7.5, vcpus=2, category="general_purpose"),
    "m3.xlarge.search": InstanceSpec(memory_gb=15, vcpus=4, category="general_purpose"),
    "m3.2xlarge.search": InstanceSpec(memory_gb=30, vcpus=8, category="general_purpose"),

    # ═══════════════════════════════════════════════════════════════════════════
    # Compute Optimized - High CPU-to-memory ratio
    # ═══════════════════════════════════════════════════════════════════════════
    
    # C8g - Compute optimized, Graviton4
    "c8g.large.search": InstanceSpec(memory_gb=4, vcpus=2, category="compute_optimized"),
    "c8g.xlarge.search": InstanceSpec(memory_gb=8, vcpus=4, category="compute_optimized"),
    "c8g.2xlarge.search": InstanceSpec(memory_gb=16, vcpus=8, category="compute_optimized"),
    "c8g.4xlarge.search": InstanceSpec(memory_gb=32, vcpus=16, category="compute_optimized"),
    "c8g.8xlarge.search": InstanceSpec(memory_gb=64, vcpus=32, category="compute_optimized"),
    "c8g.12xlarge.search": InstanceSpec(memory_gb=96, vcpus=48, category="compute_optimized"),
    "c8g.16xlarge.search": InstanceSpec(memory_gb=128, vcpus=64, category="compute_optimized"),
    
    # C7g - Compute optimized, Graviton3
    "c7g.large.search": InstanceSpec(memory_gb=4, vcpus=2, category="compute_optimized"),
    "c7g.xlarge.search": InstanceSpec(memory_gb=8, vcpus=4, category="compute_optimized"),
    "c7g.2xlarge.search": InstanceSpec(memory_gb=16, vcpus=8, category="compute_optimized"),
    "c7g.4xlarge.search": InstanceSpec(memory_gb=32, vcpus=16, category="compute_optimized"),
    "c7g.8xlarge.search": InstanceSpec(memory_gb=64, vcpus=32, category="compute_optimized"),
    "c7g.12xlarge.search": InstanceSpec(memory_gb=96, vcpus=48, category="compute_optimized"),
    "c7g.16xlarge.search": InstanceSpec(memory_gb=128, vcpus=64, category="compute_optimized"),
    
    # C7i - Compute optimized, Intel
    "c7i.large.search": InstanceSpec(memory_gb=4, vcpus=2, category="compute_optimized"),
    "c7i.xlarge.search": InstanceSpec(memory_gb=8, vcpus=4, category="compute_optimized"),
    "c7i.2xlarge.search": InstanceSpec(memory_gb=16, vcpus=8, category="compute_optimized"),
    "c7i.4xlarge.search": InstanceSpec(memory_gb=32, vcpus=16, category="compute_optimized"),
    "c7i.8xlarge.search": InstanceSpec(memory_gb=64, vcpus=32, category="compute_optimized"),
    "c7i.12xlarge.search": InstanceSpec(memory_gb=96, vcpus=48, category="compute_optimized"),
    "c7i.16xlarge.search": InstanceSpec(memory_gb=128, vcpus=64, category="compute_optimized"),
    
    # C6g - Compute optimized, Graviton2
    "c6g.large.search": InstanceSpec(memory_gb=4, vcpus=2, category="compute_optimized"),
    "c6g.xlarge.search": InstanceSpec(memory_gb=8, vcpus=4, category="compute_optimized"),
    "c6g.2xlarge.search": InstanceSpec(memory_gb=16, vcpus=8, category="compute_optimized"),
    "c6g.4xlarge.search": InstanceSpec(memory_gb=32, vcpus=16, category="compute_optimized"),
    "c6g.8xlarge.search": InstanceSpec(memory_gb=64, vcpus=32, category="compute_optimized"),
    "c6g.12xlarge.search": InstanceSpec(memory_gb=96, vcpus=48, category="compute_optimized"),
    
    # C5 - Compute optimized (previous gen)
    "c5.large.search": InstanceSpec(memory_gb=4, vcpus=2, category="compute_optimized"),
    "c5.xlarge.search": InstanceSpec(memory_gb=8, vcpus=4, category="compute_optimized"),
    "c5.2xlarge.search": InstanceSpec(memory_gb=16, vcpus=8, category="compute_optimized"),
    "c5.4xlarge.search": InstanceSpec(memory_gb=32, vcpus=16, category="compute_optimized"),
    "c5.9xlarge.search": InstanceSpec(memory_gb=72, vcpus=36, category="compute_optimized"),
    "c5.18xlarge.search": InstanceSpec(memory_gb=144, vcpus=72, category="compute_optimized"),
    
    # C4 - Compute optimized (previous gen)
    "c4.large.search": InstanceSpec(memory_gb=3.75, vcpus=2, category="compute_optimized"),
    "c4.xlarge.search": InstanceSpec(memory_gb=7.5, vcpus=4, category="compute_optimized"),
    "c4.2xlarge.search": InstanceSpec(memory_gb=15, vcpus=8, category="compute_optimized"),
    "c4.4xlarge.search": InstanceSpec(memory_gb=30, vcpus=16, category="compute_optimized"),
    "c4.8xlarge.search": InstanceSpec(memory_gb=60, vcpus=36, category="compute_optimized"),

    # ═══════════════════════════════════════════════════════════════════════════
    # Storage Optimized - High-performance local NVMe storage
    # ═══════════════════════════════════════════════════════════════════════════
    
    # I8g - Storage optimized, Graviton4
    "i8g.large.search": InstanceSpec(memory_gb=16, vcpus=2, category="storage_optimized", storage_gb=468),
    "i8g.xlarge.search": InstanceSpec(memory_gb=32, vcpus=4, category="storage_optimized", storage_gb=937),
    "i8g.2xlarge.search": InstanceSpec(memory_gb=64, vcpus=8, category="storage_optimized", storage_gb=1875),
    "i8g.4xlarge.search": InstanceSpec(memory_gb=128, vcpus=16, category="storage_optimized", storage_gb=3750),
    "i8g.8xlarge.search": InstanceSpec(memory_gb=256, vcpus=32, category="storage_optimized", storage_gb=7500),
    "i8g.12xlarge.search": InstanceSpec(memory_gb=384, vcpus=48, category="storage_optimized", storage_gb=11250),
    "i8g.16xlarge.search": InstanceSpec(memory_gb=512, vcpus=64, category="storage_optimized", storage_gb=15000),
    
    # I7i - Storage optimized, Intel
    "i7i.large.search": InstanceSpec(memory_gb=16, vcpus=2, category="storage_optimized", storage_gb=468),
    "i7i.xlarge.search": InstanceSpec(memory_gb=32, vcpus=4, category="storage_optimized", storage_gb=937.5),
    "i7i.2xlarge.search": InstanceSpec(memory_gb=64, vcpus=8, category="storage_optimized", storage_gb=1875),
    "i7i.4xlarge.search": InstanceSpec(memory_gb=128, vcpus=16, category="storage_optimized", storage_gb=3750),
    "i7i.8xlarge.search": InstanceSpec(memory_gb=256, vcpus=32, category="storage_optimized", storage_gb=7500),
    "i7i.12xlarge.search": InstanceSpec(memory_gb=384, vcpus=48, category="storage_optimized", storage_gb=11250),
    "i7i.16xlarge.search": InstanceSpec(memory_gb=512, vcpus=64, category="storage_optimized", storage_gb=15000),
    
    # I4i - Storage optimized, Intel
    "i4i.large.search": InstanceSpec(memory_gb=16, vcpus=2, category="storage_optimized", storage_gb=468),
    "i4i.xlarge.search": InstanceSpec(memory_gb=32, vcpus=4, category="storage_optimized", storage_gb=937),
    "i4i.2xlarge.search": InstanceSpec(memory_gb=64, vcpus=8, category="storage_optimized", storage_gb=1875),
    "i4i.4xlarge.search": InstanceSpec(memory_gb=128, vcpus=16, category="storage_optimized", storage_gb=3750),
    "i4i.8xlarge.search": InstanceSpec(memory_gb=256, vcpus=32, category="storage_optimized", storage_gb=7500),
    "i4i.12xlarge.search": InstanceSpec(memory_gb=384, vcpus=48, category="storage_optimized", storage_gb=11250),
    "i4i.16xlarge.search": InstanceSpec(memory_gb=512, vcpus=64, category="storage_optimized", storage_gb=15000),
    "i4i.24xlarge.search": InstanceSpec(memory_gb=768, vcpus=96, category="storage_optimized", storage_gb=22500),
    "i4i.32xlarge.search": InstanceSpec(memory_gb=1024, vcpus=128, category="storage_optimized", storage_gb=30000),
    
    # Im4gn - Storage optimized, Graviton2
    "im4gn.large.search": InstanceSpec(memory_gb=8, vcpus=2, category="storage_optimized", storage_gb=937),
    "im4gn.xlarge.search": InstanceSpec(memory_gb=16, vcpus=4, category="storage_optimized", storage_gb=1875),
    "im4gn.2xlarge.search": InstanceSpec(memory_gb=32, vcpus=8, category="storage_optimized", storage_gb=3750),
    "im4gn.4xlarge.search": InstanceSpec(memory_gb=64, vcpus=16, category="storage_optimized", storage_gb=7500),
    "im4gn.8xlarge.search": InstanceSpec(memory_gb=128, vcpus=32, category="storage_optimized", storage_gb=15000),
    "im4gn.16xlarge.search": InstanceSpec(memory_gb=256, vcpus=64, category="storage_optimized", storage_gb=30000),
    
    # I4g - Storage optimized, Graviton2 (previous gen)
    "i4g.large.search": InstanceSpec(memory_gb=16, vcpus=2, category="storage_optimized", storage_gb=468),
    "i4g.xlarge.search": InstanceSpec(memory_gb=32, vcpus=4, category="storage_optimized", storage_gb=937),
    "i4g.2xlarge.search": InstanceSpec(memory_gb=64, vcpus=8, category="storage_optimized", storage_gb=1875),
    "i4g.4xlarge.search": InstanceSpec(memory_gb=128, vcpus=16, category="storage_optimized", storage_gb=3750),
    "i4g.8xlarge.search": InstanceSpec(memory_gb=256, vcpus=32, category="storage_optimized", storage_gb=7500),
    "i4g.16xlarge.search": InstanceSpec(memory_gb=512, vcpus=64, category="storage_optimized", storage_gb=15000),
    
    # I3 - Storage optimized (previous gen)
    "i3.large.search": InstanceSpec(memory_gb=15.25, vcpus=2, category="storage_optimized", storage_gb=475),
    "i3.xlarge.search": InstanceSpec(memory_gb=30.5, vcpus=4, category="storage_optimized", storage_gb=950),
    "i3.2xlarge.search": InstanceSpec(memory_gb=61, vcpus=8, category="storage_optimized", storage_gb=1900),
    "i3.4xlarge.search": InstanceSpec(memory_gb=122, vcpus=16, category="storage_optimized", storage_gb=3800),
    "i3.8xlarge.search": InstanceSpec(memory_gb=244, vcpus=32, category="storage_optimized", storage_gb=7600),
    "i3.16xlarge.search": InstanceSpec(memory_gb=488, vcpus=64, category="storage_optimized", storage_gb=15200),
    
    # I2 - Storage optimized (legacy)
    "i2.xlarge.search": InstanceSpec(memory_gb=30.5, vcpus=4, category="storage_optimized", storage_gb=800),
    "i2.2xlarge.search": InstanceSpec(memory_gb=61, vcpus=8, category="storage_optimized", storage_gb=1600),
    
    # ═══════════════════════════════════════════════════════════════════════════
    # Burstable - Dev/test workloads
    # ═══════════════════════════════════════════════════════════════════════════
    
    # T3 - Burstable
    "t3.small.search": InstanceSpec(memory_gb=2, vcpus=2, category="burstable"),
    "t3.medium.search": InstanceSpec(memory_gb=4, vcpus=2, category="burstable"),
    
    # T2 - Burstable (legacy)
    "t2.micro.search": InstanceSpec(memory_gb=1, vcpus=1, category="burstable"),
    "t2.small.search": InstanceSpec(memory_gb=2, vcpus=1, category="burstable"),
    "t2.medium.search": InstanceSpec(memory_gb=4, vcpus=2, category="burstable"),
}


def get_instance_spec(instance_type: str) -> InstanceSpec | None:
    """Look up specs for an instance type. Returns None if not found."""
    return INSTANCE_TYPES.get(instance_type)


# ═══════════════════════════════════════════════════════════════════════════
# Instance generation upgrade mapping
# ═══════════════════════════════════════════════════════════════════════════

# Maps older family prefixes to their recommended newer-generation replacement.
# Key = old family, Value = (new family, short reason)
_GENERATION_UPGRADES: dict[str, tuple[str, str]] = {
    # Memory Optimized
    "r3": ("r7g", "R3 is a legacy generation — R7g (Graviton3) offers better price-performance"),
    "r4": ("r7g", "R4 is a previous generation — R7g (Graviton3) offers better price-performance"),
    "r5": ("r7g", "R5 is a previous generation — R7g (Graviton3) offers better price-performance"),
    "r6g": ("r7g", "R6g (Graviton2) can be upgraded to R7g (Graviton3) for improved performance"),
    "r6gd": ("r7gd", "R6gd (Graviton2) can be upgraded to R7gd (Graviton3) for improved performance"),
    # General Purpose
    "m3": ("m7g", "M3 is a legacy generation — M7g (Graviton3) offers better price-performance"),
    "m4": ("m7g", "M4 is a previous generation — M7g (Graviton3) offers better price-performance"),
    "m5": ("m7g", "M5 is a previous generation — M7g (Graviton3) offers better price-performance"),
    "m6g": ("m7g", "M6g (Graviton2) can be upgraded to M7g (Graviton3) for improved performance"),
    # Compute Optimized
    "c4": ("c7g", "C4 is a previous generation — C7g (Graviton3) offers better price-performance"),
    "c5": ("c7g", "C5 is a previous generation — C7g (Graviton3) offers better price-performance"),
    "c6g": ("c7g", "C6g (Graviton2) can be upgraded to C7g (Graviton3) for improved performance"),
    # Storage Optimized
    "i2": ("i4i", "I2 is a legacy generation — I4i offers significantly better storage performance"),
    "i3": ("i4i", "I3 is a previous generation — I4i offers better storage throughput and IOPS"),
    "i4g": ("i8g", "I4g can be upgraded to I8g (Graviton4) for improved storage performance"),
    "im4gn": ("i8g", "Im4gn can be upgraded to I8g (Graviton4) for improved storage performance"),
    # Burstable
    "t2": ("t3", "T2 is a legacy generation — T3 offers better baseline performance"),
    # OpenSearch Optimized
    "or1": ("or2", "OR1 can be upgraded to OR2 for ~26% higher indexing throughput"),
}

# For write-heavy workloads, map non-OR families to a suggested OR family
_WRITE_HEAVY_OR_SUGGESTIONS: dict[str, tuple[str, str]] = {
    "r": ("or2", "For write-heavy workloads, OpenSearch Optimized OR2 instances offer segment replication for higher indexing throughput"),
    "m": ("or2", "For write-heavy workloads, OpenSearch Optimized OR2 instances offer segment replication for higher indexing throughput"),
    "c": ("or2", "For write-heavy workloads, OpenSearch Optimized OR2 instances offer segment replication for higher indexing throughput"),
    "i": ("or2", "For write-heavy workloads, OpenSearch Optimized OR2 instances can improve indexing performance via segment replication"),
    "t": ("or2", "For write-heavy workloads, consider OpenSearch Optimized OR2 instances for production use"),
}


def _find_equivalent_size(target_family: str, current_size: str) -> str | None:
    """Find the equivalent instance size in the target family.

    E.g., if current is r5.xlarge.search, find r7g.xlarge.search.
    Falls back to the closest available size.
    """
    target_name = f"{target_family}.{current_size}.search"
    if target_name in INSTANCE_TYPES:
        return target_name

    # If exact size not available, find closest by memory
    current_spec = None
    for name, spec in INSTANCE_TYPES.items():
        if name == f"{target_family}.{current_size}.search":
            current_spec = spec
            break

    # Gather all sizes in target family
    family_instances = [
        (name, spec) for name, spec in INSTANCE_TYPES.items()
        if name.startswith(f"{target_family}.")
    ]
    if not family_instances:
        return None

    # Just return the first available in the family as a reference
    family_instances.sort(key=lambda x: x[1].memory_gb)
    return family_instances[0][0] if family_instances else None


def evaluate_instance_suggestion(
    instance_type: str | None,
    workload_profile: str = "balanced",
) -> list[dict]:
    """Evaluate the selected instance and return upgrade suggestions.

    Returns a list of suggestion dicts with keys:
    - type: "generation_upgrade" | "write_heavy_optimized"
    - suggested_family: the recommended family prefix
    - suggested_instance: a specific equivalent instance name (if found)
    - reason: human-readable explanation
    """
    if not instance_type:
        return []

    suggestions: list[dict] = []
    parts = instance_type.replace(".search", "").split(".")
    if len(parts) < 2:
        return []

    family = parts[0]  # e.g., "r5", "m6g", "c5"
    size = parts[1]    # e.g., "xlarge", "2xlarge"

    # 1. Check for generation upgrade
    if family in _GENERATION_UPGRADES:
        new_family, reason = _GENERATION_UPGRADES[family]
        suggested_instance = _find_equivalent_size(new_family, size)
        suggestions.append({
            "type": "generation_upgrade",
            "suggested_family": new_family,
            "suggested_instance": suggested_instance,
            "reason": reason,
        })

    # 2. For write-heavy workloads, suggest OR instances if not already using one
    if workload_profile == "write-heavy" and not family.startswith(("or", "om", "oi")):
        # Determine the letter prefix for mapping (r, m, c, i, t)
        letter_prefix = family.rstrip("0123456789gdi")
        if letter_prefix in _WRITE_HEAVY_OR_SUGGESTIONS:
            or_family, reason = _WRITE_HEAVY_OR_SUGGESTIONS[letter_prefix]
            suggested_instance = _find_equivalent_size(or_family, size)
            suggestions.append({
                "type": "write_heavy_optimized",
                "suggested_family": or_family,
                "suggested_instance": suggested_instance,
                "reason": reason,
            })

    return suggestions


def get_instance_type_names() -> list[str]:
    """Return sorted list of all known instance type names."""
    return sorted(INSTANCE_TYPES.keys())


def get_instance_families() -> dict[str, list[str]]:
    """Return instance types grouped by family (e.g., r7g, m6g)."""
    families: dict[str, list[str]] = {}
    for name in sorted(INSTANCE_TYPES.keys()):
        family = name.split(".")[0]
        families.setdefault(family, []).append(name)
    return families


def get_instance_types_by_category() -> dict[str, list[str]]:
    """Return instance types grouped by category for the UI dropdown."""
    result: dict[str, list[str]] = {}
    for name, spec in INSTANCE_TYPES.items():
        result.setdefault(spec.category, []).append(name)
    # Sort within each category
    for cat in result:
        result[cat].sort()
    return result
