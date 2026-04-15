from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator


class RolloverConfig(BaseModel):
    size_gb: Optional[float] = Field(None, gt=0)
    age_days: Optional[int] = Field(None, gt=0)


class RecommendationRequest(BaseModel):
    data_size_gb: float = Field(..., gt=0)
    num_data_nodes: int = Field(..., gt=0)
    memory_per_node_gb: float = Field(..., gt=0)
    instance_type: Optional[str] = None
    storage_per_node_gb: Optional[float] = Field(None, gt=0)
    num_azs: int = Field(default=1, ge=1, le=3)
    workload_profile: Literal["read-heavy", "write-heavy", "balanced"] = "balanced"
    retention_period_days: int = Field(..., gt=0)
    rollover_enabled: bool = False
    rollover_config: Optional[RolloverConfig] = None

    @model_validator(mode="after")
    def validate_instance_type(self) -> "RecommendationRequest":
        if self.instance_type:
            from backend.instance_types import get_instance_spec
            spec = get_instance_spec(self.instance_type)
            if spec is None:
                raise ValueError(f"Unknown instance type: {self.instance_type}")
            # Override memory_per_node_gb with the actual spec
            self.memory_per_node_gb = spec.memory_gb
        return self

    @model_validator(mode="after")
    def validate_node_az_distribution(self) -> "RecommendationRequest":
        # Allow uneven distribution but the engine will generate a warning
        return self

    @model_validator(mode="after")
    def validate_rollover_config(self) -> "RecommendationRequest":
        if self.rollover_enabled:
            if self.rollover_config is None:
                raise ValueError(
                    "rollover_config must be provided when rollover is enabled"
                )
            if (
                self.rollover_config.size_gb is None
                and self.rollover_config.age_days is None
            ):
                raise ValueError(
                    "At least one rollover threshold (size_gb or age_days) must be set when rollover is enabled"
                )
        return self


class InstanceSuggestion(BaseModel):
    """Suggestion to upgrade instance type (newer gen or write-heavy optimized)."""
    suggestion_type: str  # "generation_upgrade" | "write_heavy_optimized"
    suggested_family: str
    suggested_instance: Optional[str] = None
    reason: str


class HardwareSuggestion(BaseModel):
    suggested_num_data_nodes: int
    suggested_instance_type: Optional[str] = None
    suggested_memory_per_node_gb: float
    jvm_heap_per_node_gb: float
    total_cluster_heap_gb: float
    resulting_primary_shards: int
    resulting_shard_size_gb: float
    reason: str
    resource_changes: list[str] = []
    requires_testing: bool = False


class RolloverStrategySuggestion(BaseModel):
    strategy_type: Literal["size", "age"]
    threshold_value: float
    threshold_unit: str
    resulting_primary_shards: int
    resulting_shard_size_gb: float
    explanation: str


class RecommendationResponse(BaseModel):
    primary_shards: int
    replicas: int
    projected_shard_size_gb: float
    jvm_heap_per_node_gb: float
    total_cluster_heap_gb: float
    explanation: str
    warnings: list[str]
    hardware_suggestions: list[HardwareSuggestion]
    hardware_suggestion_reason: Optional[str] = None  # "out_of_range" | "suboptimal" | None
    rollover_strategy_suggestion: RolloverStrategySuggestion
    instance_suggestions: list[InstanceSuggestion] = []


# ═══════════════════════════════════════════════════════════════════════════
# Multi-Index Support
# ═══════════════════════════════════════════════════════════════════════════


class IndexConfig(BaseModel):
    """Configuration for a single index in a multi-index request."""
    name: str = Field(..., min_length=1)
    data_size_gb: float = Field(..., gt=0)
    retention_period_days: int = Field(default=1, gt=0)
    rollover_enabled: bool = False
    rollover_config: Optional[RolloverConfig] = None

    @model_validator(mode="after")
    def validate_rollover_config(self) -> "IndexConfig":
        if self.rollover_enabled:
            if self.rollover_config is None:
                raise ValueError(
                    f"Index '{self.name}': rollover_config must be provided when rollover is enabled"
                )
            if (
                self.rollover_config.size_gb is None
                and self.rollover_config.age_days is None
            ):
                raise ValueError(
                    f"Index '{self.name}': At least one rollover threshold must be set"
                )
        return self


class ClusterConfig(BaseModel):
    """Shared cluster-level configuration for multi-index requests."""
    num_data_nodes: int = Field(..., gt=0)
    memory_per_node_gb: float = Field(..., gt=0)
    instance_type: Optional[str] = None
    storage_per_node_gb: Optional[float] = Field(None, gt=0)
    num_azs: int = Field(default=1, ge=1, le=3)
    workload_profile: Literal["read-heavy", "write-heavy", "balanced"] = "balanced"
    rollover_preference: Optional[Literal["time", "size"]] = None

    @model_validator(mode="after")
    def validate_instance_type(self) -> "ClusterConfig":
        if self.instance_type:
            from backend.instance_types import get_instance_spec
            spec = get_instance_spec(self.instance_type)
            if spec is None:
                raise ValueError(f"Unknown instance type: {self.instance_type}")
            self.memory_per_node_gb = spec.memory_gb
        return self

    @model_validator(mode="after")
    def validate_node_az_distribution(self) -> "ClusterConfig":
        # Allow uneven distribution but the engine will generate a warning
        return self


class MultiIndexRequest(BaseModel):
    """Request for multi-index sharding recommendations."""
    cluster: ClusterConfig
    indices: list[IndexConfig] = Field(..., min_length=1)


class IndexRecommendation(BaseModel):
    """Recommendation for a single index."""
    index_name: str
    primary_shards: int
    replicas: int
    total_shards: int
    projected_shard_size_gb: float
    daily_ingest_gb: Optional[float] = None
    explanation: str
    warnings: list[str]
    rollover_strategy_suggestion: Optional[RolloverStrategySuggestion] = None
    alternate_rollover_suggestion: Optional[RolloverStrategySuggestion] = None


class ClusterSummary(BaseModel):
    """Cluster-wide summary across all indices."""
    total_primary_shards: int
    total_shards: int
    total_data_gb: float
    shards_per_node: float
    jvm_heap_per_node_gb: float
    total_cluster_heap_gb: float
    cluster_warnings: list[str]
    node_shard_distribution: list[int]  # shards per node for diagram
    instance_suggestions: list[InstanceSuggestion] = []


class MultiIndexResponse(BaseModel):
    """Response for multi-index sharding recommendations."""
    indices: list[IndexRecommendation]
    cluster_summary: ClusterSummary
