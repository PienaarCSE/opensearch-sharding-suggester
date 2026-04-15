import { useState, useEffect } from 'react';
import type { IndexConfig, InstanceTypeInfo, MultiIndexResponse, RolloverStrategySuggestion } from '../types';
import { fetchMultiIndexRecommendation, APIError, type ParsedIndexPattern, type ParsedISMPolicy } from '../api';
import { InstanceSuggestions } from './InstanceSuggestions';
import { CatIndicesUpload } from './CatIndicesUpload';
import { ISMPolicyUpload } from './ISMPolicyUpload';
import { InstanceTypeSelector } from './InstanceTypeSelector';

let nextId = 1;
function makeIndex(indexNumber: number): IndexConfig {
  return {
    id: String(nextId++),
    name: `index-${indexNumber}`,
    indexMode: 'static',
    dataSizeGb: '',
    dailyIngestGb: '',
    retentionPeriodDays: '',
    rolloverSizeGb: '',
    rolloverAgeDays: '',
  };
}

export function MultiIndexCalculator() {
  const [indices, setIndices] = useState<IndexConfig[]>([makeIndex(1)]);
  const [parsedPatterns, setParsedPatterns] = useState<ParsedIndexPattern[]>([]);
  const [cluster, setCluster] = useState({
    numDataNodes: '',
    instanceType: '',
    memoryPerNodeGb: '',
    numAzs: '1',
    workloadProfile: 'balanced',
    storagePerNodeGb: '',
    rolloverPreference: 'auto' as 'auto' | 'time' | 'size',
  });
  const [instanceTypes, setInstanceTypes] = useState<Record<string, Record<string, InstanceTypeInfo[]>>>({});
  const [result, setResult] = useState<MultiIndexResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch('/api/instance-types')
      .then((r) => r.json())
      .then((d) => setInstanceTypes(d))
      .catch(() => {});
  }, []);

  const updateCluster = (field: string, value: string) => {
    setCluster((prev) => {
      const next = { ...prev, [field]: value };
      if (field === 'instanceType' && value) {
        for (const families of Object.values(instanceTypes)) {
          let found = false;
          for (const types of Object.values(families)) {
            const match = types.find((t) => t.name === value);
            if (match) {
              next.memoryPerNodeGb = String(match.memory_gb);
              if (match.storage_gb) next.storagePerNodeGb = String(match.storage_gb);
              else next.storagePerNodeGb = '';
              found = true;
              break;
            }
          }
          if (found) break;
        }
      }
      if (field === 'instanceType' && !value) {
        next.memoryPerNodeGb = '';
        next.storagePerNodeGb = '';
      }
      return next;
    });
  };

  const selectedHasFixedStorage = (() => {
    if (!cluster.instanceType) return false;
    for (const families of Object.values(instanceTypes)) {
      for (const types of Object.values(families)) {
        const m = types.find((t) => t.name === cluster.instanceType);
        if (m) return m.storage_gb !== null;
      }
    }
    return false;
  })();

  const updateIndex = (id: string, field: keyof IndexConfig, value: string) => {
    setIndices((prev) =>
      prev.map((idx) => (idx.id === id ? { ...idx, [field]: value } : idx))
    );
  };

  const addIndex = () => setIndices((prev) => [...prev, makeIndex(prev.length + 1)]);
  const removeIndex = (id: string) => {
    if (indices.length > 1) {
      setIndices((prev) => prev.filter((idx) => idx.id !== id));
    }
  };

  const handleCatImport = (patterns: ParsedIndexPattern[]) => {
    const newIndices: IndexConfig[] = patterns
      .filter((p) => p.total_size_gb > 0)
      .map((p) => {
        const hasDaily = p.avg_daily_ingest_gb != null && p.avg_daily_ingest_gb > 0;
        const retention = p.span_days && p.span_days > 0 ? p.span_days : 30;

        // Patterns with multiple indices but no dates are numeric rollover
        // (e.g., device-day-000001, device-day-000002). Treat as rolling
        // with the average index size as the per-rollover volume.
        const isNumericRollover = !hasDaily && p.index_count > 1;

        if (hasDaily) {
          // Date-based rolling index — use daily ingest
          return {
            id: String(nextId++),
            name: p.pattern,
            indexMode: 'rolling' as const,
            dataSizeGb: '',
            dailyIngestGb: String(Math.round(p.avg_daily_ingest_gb! * 100) / 100),
            retentionPeriodDays: String(retention),
            rolloverSizeGb: '',
            rolloverAgeDays: '',
          };
        } else if (isNumericRollover) {
          // Numeric rollover — use average index size as the per-index volume
          // Set as rolling with avg size as "daily" ingest (each rollover ≈ 1 period)
          return {
            id: String(nextId++),
            name: p.pattern,
            indexMode: 'rolling' as const,
            dataSizeGb: '',
            dailyIngestGb: String(Math.round(p.avg_index_size_gb * 100) / 100),
            retentionPeriodDays: String(p.index_count),
            rolloverSizeGb: '',
            rolloverAgeDays: '',
          };
        } else {
          // Single static index
          return {
            id: String(nextId++),
            name: p.pattern,
            indexMode: 'static' as const,
            dataSizeGb: String(Math.round(p.total_size_gb * 100) / 100),
            dailyIngestGb: '',
            retentionPeriodDays: '',
            rolloverSizeGb: '',
            rolloverAgeDays: '',
          };
        }
      });
    if (newIndices.length > 0) {
      setIndices(newIndices);
      setParsedPatterns(patterns.filter((p) => p.total_size_gb > 0));
    }
  };

  const handleISMImport = (policies: ParsedISMPolicy[]) => {
    if (policies.length === 0) return;

    // Match ISM policies to imported index patterns using glob matching.
    // For each index, find the ISM policy whose index_patterns match,
    // then recalculate daily ingest as total_size / retention_days.
    setIndices((prev) =>
      prev.map((idx) => {
        // Find matching ISM policy by glob pattern
        const matchingPolicy = policies.find((p) =>
          p.index_patterns.some((glob) => {
            // Convert glob to simple prefix match (e.g., "user-day-*" matches "user-day")
            const prefix = glob.replace(/\*.*$/, '');
            return idx.name.startsWith(prefix) || (idx.name + '-').startsWith(prefix);
          })
        );

        if (!matchingPolicy) return idx;

        // Find the parsed pattern data for this index to get total_size_gb
        const patternData = parsedPatterns.find((p) => p.pattern === idx.name);
        const totalSizeGb = patternData?.total_size_gb ?? 0;

        // Calculate daily ingest: total data / retention period from ISM
        const retentionDays = matchingPolicy.retention_days ?? 30;
        const dailyIngest = totalSizeGb > 0 && retentionDays > 0
          ? Math.round((totalSizeGb / retentionDays) * 100) / 100
          : 0;

        return {
          ...idx,
          indexMode: 'rolling' as const,
          dailyIngestGb: dailyIngest > 0 ? String(dailyIngest) : idx.dailyIngestGb,
          retentionPeriodDays: String(Math.round(retentionDays)),
          rolloverSizeGb: matchingPolicy.rollover_size_gb != null ? String(matchingPolicy.rollover_size_gb) : idx.rolloverSizeGb,
          rolloverAgeDays: matchingPolicy.rollover_age_days != null ? String(Math.round(matchingPolicy.rollover_age_days)) : idx.rolloverAgeDays,
        };
      })
    );
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const data = await fetchMultiIndexRecommendation(cluster, indices);
      setResult(data);
    } catch (err) {
      setError(err instanceof APIError ? err.message : 'An error occurred.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="multi-index-calculator">
      <CatIndicesUpload onImport={handleCatImport} />
      <ISMPolicyUpload onImport={handleISMImport} />
      <form onSubmit={handleSubmit} className="mi-form-full">
          <div className="mi-cluster-config">
            <h3>Cluster Configuration</h3>
            <div className="mi-cluster-fields">
              <div className="form-group">
                <label>Data Nodes</label>
                <input
                  type="number"
                  min="1"
                  value={cluster.numDataNodes}
                  onChange={(e) => updateCluster('numDataNodes', e.target.value)}
                  required
                />
              </div>
              <div className="form-group">
                <label>AZs</label>
                <select value={cluster.numAzs} onChange={(e) => updateCluster('numAzs', e.target.value)}>
                  <option value="1">1</option>
                  <option value="2">2</option>
                  <option value="3">3</option>
                </select>
              </div>
              <div className="form-group">
                <InstanceTypeSelector
                  value={cluster.instanceType}
                  onChange={(v) => updateCluster('instanceType', v)}
                  instanceTypes={instanceTypes}
                  required
                />
              </div>
              <div className="form-group">
                <label>Workload</label>
                <select
                  value={cluster.workloadProfile}
                  onChange={(e) => updateCluster('workloadProfile', e.target.value)}
                >
                  <option value="balanced">Balanced</option>
                  <option value="read-heavy">Read-Heavy</option>
                  <option value="write-heavy">Write-Heavy</option>
                </select>
              </div>
              <div className="form-group">
                <label>Storage/Node (GB)</label>
                <input
                  type="number"
                  min="0"
                  value={cluster.storagePerNodeGb}
                  onChange={(e) => updateCluster('storagePerNodeGb', e.target.value)}
                  disabled={selectedHasFixedStorage}
                  placeholder={selectedHasFixedStorage ? '' : 'optional'}
                />
              </div>
              <div className="form-group">
                <label>Rollover Preference</label>
                <select
                  value={cluster.rolloverPreference}
                  onChange={(e) => updateCluster('rolloverPreference', e.target.value)}
                >
                  <option value="auto">Auto (best fit)</option>
                  <option value="time">Prefer time-based</option>
                  <option value="size">Prefer size-based</option>
                </select>
              </div>
            </div>
          </div>

          <div className="mi-indices-header">
            <h3>Indices ({indices.length})</h3>
            <button type="button" className="mi-add-btn" onClick={addIndex}>+ Add Index</button>
          </div>

          <div className="mi-indices-list">
            {indices.map((idx) => {
              const isRolling = idx.indexMode === 'rolling';
              return (
                <div key={idx.id} className="mi-index-card">
                  <div className="mi-index-card-header">
                    <input
                      className="mi-index-name"
                      value={idx.name}
                      onChange={(e) => updateIndex(idx.id, 'name', e.target.value)}
                      placeholder="Index name"
                    />
                    <div className="mi-index-mode-toggle">
                      <button
                        type="button"
                        className={`mi-mode-btn ${!isRolling ? 'mi-mode-active' : ''}`}
                        onClick={() => updateIndex(idx.id, 'indexMode', 'static')}
                      >Static</button>
                      <button
                        type="button"
                        className={`mi-mode-btn ${isRolling ? 'mi-mode-active' : ''}`}
                        onClick={() => updateIndex(idx.id, 'indexMode', 'rolling')}
                      >Rolling</button>
                    </div>
                    {indices.length > 1 && (
                      <button type="button" className="mi-remove-btn" onClick={() => removeIndex(idx.id)}>✕</button>
                    )}
                  </div>
                  <div className="mi-index-fields">
                    {!isRolling ? (
                      <div className="form-group">
                        <label>Index Size (GB)</label>
                        <input
                          type="number"
                          step="any"
                          min="0"
                          value={idx.dataSizeGb}
                          onChange={(e) => updateIndex(idx.id, 'dataSizeGb', e.target.value)}
                          required
                        />
                        <div className="form-hint">Not sure? See the <em>Best Practices</em> tab.</div>
                      </div>
                    ) : (
                      <>
                        <div className="form-group">
                          <label>Daily Ingest (GB)</label>
                          <input
                            type="number"
                            step="any"
                            min="0"
                            value={idx.dailyIngestGb}
                            onChange={(e) => updateIndex(idx.id, 'dailyIngestGb', e.target.value)}
                            placeholder="e.g. 50"
                          />
                          <div className="form-hint">Not sure? Use <em>Import from _cat/indices</em> above to calculate automatically.</div>
                        </div>
                        <div className="form-group">
                          <label>Retention (days)</label>
                          <input
                            type="number"
                            min="1"
                            value={idx.retentionPeriodDays}
                            onChange={(e) => updateIndex(idx.id, 'retentionPeriodDays', e.target.value)}
                            placeholder="e.g. 30"
                          />
                        </div>
                        <div className="form-group">
                          <label>Rollover Size (GB)</label>
                          <input
                            type="number"
                            step="any"
                            min="0"
                            value={idx.rolloverSizeGb}
                            onChange={(e) => updateIndex(idx.id, 'rolloverSizeGb', e.target.value)}
                            placeholder="auto"
                          />
                        </div>
                        <div className="form-group">
                          <label>Rollover Age (days)</label>
                          <input
                            type="number"
                            min="1"
                            value={idx.rolloverAgeDays}
                            onChange={(e) => updateIndex(idx.id, 'rolloverAgeDays', e.target.value)}
                            placeholder="auto"
                          />
                        </div>
                      </>
                    )}
                  </div>
                </div>
              );
            })}
          </div>

          <button type="submit" className="submit-btn" disabled={loading}>
            {loading ? 'Calculating...' : 'Calculate All'}
          </button>
        </form>

      <div className="app-results">
        {loading && <div className="loading">Calculating...</div>}
        {error && <div className="error">{error}</div>}
        {result && <MultiIndexResults result={result} />}
      </div>
    </div>
  );
}


