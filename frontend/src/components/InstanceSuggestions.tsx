import type { InstanceSuggestion } from '../types';

interface Props {
  suggestions: InstanceSuggestion[];
}

export function InstanceSuggestions({ suggestions }: Props) {
  if (!suggestions || suggestions.length === 0) return null;

  return (
    <div className="instance-suggestions">
      {suggestions.map((s, i) => (
        <div key={i} className="instance-suggestion-item">
          <span className="instance-suggestion-icon">
            {s.suggestion_type === 'generation_upgrade' ? '🔄' : '⚡'}
          </span>
          <span className="instance-suggestion-text">
            {s.reason}
            {s.suggested_instance && (
              <span className="instance-suggestion-target"> — consider {s.suggested_instance}</span>
            )}
          </span>
        </div>
      ))}
    </div>
  );
}
