export function HowToUse() {
  return (
    <div className="best-practices">
      <h2>How to Use</h2>

      <section className="bp-section">
        <h3>Overview</h3>
        <p>
          This tool helps you determine the optimal shard configuration for your OpenSearch
          indices. It calculates primary shard counts, rollover strategies, and hardware
          suggestions based on your cluster setup and data volumes.
        </p>
      </section>

      <section className="bp-section">
        <h3>Quick Start — Import from _cat/indices</h3>
        <p>The fastest way to get recommendations for an existing cluster:</p>
        <div className="bp-steps">
          <div className="bp-step">
            <span className="bp-step-number">1</span>
            <div className="bp-step-content">
              <strong>Get your index data</strong>
              <p>
                Run this in your OpenSearch Dashboards Dev Tools console:
              </p>
              <code className="how-to-code-block">GET _cat/indices?v&s=store.size:desc&format=json</code>
              <p>Copy the entire output.</p>
            </div>
          </div>
          <div className="bp-step">
            <span className="bp-step-number">2</span>
            <div className="bp-step-content">
              <strong>Import into the tool</strong>
              <p>
                Go to the <em>Multi-Index</em> tab, click <em>Import from _cat/indices</em>,
                paste the output, and click <em>Parse</em>. The tool detects index patterns,
                groups them, and calculates average daily ingestion rates.
              </p>
            </div>
          </div>
          <div className="bp-step">
            <span className="bp-step-number">3</span>
            <div className="bp-step-content">
              <strong>(Optional) Import ISM policy</strong>
              <p>
                If you have ISM policies, click <em>Import ISM Policy</em> and paste the output of:
              </p>
              <code className="how-to-code-block">GET _plugins/_ism/policies</code>
              <p>
                This applies the correct retention periods and rollover thresholds from your
                policies, giving more accurate daily ingest calculations.
              </p>
            </div>
          </div>
          <div className="bp-step">
            <span className="bp-step-number">4</span>
            <div className="bp-step-content">
              <strong>Configure your cluster</strong>
              <p>
                Fill in the cluster details: number of data nodes, instance type, AZs, and
                workload profile. Set the rollover preference if you have one.
              </p>
            </div>
          </div>
          <div className="bp-step">
            <span className="bp-step-number">5</span>
            <div className="bp-step-content">
              <strong>Calculate</strong>
              <p>
                Click <em>Calculate All</em> to get per-index shard recommendations, rollover
                strategies, and cluster-wide summaries.
              </p>
            </div>
          </div>
        </div>
      </section>

      <section className="bp-section">
        <h3>Single Index Tab</h3>
        <p>
          Use this for analyzing one index at a time. Choose between <em>Static</em> mode
          (fixed index size) or <em>Rolling</em> mode (daily ingest with rollover). The tool
          provides shard count, replica settings, hardware suggestions, and rollover strategy
          recommendations.
        </p>
      </section>

      <section className="bp-section">
        <h3>Multi-Index Tab</h3>
        <p>
          Use this when you have multiple indices on the same cluster. The tool considers all
          indices together for shard distribution, prioritizing even distribution for the
          largest indices. Each index gets its own shard recommendation and rollover strategy.
        </p>
      </section>

      <section className="bp-section">
        <h3>Understanding the Results</h3>
        <div className="bp-steps">
          <div className="bp-step">
            <span className="bp-step-number">📊</span>
            <div className="bp-step-content">
              <strong>Primary Shards</strong>
              <p>
                The recommended number of primary shards per index. Targets ~30 GB per shard
                with even distribution across nodes.
              </p>
            </div>
          </div>
          <div className="bp-step">
            <span className="bp-step-number">🔄</span>
            <div className="bp-step-content">
              <strong>Rollover Strategy</strong>
              <p>
                For rolling indices, the tool suggests when to roll over — either time-based
                (every N days) or size-based (at N GB). An alternate strategy is shown for
                comparison. Set your preference in the cluster config.
              </p>
            </div>
          </div>
          <div className="bp-step">
            <span className="bp-step-number">⚠️</span>
            <div className="bp-step-content">
              <strong>Warnings</strong>
              <p>
                Yellow warnings flag potential issues: shard sizes outside the 10–50 GB range,
                uneven AZ distribution, storage capacity concerns, or JVM heap pressure.
              </p>
            </div>
          </div>
          <div className="bp-step">
            <span className="bp-step-number">🔧</span>
            <div className="bp-step-content">
              <strong>Hardware Suggestions</strong>
              <p>
                When the current hardware can't achieve optimal shard sizes, the tool suggests
                alternative node counts and instance types that preserve cluster capacity.
              </p>
            </div>
          </div>
        </div>
      </section>

      <section className="bp-section">
        <h3>Supported Input Formats</h3>
        <p>The <em>_cat/indices</em> importer accepts:</p>
        <ul className="bp-checklist">
          <li>JSON format (from <code>?format=json</code>)</li>
          <li>Concatenated JSON objects (no array brackets)</li>
          <li>Plain text tabular format (with or without <code>?v</code> headers)</li>
        </ul>
        <p style={{ marginTop: '0.5rem' }}>Index pattern detection supports:</p>
        <ul className="bp-checklist">
          <li>Date suffixes: <code>2024.03.15</code>, <code>2024-03-15</code>, <code>20240315</code></li>
          <li>Month-only: <code>2024.03</code></li>
          <li>Numeric rollover: <code>-000001</code>, <code>-01</code></li>
          <li>Combined: <code>2024-03-15-01</code></li>
        </ul>
      </section>

      <section className="bp-section">
        <h3>API Access</h3>
        <p>
          All functionality is available via REST API. Visit <code>/docs</code> on the backend
          server for interactive Swagger documentation. Key endpoints:
        </p>
        <ul className="bp-checklist">
          <li><code>POST /api/recommend</code> — single-index recommendation</li>
          <li><code>POST /api/recommend-multi</code> — multi-index recommendation</li>
          <li><code>POST /api/parse-cat-indices</code> — parse _cat/indices output</li>
          <li><code>POST /api/parse-ism-policy</code> — parse ISM policy JSON</li>
          <li><code>GET /api/instance-types</code> — list available instance types</li>
        </ul>
      </section>

      <section className="bp-section">
        <h3>Tips</h3>
        <ul className="bp-checklist">
          <li>Import _cat/indices first, then ISM policies — the ISM import uses the index data to calculate accurate daily ingest rates</li>
          <li>Use primary store size (not total store size) for accurate data volume — the tool handles this automatically when importing</li>
          <li>For OpenSearch Optimized instances (OR1/OR2), the tool targets 1 primary per node for optimal segment replication</li>
          <li>Download results as PDF using the download button for sharing with your team</li>
          <li>The rollover preference selector lets you prioritize time-based or size-based rollover across all indices</li>
        </ul>
      </section>
    </div>
  );
}
