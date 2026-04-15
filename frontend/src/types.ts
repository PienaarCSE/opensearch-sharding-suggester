export interface InstanceTypeInfo {
  name: string;
  memory_gb: number;
  vcpus: number;
  storage_gb: number | null;
}

export interface HardwareSuggestion {
  suggested_num_data_nodes: number;
  suggested_instance_type: string | null;
  suggested_memory_per_node_gb: number;
  jvm_heap_per_node_gb: number;
  total_cluster_heap_gb: number;
  resulting_primary_shards: number;
  resulting_shard_size_gb: number;
  reason: string;
  resource_changes: string[];
  requires_testing: boolean;
}

export interface RolloverStrategySuggestion {
  strategy_type: "size" | "age";
  threshold_value: number;
  threshold_unit: string;
  resulting_primary_shards: number;
  resulting_shard_size_gb: number;
  explanation: string;
}

export interface InstanceSuggestion {
  suggestion_type: string;
  suggested_family: string;
  suggested_instance: string | null;
  reason: string;
}

export interface RecommendationResponse {
  primary_shards: number;
  replicas: number;
  projected_shard_size_gb: number;
  jvm_heap_per_node_gb: number;
  total_cluster_heap_gb: number;
  explanation: string;
  warnings: string[];
  hardware_suggestions: HardwareSuggestion[];
  hardware_suggestion_reason: string | null;
  rollover_strategy_suggestion: RolloverStrategySuggestion;
  instance_suggestions: InstanceSuggestion[];
}

export type IndexMode = "static" | "rolling";

export interface FormState {
  indexMode: IndexMode;
  // Static mode: total index size
  dataSizeGb: string;
  // Rolling mode: daily ingest volume
  dailyIngestGb: string;
  retentionPeriodDays: string;
  // Common fields
  numDataNodes: string;
  instanceType: string;
  memoryPerNodeGb: string;
  numAzs: string;
  workloadProfile: "read-heavy" | "write-heavy" | "balanced";
  // Rolling mode: optional user-specified rollover thresholds
  rolloverSizeGb: string;
  rolloverAgeDays: string;
  // Optional storage per node
  storagePerNodeGb: string;
}


// ═══════════════════════════════════════════════════════════════════════════
// Multi-Index Types
// ═══════════════════════════════════════════════════════════════════════════

export interface IndexConfig {
  id: string; // client-side only, for React keys
  name: string;
  indexMode: IndexMode;
  dataSizeGb: string;
  dailyIngestGb: string;
  retentionPeriodDays: string;
  rolloverSizeGb: string;
  rolloverAgeDays: string;
}

export interface IndexRecommendation {
  index_name: string;
  primary_shards: number;
  replicas: number;
  total_shards: number;
  projected_shard_size_gb: number;
  daily_ingest_gb: number | null;
  explanation: string;
  warnings: string[];
  rollover_strategy_suggestion: RolloverStrategySuggestion | null;
  alternate_rollover_suggestion: RolloverStrategySuggestion | null;
}

export interface ClusterSummary {
  total_primary_shards: number;
  total_shards: number;
  total_data_gb: number;
  shards_per_node: number;
  jvm_heap_per_node_gb: number;
  total_cluster_heap_gb: number;
  cluster_warnings: string[];
  node_shard_distribution: number[];
  instance_suggestions: InstanceSuggestion[];
}

export interface MultiIndexResponse {
  indices: IndexRecommendation[];
  cluster_summary: ClusterSummary;
}
