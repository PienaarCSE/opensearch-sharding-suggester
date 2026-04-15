import type { RolloverStrategySuggestion as RolloverSuggestionType } from '../types';

interface RolloverStrategySuggestionProps {
  suggestion: RolloverSuggestionType;
  userRolloverEnabled: boolean;
  userRolloverConfig?: { size_gb?: number | null; age_days?: number | null };
}

function formatStrategyType(type: 'size' | 'age'): string {
  return type === 'size' ? 'Size-based' : 'Age-based';
}

function shouldShowComparison(
  suggestion: RolloverSuggestionType,
  userRolloverEnabled: boolean,
  userRolloverConfig?: { size_gb?: number | null; age_days?: number | null }
): boolean {
  if (!userRolloverEnabled || !userRolloverConfig) return false;

  const userStrategyType = userRolloverConfig.size_gb ? 'size' : 'age';
  const userThreshold = userRolloverConfig.size_gb ?? userRolloverConfig.age_days;

  if (!userThreshold) return false;

  return userStrategyType !== suggestion.strategy_type || userThreshold !== suggestion.threshold_value;
}

export function RolloverStrategySuggestion({
  suggestion,
  userRolloverEnabled,
  userRolloverConfig,
}: RolloverStrategySuggestionProps) {
  const showComparison = shouldShowComparison(suggestion, userRolloverEnabled, userRolloverConfig);

  return (
    <div className="rollover-strategy-section">
      <h3>Rollover Strategy Suggestion</h3>

      <div className="rollover-strategy-card">
        <div className="suggestion-metrics">
          <div className="suggestion-metric">
            <span className="suggestion-metric-label">Strategy</span>
            <span className="suggestion-metric-value">{formatStrategyType(suggestion.strategy_type)}</span>
          </div>
          <div className="suggestion-metric">
            <span className="suggestion-metric-label">Threshold</span>
            <span className="suggestion-metric-value">{suggestion.threshold_value} {suggestion.threshold_unit}</span>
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
        <p className="rollover-strategy-explanation">{suggestion.explanation}</p>
      </div>

      {showComparison && userRolloverConfig && (
        <div className="rollover-comparison">
          <p className="rollover-comparison-intro">
            Your current rollover configuration differs from the suggested strategy:
          </p>
          <div className="rollover-comparison-table">
            <div className="rollover-comparison-column">
              <h4>Your Config</h4>
              <div className="rollover-comparison-detail">
                <span className="rollover-comparison-label">Strategy</span>
                <span className="rollover-comparison-value">
                  {userRolloverConfig.size_gb ? 'Size-based' : 'Age-based'}
                </span>
              </div>
              <div className="rollover-comparison-detail">
                <span className="rollover-comparison-label">Threshold</span>
                <span className="rollover-comparison-value">
                  {userRolloverConfig.size_gb
                    ? `${userRolloverConfig.size_gb} GB`
                    : `${userRolloverConfig.age_days} days`}
                </span>
              </div>
            </div>
            <div className="rollover-comparison-column rollover-comparison-suggested">
              <h4>Suggested</h4>
              <div className="rollover-comparison-detail">
                <span className="rollover-comparison-label">Strategy</span>
                <span className="rollover-comparison-value">{formatStrategyType(suggestion.strategy_type)}</span>
              </div>
              <div className="rollover-comparison-detail">
                <span className="rollover-comparison-label">Threshold</span>
                <span className="rollover-comparison-value">
                  {suggestion.threshold_value} {suggestion.threshold_unit}
                </span>
              </div>
              <div className="rollover-comparison-detail">
                <span className="rollover-comparison-label">Primary Shards</span>
                <span className="rollover-comparison-value">{suggestion.resulting_primary_shards}</span>
              </div>
              <div className="rollover-comparison-detail">
                <span className="rollover-comparison-label">Shard Size</span>
                <span className="rollover-comparison-value">{suggestion.resulting_shard_size_gb.toFixed(1)} GB</span>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