// Color palette for index shards in the diagram
const INDEX_COLORS = [
  '#6366f1', '#f59e0b', '#10b981', '#ef4444', '#8b5cf6',
  '#ec4899', '#14b8a6', '#f97316', '#06b6d4', '#84cc16',
];

function MultiIndexResults({ result }: { result: MultiIndexResponse }) {
  const { indices, cluster_summary: cs } = result;

  const handleDownload = () => {
    const style = document.createElement('style');
    style.id = 'mi-results-print-style';
    style.textContent = `
      @media print {
        body * { visibility: hidden; }
        .mi-results, .mi-results * { visibility: visible; }
        .mi-results { position: absolute; left: 0; top: 0; width: 100%; }
        .bp-download-btn, .results-download-btn { display: none !important; }
        .app h1, .app-tabs, .app-left { display: none !important; }
      }
    `;
    document.head.appendChild(style);
    window.print();
    setTimeout(() => {
      const el = document.getElementById('mi-results-print-style');
      if (el) el.remove();
    }, 1000);
  };

  return (
    <div className="mi-results">
      <div className="results-header-row">
        <h2>Results</h2>
        <button className="results-download-btn" onClick={handleDownload}>📄 Download as PDF</button>
      </div>

      {/* Per-index results */}
      {indices.map((idx, i) => (
        <div key={idx.index_name} className="mi-index-result">
          <div className="mi-index-result-header">
            <span
              className="mi-index-color-dot"
              style={{ background: INDEX_COLORS[i % INDEX_COLORS.length] }}
            />
            <h3>{idx.index_name}</h3>
          </div>
          <p className="mi-index-explanation">{idx.explanation}</p>
          <div className="mi-index-metrics">
            {idx.daily_ingest_gb != null && (
              <div className="mi-metric">
                <span className="mi-metric-label">Avg Daily Ingest</span>
                <span className="mi-metric-value">{idx.daily_ingest_gb.toFixed(1)} GB</span>
              </div>
            )}
            <div className="mi-metric">
              <span className="mi-metric-label">Primary</span>
              <span className="mi-metric-value">{idx.primary_shards}</span>
            </div>
            <div className="mi-metric">
              <span className="mi-metric-label">Replicas</span>
              <span className="mi-metric-value">{idx.replicas}</span>
            </div>
            <div className="mi-metric">
              <span className="mi-metric-label">Total Shards</span>
              <span className="mi-metric-value">{idx.total_shards}</span>
            </div>
            <div className="mi-metric">
              <span className="mi-metric-label">Shard Size</span>
              <span className="mi-metric-value">{idx.projected_shard_size_gb.toFixed(1)} GB</span>
            </div>
          </div>
          {idx.warnings.length > 0 && (
            <div className="mi-index-warnings">
              {idx.warnings.map((w, j) => (
                <div key={j} className="warning-item"><span className="warning-icon">⚠</span>{w}</div>
              ))}
            </div>
          )}
          {idx.rollover_strategy_suggestion && (
            <MiniRolloverSuggestion suggestion={idx.rollover_strategy_suggestion} />
          )}
          {idx.alternate_rollover_suggestion && (
            <MiniRolloverSuggestion suggestion={idx.alternate_rollover_suggestion} isAlternate />
          )}
        </div>
      ))}

      {/* Cluster Summary */}
      <div className="mi-cluster-summary">
        <h2>Cluster Overview</h2>
        <div className="mi-summary-metrics">
          <div className="mi-metric">
            <span className="mi-metric-label">Total Data</span>
            <span className="mi-metric-value">{cs.total_data_gb.toFixed(0)} GB</span>
          </div>
          <div className="mi-metric">
            <span className="mi-metric-label">Primary Shards</span>
            <span className="mi-metric-value">{cs.total_primary_shards}</span>
          </div>
          <div className="mi-metric">
            <span className="mi-metric-label">Total Shards</span>
            <span className="mi-metric-value">{cs.total_shards}</span>
          </div>
          <div className="mi-metric">
            <span className="mi-metric-label">Shards/Node</span>
            <span className="mi-metric-value">{cs.shards_per_node.toFixed(1)}</span>
          </div>
          <div className="mi-metric">
            <span className="mi-metric-label">JVM Heap/Node</span>
            <span className="mi-metric-value">{cs.jvm_heap_per_node_gb.toFixed(1)} GB</span>
          </div>
          <div className="mi-metric">
            <span className="mi-metric-label">Cluster Heap</span>
            <span className="mi-metric-value">{cs.total_cluster_heap_gb.toFixed(1)} GB</span>
          </div>
        </div>

        {cs.cluster_warnings.length > 0 && (
          <div className="mi-cluster-warnings">
            {cs.cluster_warnings.map((w, i) => (
              <div key={i} className="warning-item"><span className="warning-icon">⚠</span>{w}</div>
            ))}
          </div>
        )}

        <InstanceSuggestions suggestions={cs.instance_suggestions} />

        {/* Node Shard Distribution Diagram */}
        <div className="mi-node-diagram">
          <h3>Shard Distribution Across Nodes</h3>
          <div className="mi-node-diagram-legend">
            {indices.map((idx, i) => (
              <span key={idx.index_name} className="mi-legend-item">
                <span
                  className="mi-legend-dot"
                  style={{ background: INDEX_COLORS[i % INDEX_COLORS.length] }}
                />
                {idx.index_name} ({idx.total_shards})
              </span>
            ))}
          </div>
          <div className="mi-nodes-row">
            {cs.node_shard_distribution.map((shardCount, nodeIdx) => {
              // Build colored shard blocks proportional to each index's contribution
              const shardBlocks: { color: string; count: number; name: string }[] = [];
              let remaining = shardCount;
              for (let i = 0; i < indices.length && remaining > 0; i++) {
                const idxShare = Math.round(
                  (indices[i].total_shards / cs.total_shards) * shardCount
                );
                const count = Math.min(idxShare || 1, remaining);
                shardBlocks.push({
                  color: INDEX_COLORS[i % INDEX_COLORS.length],
                  count,
                  name: indices[i].index_name,
                });
                remaining -= count;
              }
              // Distribute any remainder to last index
              if (remaining > 0 && shardBlocks.length > 0) {
                shardBlocks[shardBlocks.length - 1].count += remaining;
              }

              return (
                <div key={nodeIdx} className="mi-node-box">
                  <div className="mi-node-box-label">Node {nodeIdx + 1}</div>
                  <div className="mi-node-box-shards">
                    {shardBlocks.map((block, bi) =>
                      Array.from({ length: block.count }).map((_, si) => (
                        <div
                          key={`${bi}-${si}`}
                          className="mi-shard-block"
                          style={{ background: block.color }}
                          title={`${block.name}`}
                        />
                      ))
                    )}
                  </div>
                  <div className="mi-node-box-count">{shardCount} shards</div>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}

function MiniRolloverSuggestion({ suggestion, isAlternate }: { suggestion: RolloverStrategySuggestion; isAlternate?: boolean }) {
  const strategyLabel = suggestion.strategy_type === 'size' ? 'Size-based' : 'Age-based';
  return (
    <div className={`mi-rollover-suggestion ${isAlternate ? 'mi-rollover-alternate' : ''}`}>
      <div className="mi-rollover-header">{isAlternate ? 'Alternate Rollover Strategy' : 'Rollover Strategy'}</div>
      <div className="mi-rollover-metrics">
        <div className="mi-metric">
          <span className="mi-metric-label">Strategy</span>
          <span className="mi-metric-value">{strategyLabel}</span>
        </div>
        <div className="mi-metric">
          <span className="mi-metric-label">Threshold</span>
          <span className="mi-metric-value">{suggestion.threshold_value} {suggestion.threshold_unit}</span>
        </div>
        <div className="mi-metric">
          <span className="mi-metric-label">Primary Shards</span>
          <span className="mi-metric-value">{suggestion.resulting_primary_shards}</span>
        </div>
        <div className="mi-metric">
          <span className="mi-metric-label">Shard Size</span>
          <span className="mi-metric-value">{suggestion.resulting_shard_size_gb.toFixed(1)} GB</span>
        </div>
      </div>
      <p className="mi-rollover-explanation">{suggestion.explanation}</p>
    </div>
  );
}
