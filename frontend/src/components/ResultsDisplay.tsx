import type { IndexMode, RecommendationResponse } from '../types';
import { HardwareSuggestions } from './HardwareSuggestions';
import { RolloverStrategySuggestion } from './RolloverStrategySuggestion';
import { InstanceSuggestions } from './InstanceSuggestions';

interface ResultsDisplayProps {
  result: RecommendationResponse;
  indexMode: IndexMode;
  userRolloverConfig?: { size_gb?: number | null; age_days?: number | null };
}

function getShardSizeStatus(size: number): 'green' | 'yellow' | 'red' {
  if (size >= 10 && size <= 50) return 'green';
  if ((size >= 8 && size < 10) || (size > 50 && size <= 55)) return 'yellow';
  return 'red';
}

function getStatusLabel(status: 'green' | 'yellow' | 'red'): string {
  if (status === 'green') return 'Within target range';
  if (status === 'yellow') return 'Near boundary';
  return 'Outside target range';
}

export function ResultsDisplay({ result, indexMode, userRolloverConfig }: ResultsDisplayProps) {
  const status = getShardSizeStatus(result.projected_shard_size_gb);
  const isOutsideRange = result.projected_shard_size_gb < 10 || result.projected_shard_size_gb > 50;
  const isRolling = indexMode === 'rolling';

  const handleDownload = () => {
    const style = document.createElement('style');
    style.id = 'results-print-style';
    style.textContent = `
      @media print {
        body * { visibility: hidden; }
        .results-display, .results-display * { visibility: visible; }
        .results-display { position: absolute; left: 0; top: 0; width: 100%; }
        .bp-download-btn, .results-download-btn { display: none !important; }
        .app h1, .app-tabs, .app-left { display: none !important; }
      }
    `;
    document.head.appendChild(style);
    window.print();
    setTimeout(() => {
      const el = document.getElementById('results-print-style');
      if (el) el.remove();
    }, 1000);
  };

  return (
    <div className="results-display">
      <div className="results-header-row">
        <h2>Recommendation</h2>
        <button className="results-download-btn" onClick={handleDownload}>📄 Download as PDF</button>
      </div>

      <p className="recommendation-explanation">{result.explanation}</p>

      <div className="results-metrics">
        <div className="metric">
          <span className="metric-label">Primary Shards</span>
          <span className="metric-value">{result.primary_shards}</span>
        </div>
        <div className="metric">
          <span className="metric-label">Replicas</span>
          <span className="metric-value">{result.replicas}</span>
        </div>
        <div className="metric">
          <span className="metric-label">Projected Shard Size</span>
          <span className="metric-value">
            <span className={`shard-size-indicator indicator-${status}`} />
            {result.projected_shard_size_gb.toFixed(1)} GB
            {isOutsideRange && <span className="warning-badge" aria-label="Warning: shard size outside target range">⚠</span>}
          </span>
          <span className={`metric-hint hint-${status}`}>{getStatusLabel(status)}</span>
        </div>
        <div className="metric">
          <span className="metric-label">JVM Heap / Node</span>
          <span className="metric-value">{result.jvm_heap_per_node_gb.toFixed(1)} GB</span>
          <span className="metric-hint hint-green">Half of memory, max 32 GB</span>
        </div>
        <div className="metric">
          <span className="metric-label">Total Cluster Heap</span>
          <span className="metric-value">{result.total_cluster_heap_gb.toFixed(1)} GB</span>
        </div>
      </div>

      {result.warnings.length > 0 && (
        <div className="warnings-section">
          <h3>Warnings</h3>
          <ul className="warnings-list">
            {result.warnings.map((warning, index) => (
              <li key={index} className="warning-item">
                <span className="warning-icon" aria-hidden="true">⚠</span>
                {warning}
              </li>
            ))}
          </ul>
        </div>
      )}

      <HardwareSuggestions suggestions={result.hardware_suggestions} reason={result.hardware_suggestion_reason} />

      <InstanceSuggestions suggestions={result.instance_suggestions} />

      {isRolling && result.rollover_strategy_suggestion && (
        <RolloverStrategySuggestion
          suggestion={result.rollover_strategy_suggestion}
          userRolloverEnabled={!!(userRolloverConfig?.size_gb || userRolloverConfig?.age_days)}
          userRolloverConfig={userRolloverConfig}
        />
      )}
    </div>
  );
}
