import type { HardwareSuggestion } from '../types';

interface HardwareSuggestionsProps {
  suggestions: HardwareSuggestion[];
  reason?: string | null;
}

export function HardwareSuggestions({ suggestions, reason }: HardwareSuggestionsProps) {
  if (suggestions.length === 0) {
    return null;
  }

  const introText = reason === 'suboptimal'
    ? 'Your current shard size is within the acceptable range but far from the optimal ~30 GB target. These alternative configurations could achieve a better shard size:'
    : 'Your current configuration cannot achieve even shard distribution within the target shard size range. Consider the following adjustments:';

  return (
    <div className="hardware-suggestions">
      <h3>Hardware Suggestions</h3>
      <p className="hardware-suggestions-intro">
        {introText}
      </p>
      <div className="hardware-suggestions-list">
        {suggestions.map((suggestion, index) => (
          <div key={index} className="hardware-suggestion-card">
            <div className="suggestion-metrics">
              <div className="suggestion-metric">
                <span className="suggestion-metric-label">Data Nodes</span>
                <span className="suggestion-metric-value">{suggestion.suggested_num_data_nodes}</span>
              </div>
              {suggestion.suggested_instance_type && (
                <div className="suggestion-metric">
                  <span className="suggestion-metric-label">Instance Type</span>
                  <span className="suggestion-metric-value">{suggestion.suggested_instance_type}</span>
                </div>
              )}
              <div className="suggestion-metric">
                <span className="suggestion-metric-label">Memory / Node</span>
                <span className="suggestion-metric-value">{suggestion.suggested_memory_per_node_gb} GB</span>
              </div>
              <div className="suggestion-metric">
                <span className="suggestion-metric-label">JVM Heap / Node</span>
                <span className="suggestion-metric-value">{suggestion.jvm_heap_per_node_gb.toFixed(1)} GB</span>
              </div>
              <div className="suggestion-metric">
                <span className="suggestion-metric-label">Cluster Heap</span>
                <span className="suggestion-metric-value">{suggestion.total_cluster_heap_gb.toFixed(1)} GB</span>
              </div>
              <div className="suggestion-metric">
                <span className="suggestion-metric-label">Primary Shards</span>
                <span className="suggestion-metric-value">{suggestion.resulting_primary_shards}</span>
              </div>
              <div className="suggestion-metric">
                <span className="suggestion-metric-label">Shard Size</span>
                <span className="suggestion-metric-value">{suggestion.resulting_shard_size_gb.toFixed(1)} GB</span>
              </div>
            </div>

            {suggestion.resource_changes.length > 0 && (
              <div className="resource-changes">
                <span className="resource-changes-label">Resource Changes</span>
                <ul className="resource-changes-list">
                  {suggestion.resource_changes.map((change, i) => {
                    const lower = change.toLowerCase();
                    const isDecrease = lower.includes('decrease');
                    const isIncrease = lower.includes('increase');
                    const isChange = !isDecrease && !isIncrease; // e.g. "Instance type change"
                    const className = isDecrease
                      ? 'resource-decrease'
                      : isChange
                        ? 'resource-change'
                        : 'resource-increase';
                    const icon = isDecrease ? '▼' : isChange ? '⇄' : '▲';
                    return (
                      <li key={i} className={`resource-change-item ${className}`}>
                        <span className="resource-change-icon">{icon}</span>
                        {change}
                      </li>
                    );
                  })}
                </ul>
              </div>
            )}

            <p className="suggestion-reason">{suggestion.reason}</p>

            {suggestion.requires_testing && (
              <div className="testing-warning">
                <span className="testing-warning-icon">🧪</span>
                <span className="testing-warning-text">
                  This recommendation involves changes to cluster resources. Test thoroughly in a non-production environment before applying to production.
                </span>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
