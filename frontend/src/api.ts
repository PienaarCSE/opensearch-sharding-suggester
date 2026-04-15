import type { FormState, RecommendationResponse, IndexConfig, MultiIndexResponse } from './types';

export class APIError extends Error {
  constructor(
    message: string,
    public readonly status?: number,
    public readonly details?: unknown
  ) {
    super(message);
    this.name = 'APIError';
  }
}

function buildRequestBody(form: FormState): Record<string, unknown> {
  const isRolling = form.indexMode === 'rolling';
  const retentionDays = isRolling ? parseInt(form.retentionPeriodDays, 10) : 1;
  const dailyIngest = isRolling ? parseFloat(form.dailyIngestGb) : 0;
  const dataSizeGb = isRolling
    ? dailyIngest * retentionDays
    : parseFloat(form.dataSizeGb);

  const body: Record<string, unknown> = {
    data_size_gb: dataSizeGb,
    num_data_nodes: parseInt(form.numDataNodes, 10),
    memory_per_node_gb: parseFloat(form.memoryPerNodeGb),
    num_azs: parseInt(form.numAzs, 10),
    workload_profile: form.workloadProfile,
    retention_period_days: retentionDays,
    rollover_enabled: isRolling,
    rollover_config: null,
  };

  if (form.instanceType) {
    body.instance_type = form.instanceType;
  }

  if (form.storagePerNodeGb) {
    body.storage_per_node_gb = parseFloat(form.storagePerNodeGb);
  }

  if (isRolling) {
    const sizeGb = form.rolloverSizeGb ? parseFloat(form.rolloverSizeGb) : null;
    const ageDays = form.rolloverAgeDays ? parseInt(form.rolloverAgeDays, 10) : null;
    // If user specified thresholds, use them; otherwise let backend suggest
    if (sizeGb || ageDays) {
      body.rollover_config = { size_gb: sizeGb, age_days: ageDays };
    } else {
      // Default: use daily volume as size threshold so backend can compute
      body.rollover_config = { size_gb: dailyIngest, age_days: 1 };
    }
  }

  return body;
}

export async function fetchRecommendation(form: FormState): Promise<RecommendationResponse> {
  let res: Response;

  try {
    res = await fetch('/api/recommend', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(buildRequestBody(form)),
    });
  } catch {
    throw new APIError('Unable to reach the server. Please check your connection and try again.');
  }

  if (res.status === 422) {
    const errorData = await res.json().catch(() => null);
    const detail = errorData?.detail;
    const message = Array.isArray(detail)
      ? detail.map((d: { msg?: string }) => d.msg ?? JSON.stringify(d)).join('; ')
      : 'Validation error: please check your inputs.';
    throw new APIError(message, 422, detail);
  }

  if (res.status >= 500) {
    throw new APIError('An unexpected error occurred. Please try again later.', res.status);
  }

  if (!res.ok) {
    throw new APIError(`Server error: ${res.status}`, res.status);
  }

  return await res.json();
}


interface ClusterFormConfig {
  numDataNodes: string;
  instanceType: string;
  memoryPerNodeGb: string;
  numAzs: string;
  workloadProfile: string;
  storagePerNodeGb: string;
  rolloverPreference?: string;
}

export async function fetchMultiIndexRecommendation(
  cluster: ClusterFormConfig,
  indices: IndexConfig[]
): Promise<MultiIndexResponse> {
  const body: Record<string, unknown> = {
    cluster: {
      num_data_nodes: parseInt(cluster.numDataNodes, 10),
      memory_per_node_gb: parseFloat(cluster.memoryPerNodeGb),
      num_azs: parseInt(cluster.numAzs, 10),
      workload_profile: cluster.workloadProfile,
      ...(cluster.instanceType ? { instance_type: cluster.instanceType } : {}),
      ...(cluster.storagePerNodeGb ? { storage_per_node_gb: parseFloat(cluster.storagePerNodeGb) } : {}),
      ...(cluster.rolloverPreference && cluster.rolloverPreference !== 'auto' ? { rollover_preference: cluster.rolloverPreference } : {}),
    },
    indices: indices.map((idx) => {
      const isRolling = idx.indexMode === 'rolling';
      const daily = isRolling && idx.dailyIngestGb ? parseFloat(idx.dailyIngestGb) : 0;
      const retention = isRolling && idx.retentionPeriodDays ? parseInt(idx.retentionPeriodDays, 10) : 1;
      const dataSizeGb = isRolling && daily > 0 && retention > 0
        ? daily * retention
        : parseFloat(idx.dataSizeGb) || 1;

      const entry: Record<string, unknown> = {
        name: idx.name,
        data_size_gb: dataSizeGb,
        retention_period_days: Math.max(1, retention || 1),
        rollover_enabled: isRolling && daily > 0,
        rollover_config: null,
      };

      if (isRolling && daily > 0) {
        const sizeGb = idx.rolloverSizeGb ? parseFloat(idx.rolloverSizeGb) : null;
        const ageDays = idx.rolloverAgeDays ? parseInt(idx.rolloverAgeDays, 10) : null;
        if (sizeGb || ageDays) {
          entry.rollover_config = { size_gb: sizeGb, age_days: ageDays };
        } else {
          entry.rollover_config = { size_gb: daily, age_days: 1 };
        }
      }

      return entry;
    }),
  };

  let res: Response;
  try {
    res = await fetch('/api/recommend-multi', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
  } catch {
    throw new APIError('Unable to reach the server.');
  }

  if (res.status === 422) {
    const errorData = await res.json().catch(() => null);
    const detail = errorData?.detail;
    const message = Array.isArray(detail)
      ? detail.map((d: { msg?: string }) => d.msg ?? JSON.stringify(d)).join('; ')
      : 'Validation error: please check your inputs.';
    throw new APIError(message, 422, detail);
  }

  if (!res.ok) {
    throw new APIError(`Server error: ${res.status}`, res.status);
  }

  return await res.json();
}


export interface ParsedIndexPattern {
  pattern: string;
  index_count: number;
  total_size_gb: number;
  avg_index_size_gb: number;
  min_date: string | null;
  max_date: string | null;
  span_days: number | null;
  avg_daily_ingest_gb: number | null;
  primary_shards: number;
  replicas: number;
}

export async function parseCatIndices(rawText: string): Promise<ParsedIndexPattern[]> {
  let res: Response;
  try {
    res = await fetch('/api/parse-cat-indices', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ raw_text: rawText }),
    });
  } catch {
    throw new APIError('Unable to reach the server.');
  }

  if (!res.ok) {
    throw new APIError(`Server error: ${res.status}`, res.status);
  }

  return await res.json();
}


export interface ParsedISMPolicy {
  policy_id: string;
  rollover_size_gb: number | null;
  rollover_age_days: number | null;
  rollover_doc_count: number | null;
  retention_days: number | null;
  index_patterns: string[];
}

export async function parseISMPolicy(rawText: string): Promise<ParsedISMPolicy[]> {
  let res: Response;
  try {
    res = await fetch('/api/parse-ism-policy', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ raw_text: rawText }),
    });
  } catch {
    throw new APIError('Unable to reach the server.');
  }

  if (!res.ok) {
    throw new APIError(`Server error: ${res.status}`, res.status);
  }

  return await res.json();
}
