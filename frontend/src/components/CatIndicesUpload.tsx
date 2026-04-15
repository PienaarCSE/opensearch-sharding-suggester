import { useState, useRef } from 'react';
import { parseCatIndices, type ParsedIndexPattern } from '../api';

interface CatIndicesUploadProps {
  onImport: (patterns: ParsedIndexPattern[]) => void;
}

export function CatIndicesUpload({ onImport }: CatIndicesUploadProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [rawText, setRawText] = useState('');
  const [patterns, setPatterns] = useState<ParsedIndexPattern[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleParse = async () => {
    if (!rawText.trim()) return;
    setLoading(true);
    setError(null);
    setPatterns(null);
    try {
      const result = await parseCatIndices(rawText);
      if (result.length === 0) {
        setError('No index patterns found. Make sure you pasted the output of _cat/indices?v');
      } else {
        setPatterns(result);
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
        setPatterns(null);
        setError(null);
      }
    };
    reader.readAsText(file);
  };

  const handleImportSelected = () => {
    if (patterns) {
      onImport(patterns);
      setIsOpen(false);
      setRawText('');
      setPatterns(null);
    }
  };

  if (!isOpen) {
    return (
      <button
        type="button"
        className="cat-indices-trigger"
        onClick={() => setIsOpen(true)}
      >
        📋 Import from _cat/indices
      </button>
    );
  }

  return (
    <div className="cat-indices-panel">
      <div className="cat-indices-header">
        <h4>Import from _cat/indices</h4>
        <button type="button" className="mi-remove-btn" onClick={() => setIsOpen(false)}>✕</button>
      </div>
      <p className="cat-indices-hint">
        Paste the output of <code>GET _cat/indices?v&s=store.size:desc</code> below,
        or upload a text file. The parser will detect index patterns, date ranges,
        and calculate average daily ingestion.
      </p>
      <div className="cat-indices-actions-top">
        <button type="button" className="cat-indices-upload-btn" onClick={() => fileInputRef.current?.click()}>
          📁 Upload File
        </button>
        <input
          ref={fileInputRef}
          type="file"
          accept=".txt,.csv,.log"
          style={{ display: 'none' }}
          onChange={handleFileUpload}
        />
        <button
          type="button"
          className="cat-indices-parse-btn"
          onClick={handleParse}
          disabled={loading || !rawText.trim()}
        >
          {loading ? 'Parsing...' : '🔍 Parse'}
        </button>
      </div>
      <textarea
        className="cat-indices-textarea"
        value={rawText}
        onChange={(e) => { setRawText(e.target.value); setPatterns(null); setError(null); }}
        placeholder={`health status index                          uuid                   pri rep docs.count docs.deleted store.size pri.store.size\ngreen  open   logs-app-2024.03.15              abc123...              5   1     500000            0      4.2gb          2.1gb\ngreen  open   logs-app-2024.03.16              def456...              5   1     520000            0      4.5gb          2.2gb`}
        rows={8}
      />
      {error && <div className="cat-indices-error">{error}</div>}
      {patterns && (
        <div className="cat-indices-results">
          <h4>Detected Patterns ({patterns.length})</h4>
          <div className="cat-indices-table-wrap">
            <table className="cat-indices-table">
              <thead>
                <tr>
                  <th>Pattern</th>
                  <th>Indices</th>
                  <th>Total Size</th>
                  <th>Date Range</th>
                  <th>Span</th>
                  <th>Avg Daily Ingest</th>
                  <th>Shards</th>
                </tr>
              </thead>
              <tbody>
                {patterns.map((p) => (
                  <tr key={p.pattern}>
                    <td className="cat-pattern-name">{p.pattern}</td>
                    <td>{p.index_count}</td>
                    <td>{p.total_size_gb.toFixed(1)} GB</td>
                    <td>{p.min_date && p.max_date ? `${p.min_date} → ${p.max_date}` : '—'}</td>
                    <td>{p.span_days ? `${p.span_days}d` : '—'}</td>
                    <td>{p.avg_daily_ingest_gb != null ? `${p.avg_daily_ingest_gb.toFixed(1)} GB/day` : '—'}</td>
                    <td>{p.primary_shards}p / {p.replicas}r</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <button type="button" className="cat-indices-import-btn" onClick={handleImportSelected}>
            ✅ Import All as Rolling Indices
          </button>
        </div>
      )}
    </div>
  );
}
