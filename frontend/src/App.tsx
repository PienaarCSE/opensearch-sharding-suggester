import { useState } from 'react';
import { InputForm } from './components/InputForm';
import { ResultsDisplay } from './components/ResultsDisplay';
import { BestPractices } from './components/BestPractices';
import { MultiIndexCalculator } from './components/MultiIndexCalculator';
import { CatIndicesUpload } from './components/CatIndicesUpload';
import { HowToUse } from './components/HowToUse';
import { fetchRecommendation, APIError, type ParsedIndexPattern } from './api';
import type { FormState, IndexMode, RecommendationResponse } from './types';

type AppTab = 'calculator' | 'multi-index' | 'best-practices' | 'how-to-use';

function App() {
  const [activeTab, setActiveTab] = useState<AppTab>('calculator');
  const [result, setResult] = useState<RecommendationResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [apiError, setApiError] = useState<string | null>(null);
  const [indexMode, setIndexMode] = useState<IndexMode>('static');
  const [userRolloverConfig, setUserRolloverConfig] = useState<
    { size_gb?: number | null; age_days?: number | null } | undefined
  >(undefined);
  const [importedFormValues, setImportedFormValues] = useState<Partial<FormState> | null>(null);

  const handleSingleImport = (patterns: ParsedIndexPattern[]) => {
    if (patterns.length === 0) return;
    const p = patterns[0];
    const hasDaily = p.avg_daily_ingest_gb != null && p.avg_daily_ingest_gb > 0;
    const retention = p.span_days && p.span_days > 0 ? p.span_days : 30;
    const isNumericRollover = !hasDaily && p.index_count > 1;

    if (hasDaily) {
      setImportedFormValues({
        indexMode: 'rolling',
        dataSizeGb: '',
        dailyIngestGb: String(Math.round(p.avg_daily_ingest_gb! * 100) / 100),
        retentionPeriodDays: String(retention),
      });
    } else if (isNumericRollover) {
      setImportedFormValues({
        indexMode: 'rolling',
        dataSizeGb: '',
        dailyIngestGb: String(Math.round(p.avg_index_size_gb * 100) / 100),
        retentionPeriodDays: String(p.index_count),
      });
    } else {
      setImportedFormValues({
        indexMode: 'static',
        dataSizeGb: String(Math.round(p.total_size_gb * 100) / 100),
        dailyIngestGb: '',
        retentionPeriodDays: '',
      });
    }
  };

  const handleSubmit = async (form: FormState) => {
    setLoading(true);
    setApiError(null);
    setResult(null);
    setIndexMode(form.indexMode);

    if (form.indexMode === 'rolling') {
      setUserRolloverConfig({
        size_gb: form.rolloverSizeGb ? parseFloat(form.rolloverSizeGb) : null,
        age_days: form.rolloverAgeDays ? parseInt(form.rolloverAgeDays, 10) : null,
      });
    } else {
      setUserRolloverConfig(undefined);
    }

    try {
      const data = await fetchRecommendation(form);
      setResult(data);
    } catch (err) {
      if (err instanceof APIError) {
        setApiError(err.message);
      } else {
        setApiError('An unexpected error occurred.');
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app">
      <h1>OpenSearch Sharding Suggester</h1>

      <div className="app-tabs">
        <button
          className={`app-tab ${activeTab === 'calculator' ? 'app-tab-active' : ''}`}
          onClick={() => setActiveTab('calculator')}
        >
          Single Index
        </button>
        <button
          className={`app-tab ${activeTab === 'multi-index' ? 'app-tab-active' : ''}`}
          onClick={() => setActiveTab('multi-index')}
        >
          Multi-Index
        </button>
        <button
          className={`app-tab ${activeTab === 'best-practices' ? 'app-tab-active' : ''}`}
          onClick={() => setActiveTab('best-practices')}
        >
          Best Practices
        </button>
        <button
          className={`app-tab ${activeTab === 'how-to-use' ? 'app-tab-active' : ''}`}
          onClick={() => setActiveTab('how-to-use')}
        >
          How to Use
        </button>
      </div>

      {activeTab === 'calculator' && (
        <div className="app-stacked">
          <CatIndicesUpload onImport={handleSingleImport} />
          <InputForm onSubmit={handleSubmit} importedValues={importedFormValues} />
          <div className="app-results">
            {loading && <div className="loading">Calculating...</div>}
            {apiError && <div className="error">{apiError}</div>}
            {result && (
              <ResultsDisplay
                result={result}
                indexMode={indexMode}
                userRolloverConfig={userRolloverConfig}
              />
            )}
          </div>
        </div>
      )}

      {activeTab === 'multi-index' && <MultiIndexCalculator />}

      {activeTab === 'best-practices' && <BestPractices />}

      {activeTab === 'how-to-use' && <HowToUse />}
    </div>
  );
}

export default App;
