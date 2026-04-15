import { useState, useRef } from 'react';
import { parseISMPolicy, type ParsedISMPolicy } from '../api';

interface ISMPolicyUploadProps {
  onImport: (policies: ParsedISMPolicy[]) => void;
}

export function ISMPolicyUpload({ onImport }: ISMPolicyUploadProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [rawText, setRawText] = useState('');
  const [policies, setPolicies] = useState<ParsedISMPolicy[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleParse = async () => {
    if (!rawText.trim()) return;
    setLoading(true);
    setError(null);
    setPolicies(null);
    try {
      const result = await parseISMPolicy(rawText);
      if (result.length === 0) {
        setError('No rollover/retention conditions found. Make sure you pasted a valid ISM policy JSON.');
      } else {
        setPolicies(result);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to parse');
    } finally {
      setLoading(false);
    }
  };

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (ev) => {
      const text = ev.target?.result;
      if (typeof text === 'string') {
        setRawText(text);
        setPolicies(null);
        setError(null);
      }
    };
    reader.readAsText(file);
  };

  const handleImport = () => {
    if (policies) {
      onImport(policies);
      setIsOpen(false);
    }
  };

  if (!isOpen) {
    return (
      <button type="button" className="ism-trigger" onClick={() => setIsOpen(true)}>
        📜 Import ISM Policy
      </button>
    );
  }

  return (
    <div className="cat-indices-panel">
      <div className="cat-indices-header">
        <h4>Import ISM Policy</h4>
        <button type="button" className="mi-remove-btn" onClick={() => setIsOpen(false)}>✕</button>
      </div>
      <p className="cat-indices-hint">
        Paste the output of <code>GET _plugins/_ism/policies/&lt;policy_name&gt;</code> to extract
        rollover conditions and retention periods.
      </p>
      <div className="cat-indices-actions-top">
        <button type="button" className="cat-indices-upload-btn" onClick={() => fileInputRef.current?.click()}>
          📁 Upload File
        </button>
        <input ref={fileInputRef} type="file" accept=".json,.txt" style={{ display: 'none' }} onChange={handleFileUpload} />
        <button type="button" className="cat-indices-parse-btn" onClick={handleParse} disabled={loading || !rawText.trim()}>
          {loading ? 'Parsing...' : '🔍 Parse'}
        </button>
      </div>
      <textarea
        className="cat-indices-textarea"
        value={rawText}
        onChange={(e) => { setRawText(e.target.value); setPolicies(null); setError(null); }}
        placeholder='{"policy":{"policy_id":"my-policy","states":[{"name":"hot","actions":[{"rollover":{"min_size":"50gb","min_index_age":"1d"}}],"transitions":[{"state_name":"delete","conditions":{"min_index_age":"30d"}}]}]}}'
        rows={6}
      />
      {error && <div className="cat-indices-error">{error}</div>}
      {policies && (
        <div className="cat-indices-results">
          <h4>Detected Policies ({policies.length})</h4>
          <div className="cat-indices-table-wrap">
            <table className="cat-indices-table">
              <thead>
                <tr>
                  <th>Policy ID</th>
                  <th>Index Patterns</th>
                  <th>Rollover Size</th>
                  <th>Rollover Age</th>
                  <th>Retention</th>
                </tr>
              </thead>
              <tbody>
                {policies.map((p) => (
                  <tr key={p.policy_id}>
                    <td className="cat-pattern-name">{p.policy_id}</td>
                    <td>{p.index_patterns.length > 0 ? p.index_patterns.join(', ') : '—'}</td>
                    <td>{p.rollover_size_gb != null ? `${p.rollover_size_gb} GB` : '—'}</td>
                    <td>{p.rollover_age_days != null ? `${p.rollover_age_days} days` : '—'}</td>
                    <td>{p.retention_days != null ? `${p.retention_days} days` : '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <button type="button" className="cat-indices-import-btn" onClick={handleImport}>
            ✅ Apply to Rolling Indices
          </button>
        </div>
      )}
    </div>
  );
}
