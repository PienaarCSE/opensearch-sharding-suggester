export function BestPractices() {
  const handleDownload = () => {
    // Hide everything except the best-practices content, then trigger print
    const style = document.createElement('style');
    style.id = 'bp-print-style';
    style.textContent = `
      @media print {
        body * { visibility: hidden; }
        .best-practices, .best-practices * { visibility: visible; }
        .best-practices { position: absolute; left: 0; top: 0; width: 100%; }
        .bp-download-btn { display: none !important; }
        .app h1, .app-tabs { display: none !important; }
      }
    `;
    document.head.appendChild(style);
    window.print();
    // Clean up after print dialog closes
    setTimeout(() => {
      const el = document.getElementById('bp-print-style');
      if (el) el.remove();
    }, 1000);
  };

  return (
    <div className="best-practices">
      <h2>Sharding Best Practices</h2>
      <button className="bp-download-btn" onClick={handleDownload}>
        📄 Download as PDF
      </button>

      <section className="bp-section">
        <h3>What is a shard?</h3>
        <p>
          Think of an OpenSearch index like a big book. A <em>shard</em> is a chapter of that book.
          Instead of storing the entire book on one shelf, you split it into chapters and spread
          them across multiple shelves (nodes). This lets multiple people read different chapters
          at the same time, making searches faster.
        </p>
        <p>
          Each shard is a self-contained search engine. It holds a portion of your data and can
          answer queries independently. More shards means more parallelism — but too many creates
          overhead.
        </p>
      </section>

      <section className="bp-section">
        <h3>What are replicas?</h3>
        <p>
          A <em>replica</em> is a copy of a shard stored on a different node. If a node goes down,
          the replica takes over — no data loss. Replicas also help with read performance because
          search queries can be served from any copy.
        </p>
        <p>
          Typically 1 replica is enough for durability. Read-heavy workloads benefit from 2 replicas
          (3 total copies). Write-heavy workloads stick with 1 to minimize the write amplification
          of copying data to multiple places.
        </p>
      </section>

      <section className="bp-section">
        <h3>The Goldilocks zone: 10–50 GB per shard</h3>
        <p>
          Shards that are too small (under 10 GB) waste resources — each shard has fixed overhead
          for file handles, memory, and cluster state tracking. Hundreds of tiny shards bog down
          the cluster master.
        </p>
        <p>
          Shards that are too large (over 50 GB) are slow to recover when a node fails, take
          longer to merge segments, and can cause uneven resource usage. The sweet spot is
          around 30 GB, with 10–50 GB being acceptable.
        </p>
      </section>

      <section className="bp-section">
        <h3>Why even distribution matters</h3>
        <p>
          OpenSearch distributes shards across nodes, but it can only work with what you give it.
          If your shard count isn't a multiple of your node count, some nodes end up with more
          shards than others. This creates <em>hot spots</em> — nodes that do more work, use more
          CPU, and become bottlenecks.
        </p>
        <p>
          Here's a concrete example: you have <strong>5 primary shards</strong> across{' '}
          <strong>3 nodes</strong>. Since 5 doesn't divide evenly by 3, two nodes get 2 shards
          and one node gets only 1:
        </p>
      </section>

      {/* ── Hotspot Diagram ─────────────────────────────────────────────── */}
      <div className="bp-diagram">
        <div className="bp-diagram-title">❌ Uneven: 5 shards across 3 nodes</div>
        <div className="bp-diagram-cluster">
          <div className="bp-node bp-node-hot">
            <div className="bp-node-label">Node 1 <span className="bp-hot-badge">HOT</span></div>
            <div className="bp-shards">
              <div className="bp-shard">S1</div>
              <div className="bp-shard">S2</div>
            </div>
            <div className="bp-node-load">Load: 40%</div>
          </div>
          <div className="bp-node bp-node-hot">
            <div className="bp-node-label">Node 2 <span className="bp-hot-badge">HOT</span></div>
            <div className="bp-shards">
              <div className="bp-shard">S3</div>
              <div className="bp-shard">S4</div>
            </div>
            <div className="bp-node-load">Load: 40%</div>
          </div>
          <div className="bp-node bp-node-cold">
            <div className="bp-node-label">Node 3</div>
            <div className="bp-shards">
              <div className="bp-shard">S5</div>
            </div>
            <div className="bp-node-load">Load: 20%</div>
          </div>
        </div>
        <p className="bp-diagram-caption">
          Nodes 1 and 2 handle twice the indexing and search load of Node 3.
          During peak traffic, they hit CPU/memory limits while Node 3 sits idle.
          You can't manually move shards — OpenSearch decides placement.
        </p>

        <div className="bp-diagram-title bp-diagram-good">✅ Even: 6 shards across 3 nodes</div>
        <div className="bp-diagram-cluster">
          <div className="bp-node bp-node-balanced">
            <div className="bp-node-label">Node 1</div>
            <div className="bp-shards">
              <div className="bp-shard bp-shard-good">S1</div>
              <div className="bp-shard bp-shard-good">S2</div>
            </div>
            <div className="bp-node-load">Load: 33%</div>
          </div>
          <div className="bp-node bp-node-balanced">
            <div className="bp-node-label">Node 2</div>
            <div className="bp-shards">
              <div className="bp-shard bp-shard-good">S3</div>
              <div className="bp-shard bp-shard-good">S4</div>
            </div>
            <div className="bp-node-load">Load: 33%</div>
          </div>
          <div className="bp-node bp-node-balanced">
            <div className="bp-node-label">Node 3</div>
            <div className="bp-shards">
              <div className="bp-shard bp-shard-good">S5</div>
              <div className="bp-shard bp-shard-good">S6</div>
            </div>
            <div className="bp-node-load">Load: 33%</div>
          </div>
        </div>
        <p className="bp-diagram-caption">
          By using 6 shards (a multiple of 3), every node handles exactly the same amount of work.
          No hot spots, predictable performance, and efficient resource usage.
        </p>
      </div>

      <section className="bp-section">
        <h3>JVM heap and shard limits</h3>
        <p>
          Each shard consumes JVM heap memory for segment metadata, caches, and bookkeeping.
          A safe rule of thumb: no more than ~20 shards per GB of JVM heap. OpenSearch sets
          heap to half of instance memory, capped at 32 GB (to keep garbage collection efficient).
        </p>
        <p>
          Example: a node with 64 GB memory gets 32 GB heap, supporting roughly 640 shards.
          A node with 16 GB memory gets 8 GB heap, supporting about 160 shards.
        </p>
      </section>

      <section className="bp-section">
        <h3>OpenSearch Optimized instances: 1 primary per node</h3>
        <p>
          For most instance types (R-series, M-series, C-series, I-series), having 1 shard per
          node — whether it's a primary or a replica — is perfectly fine. OpenSearch treats
          primaries and replicas identically for search, and the workload distributes evenly
          either way.
        </p>
        <p>
          The exception is <em>OpenSearch Optimized</em> instances (OR1, OR2, OM2, OI2). These
          instances use <em>segment replication</em> — primary shards build Lucene segments and
          replicate them directly to replica shards, skipping redundant re-indexing on replicas.
          If a node only has replica shards, it passively receives pre-built segments rather
          than actively participating in indexing and segment replication.
        </p>
        <div className="bp-key-takeaway">
          <span className="bp-key-takeaway-icon">💡</span>
          <span className="bp-key-takeaway-text">
            When using OR1, OR2, OM2, or OI2 instances, the most efficient configuration is
            at least 1 primary shard per node, so each node actively participates in indexing
            via segment replication. For other instance families, 1 shard per node (primary or
            replica) is sufficient for even distribution.
          </span>
        </div>
      </section>

      <section className="bp-section">
        <h3>Availability Zones</h3>
        <p>
          If you run across multiple AZs (availability zones), your node count should be a
          multiple of the AZ count. 3 AZs with 6 nodes = 2 nodes per AZ. This ensures that
          if an entire AZ goes down, the remaining nodes can still serve all your data from
          replicas.
        </p>
      </section>

      <section className="bp-section">
        <h3>Multi-index rollover: how uneven sharding compounds</h3>
        <p>
          Things get trickier when you run multiple indices on the same cluster, especially
          with rolling indices. Even if one index has perfect shard distribution, a second
          index with an uneven shard count can throw the whole cluster off balance — and
          this compounds every time an index rolls over.
        </p>
        <p>
          Consider this scenario: you have <em>3 nodes</em> and two rolling indices.
          <em>logs-app</em> is configured with 3 primary shards (evenly divisible by 3 nodes — great).
          <em>logs-audit</em> is configured with 5 primary shards (not divisible by 3 — trouble).
          Both use 1 replica. Let's see what happens over two rollover cycles:
        </p>
      </section>

      <div className="bp-diagram">
        <div className="bp-diagram-title">Day 1 — First rollover: already uneven</div>
        <p className="bp-diagram-subtitle">
          logs-app-000001 (3 shards × 2 = 6 total) + logs-audit-000001 (5 shards × 2 = 10 total) = 16 shards
        </p>
        <div className="bp-diagram-cluster">
          <div className="bp-node bp-node-hot">
            <div className="bp-node-label">Node 1 <span className="bp-hot-badge">HOT</span></div>
            <div className="bp-shards">
              <div className="bp-shard bp-shard-app">A1</div>
              <div className="bp-shard bp-shard-app">A1</div>
              <div className="bp-shard bp-shard-audit">B1</div>
              <div className="bp-shard bp-shard-audit">B1</div>
              <div className="bp-shard bp-shard-audit">B1</div>
              <div className="bp-shard bp-shard-audit">B1</div>
            </div>
            <div className="bp-node-load">6 shards</div>
          </div>
          <div className="bp-node bp-node-cold">
            <div className="bp-node-label">Node 2</div>
            <div className="bp-shards">
              <div className="bp-shard bp-shard-app">A1</div>
              <div className="bp-shard bp-shard-app">A1</div>
              <div className="bp-shard bp-shard-audit">B1</div>
              <div className="bp-shard bp-shard-audit">B1</div>
              <div className="bp-shard bp-shard-audit">B1</div>
            </div>
            <div className="bp-node-load">5 shards</div>
          </div>
          <div className="bp-node bp-node-cold">
            <div className="bp-node-label">Node 3</div>
            <div className="bp-shards">
              <div className="bp-shard bp-shard-app">A1</div>
              <div className="bp-shard bp-shard-app">A1</div>
              <div className="bp-shard bp-shard-audit">B1</div>
              <div className="bp-shard bp-shard-audit">B1</div>
              <div className="bp-shard bp-shard-audit">B1</div>
            </div>
            <div className="bp-node-load">5 shards</div>
          </div>
        </div>
        <p className="bp-diagram-caption">
          Even though logs-app distributes perfectly (2 shards per node), the 10 shards from
          logs-audit can't split evenly across 3 nodes. Node 1 gets an extra shard. The
          "even" index is fine on its own, but the cluster as a whole is unbalanced.
        </p>

        <div className="bp-diagram-title" style={{ marginTop: '2rem' }}>
          ❌ Day 2 — Second rollover: the imbalance grows
        </div>
        <p className="bp-diagram-subtitle">
          Now there are 4 index generations: 2 × logs-app + 2 × logs-audit = 32 total shards
        </p>
        <div className="bp-diagram-cluster">
          <div className="bp-node bp-node-hot">
            <div className="bp-node-label">Node 1 <span className="bp-hot-badge">HOT</span></div>
            <div className="bp-shards">
              <div className="bp-shard bp-shard-app">A1</div>
              <div className="bp-shard bp-shard-app">A1</div>
              <div className="bp-shard bp-shard-app">A2</div>
              <div className="bp-shard bp-shard-app">A2</div>
              <div className="bp-shard bp-shard-audit">B1</div>
              <div className="bp-shard bp-shard-audit">B1</div>
              <div className="bp-shard bp-shard-audit">B1</div>
              <div className="bp-shard bp-shard-audit">B1</div>
              <div className="bp-shard bp-shard-audit">B2</div>
              <div className="bp-shard bp-shard-audit">B2</div>
              <div className="bp-shard bp-shard-audit">B2</div>
            </div>
            <div className="bp-node-load">11 shards</div>
          </div>
          <div className="bp-node bp-node-cold">
            <div className="bp-node-label">Node 2</div>
            <div className="bp-shards">
              <div className="bp-shard bp-shard-app">A1</div>
              <div className="bp-shard bp-shard-app">A1</div>
              <div className="bp-shard bp-shard-app">A2</div>
              <div className="bp-shard bp-shard-app">A2</div>
              <div className="bp-shard bp-shard-audit">B1</div>
              <div className="bp-shard bp-shard-audit">B1</div>
              <div className="bp-shard bp-shard-audit">B1</div>
              <div className="bp-shard bp-shard-audit">B2</div>
              <div className="bp-shard bp-shard-audit">B2</div>
              <div className="bp-shard bp-shard-audit">B2</div>
            </div>
            <div className="bp-node-load">10 shards</div>
          </div>
          <div className="bp-node bp-node-hot">
            <div className="bp-node-label">Node 3 <span className="bp-hot-badge">HOT</span></div>
            <div className="bp-shards">
              <div className="bp-shard bp-shard-app">A1</div>
              <div className="bp-shard bp-shard-app">A1</div>
              <div className="bp-shard bp-shard-app">A2</div>
              <div className="bp-shard bp-shard-app">A2</div>
              <div className="bp-shard bp-shard-audit">B1</div>
              <div className="bp-shard bp-shard-audit">B1</div>
              <div className="bp-shard bp-shard-audit">B1</div>
              <div className="bp-shard bp-shard-audit">B2</div>
              <div className="bp-shard bp-shard-audit">B2</div>
              <div className="bp-shard bp-shard-audit">B2</div>
              <div className="bp-shard bp-shard-audit">B2</div>
            </div>
            <div className="bp-node-load">11 shards</div>
          </div>
        </div>
        <p className="bp-diagram-caption">
          Each rollover cycle adds another 16 shards, and the remainder from the 5-shard
          audit index keeps accumulating. After just 2 days, Node 1 and Node 3 have 11 shards
          while Node 2 has 10. Over weeks, this drift gets worse — and the "perfectly even"
          logs-app index gets dragged into the imbalance because OpenSearch tries to rebalance
          the whole cluster, not individual indices.
        </p>

        <div className="bp-diagram-title bp-diagram-good" style={{ marginTop: '2rem' }}>
          ✅ Fix: prioritize even shard counts for your most heavily used indices
        </div>
        <p className="bp-diagram-subtitle">
          logs-app: 3 shards × 2 = 6 + logs-audit: 6 shards × 2 = 12 = 18 total — divides evenly by 3
        </p>
        <div className="bp-diagram-cluster">
          <div className="bp-node bp-node-balanced">
            <div className="bp-node-label">Node 1</div>
            <div className="bp-shards">
              <div className="bp-shard bp-shard-app-good">A</div>
              <div className="bp-shard bp-shard-app-good">A</div>
              <div className="bp-shard bp-shard-audit-good">B</div>
              <div className="bp-shard bp-shard-audit-good">B</div>
              <div className="bp-shard bp-shard-audit-good">B</div>
              <div className="bp-shard bp-shard-audit-good">B</div>
            </div>
            <div className="bp-node-load">6 shards — every rollover</div>
          </div>
          <div className="bp-node bp-node-balanced">
            <div className="bp-node-label">Node 2</div>
            <div className="bp-shards">
              <div className="bp-shard bp-shard-app-good">A</div>
              <div className="bp-shard bp-shard-app-good">A</div>
              <div className="bp-shard bp-shard-audit-good">B</div>
              <div className="bp-shard bp-shard-audit-good">B</div>
              <div className="bp-shard bp-shard-audit-good">B</div>
              <div className="bp-shard bp-shard-audit-good">B</div>
            </div>
            <div className="bp-node-load">6 shards — every rollover</div>
          </div>
          <div className="bp-node bp-node-balanced">
            <div className="bp-node-label">Node 3</div>
            <div className="bp-shards">
              <div className="bp-shard bp-shard-app-good">A</div>
              <div className="bp-shard bp-shard-app-good">A</div>
              <div className="bp-shard bp-shard-audit-good">B</div>
              <div className="bp-shard bp-shard-audit-good">B</div>
              <div className="bp-shard bp-shard-audit-good">B</div>
              <div className="bp-shard bp-shard-audit-good">B</div>
            </div>
            <div className="bp-node-load">6 shards — every rollover</div>
          </div>
        </div>
        <p className="bp-diagram-caption">
          When logs-audit uses 6 primary shards instead of 5, every rollover cycle produces
          a total shard count that divides evenly by 3. The balance holds indefinitely — no
          drift, no compounding, no hot spots. This is why it's critical to plan shard counts
          for ALL indices on a domain, not just one at a time.
        </p>

        <div className="bp-key-takeaway">
          <span className="bp-key-takeaway-icon">💡</span>
          <span className="bp-key-takeaway-text">
            When running multiple rolling indices on the same cluster, aim for each index's
            total shard count (primary × (1 + replicas)) to be divisible by the node count.
            Prioritize even distribution for your largest and most heavily used indices first.
            Smaller or less active indices can use best-effort shard counts — perfect
            distribution across every index isn't always achievable with varying data sizes,
            and that's okay.
          </span>
        </div>
      </div>

      <section className="bp-section">
        <h3>Fewer shards than nodes: the co-location trap</h3>
        <p>
          When an index has fewer total shards (primaries × (1 + replicas)) than nodes,
          some nodes end up with zero shards for that index. This creates uneven node weights
          across the cluster, and OpenSearch's balancer compensates by stacking other indices'
          shards on those "empty" nodes — which can cause co-location of shards from the same
          index generation and reduce fault tolerance.
        </p>
        <p>
          For <em>OpenSearch Optimized</em> instances (OR1, OR2, OM2, OI2), the most efficient
          configuration is to have at least 1 primary shard per node. These instances use segment
          replication, so nodes with only replica shards passively receive pre-built segments
          rather than actively participating in indexing.
        </p>
        <p>
          Consider <em>3 nodes</em> with two rolling indices: <em>metrics</em> has 3 primary
          shards (1 per node — perfect), and <em>alerts</em> has only 2 primary shards.
          Both use 1 replica.
        </p>
        <p>
          With 2 primary shards + 2 replicas = 4 total shards for alerts, OpenSearch places
          them across 3 nodes. Two nodes get 2 alert shards, one node gets 0. Now when alerts
          rolls over, the new generation's shards land on whichever nodes have the fewest
          shards — but that changes the balance for everything else on the cluster.
        </p>
      </section>

      <div className="bp-diagram">
        <div className="bp-diagram-title">Day 1 — alerts-000001 creates uneven node weights</div>
        <p className="bp-diagram-subtitle">
          metrics-000001 (3P × 2 = 6 shards) + alerts-000001 (2P × 2 = 4 shards) = 10 total
        </p>
        <div className="bp-diagram-cluster">
          <div className="bp-node bp-node-hot">
            <div className="bp-node-label">Node 1 <span className="bp-hot-badge">HOT</span></div>
            <div className="bp-shards">
              <div className="bp-shard bp-shard-app-good">M</div>
              <div className="bp-shard bp-shard-app-good">M</div>
              <div className="bp-shard bp-shard-audit">AL</div>
              <div className="bp-shard bp-shard-audit">AL</div>
            </div>
            <div className="bp-node-load">4 shards</div>
          </div>
          <div className="bp-node bp-node-hot">
            <div className="bp-node-label">Node 2 <span className="bp-hot-badge">HOT</span></div>
            <div className="bp-shards">
              <div className="bp-shard bp-shard-app-good">M</div>
              <div className="bp-shard bp-shard-app-good">M</div>
              <div className="bp-shard bp-shard-audit">AL</div>
              <div className="bp-shard bp-shard-audit">AL</div>
            </div>
            <div className="bp-node-load">4 shards</div>
          </div>
          <div className="bp-node bp-node-cold">
            <div className="bp-node-label">Node 3</div>
            <div className="bp-shards">
              <div className="bp-shard bp-shard-app-good">M</div>
              <div className="bp-shard bp-shard-app-good">M</div>
            </div>
            <div className="bp-node-load">2 shards</div>
          </div>
        </div>
        <p className="bp-diagram-caption">
          Node 3 has no alert shards at all. Metrics distributes evenly (2 per node), but
          the 4 alert shards can only cover 2 of the 3 nodes. Node 3 is underutilized.
        </p>

        <div className="bp-diagram-title" style={{ marginTop: '2rem' }}>
          ❌ Day 2 — metrics rolls over, but co-locates on the "light" node
        </div>
        <p className="bp-diagram-subtitle">
          OpenSearch sees Node 3 has fewer shards, so it preferentially places new metrics-000002
          shards there. Two primary shards from the same index generation end up on Node 3.
        </p>
        <div className="bp-diagram-cluster">
          <div className="bp-node bp-node-cold">
            <div className="bp-node-label">Node 1</div>
            <div className="bp-shards">
              <div className="bp-shard bp-shard-app-good">M1</div>
              <div className="bp-shard bp-shard-app-good">M1</div>
              <div className="bp-shard bp-shard-audit">AL</div>
              <div className="bp-shard bp-shard-audit">AL</div>
              <div className="bp-shard bp-shard-app">M2</div>
            </div>
            <div className="bp-node-load">5 shards</div>
          </div>
          <div className="bp-node bp-node-cold">
            <div className="bp-node-label">Node 2</div>
            <div className="bp-shards">
              <div className="bp-shard bp-shard-app-good">M1</div>
              <div className="bp-shard bp-shard-app-good">M1</div>
              <div className="bp-shard bp-shard-audit">AL</div>
              <div className="bp-shard bp-shard-audit">AL</div>
              <div className="bp-shard bp-shard-app">M2</div>
            </div>
            <div className="bp-node-load">5 shards</div>
          </div>
          <div className="bp-node bp-node-hot">
            <div className="bp-node-label">Node 3 <span className="bp-hot-badge">CO-LOCATED</span></div>
            <div className="bp-shards">
              <div className="bp-shard bp-shard-app-good">M1</div>
              <div className="bp-shard bp-shard-app-good">M1</div>
              <div className="bp-shard bp-shard-app">M2</div>
              <div className="bp-shard bp-shard-app">M2</div>
              <div className="bp-shard bp-shard-app">M2</div>
              <div className="bp-shard bp-shard-app">M2</div>
            </div>
            <div className="bp-node-load">6 shards</div>
          </div>
        </div>
        <p className="bp-diagram-caption">
          Node 3 now has 4 shards from metrics-000002 — both primaries and replicas from the
          same generation co-located on one node. If Node 3 goes down, you lose multiple
          shards from the same index simultaneously. The "evenly distributed" metrics index
          is no longer even because the alerts index created an imbalance that influenced
          shard placement for everything else.
        </p>

        <div className="bp-diagram-title bp-diagram-good" style={{ marginTop: '2rem' }}>
          ✅ Fix: aim for total shards ≥ node count per index
        </div>
        <p className="bp-diagram-subtitle">
          alerts uses 3 primary shards (matching node count) — 3P × 2 = 6 shards, divides evenly
        </p>
        <div className="bp-diagram-cluster">
          <div className="bp-node bp-node-balanced">
            <div className="bp-node-label">Node 1</div>
            <div className="bp-shards">
              <div className="bp-shard bp-shard-app-good">M</div>
              <div className="bp-shard bp-shard-app-good">M</div>
              <div className="bp-shard bp-shard-audit-good">AL</div>
              <div className="bp-shard bp-shard-audit-good">AL</div>
            </div>
            <div className="bp-node-load">4 shards — every rollover</div>
          </div>
          <div className="bp-node bp-node-balanced">
            <div className="bp-node-label">Node 2</div>
            <div className="bp-shards">
              <div className="bp-shard bp-shard-app-good">M</div>
              <div className="bp-shard bp-shard-app-good">M</div>
              <div className="bp-shard bp-shard-audit-good">AL</div>
              <div className="bp-shard bp-shard-audit-good">AL</div>
            </div>
            <div className="bp-node-load">4 shards — every rollover</div>
          </div>
          <div className="bp-node bp-node-balanced">
            <div className="bp-node-label">Node 3</div>
            <div className="bp-shards">
              <div className="bp-shard bp-shard-app-good">M</div>
              <div className="bp-shard bp-shard-app-good">M</div>
              <div className="bp-shard bp-shard-audit-good">AL</div>
              <div className="bp-shard bp-shard-audit-good">AL</div>
            </div>
            <div className="bp-node-load">4 shards — every rollover</div>
          </div>
        </div>
        <p className="bp-diagram-caption">
          With 3 primary shards for alerts, every node gets exactly 2 alert shards and 2 metrics
          shards. No node is "light" or "heavy", so future rollovers distribute evenly without
          co-location risk.
        </p>

        <div className="bp-key-takeaway">
          <span className="bp-key-takeaway-icon">💡</span>
          <span className="bp-key-takeaway-text">
            Aim for each index to have at least as many total shards (primaries × (1 + replicas))
            as nodes, so every node participates. For OpenSearch Optimized instances
            (OR1/OR2/OM2/OI2), the most efficient approach is to have at least 1 primary per
            node, since segment replication means nodes with only replicas passively receive
            segments rather than actively indexing.
          </span>
        </div>
      </div>

      <section className="bp-section">
        <h3>Don't know your data size?</h3>
        <p>
          This is common for new workloads. You can't calculate an ideal shard count without
          knowing how much data you'll have — but you can set yourself up so the cluster
          self-adjusts as data arrives. Here's the playbook:
        </p>
        <div className="bp-steps">
          <div className="bp-step">
            <span className="bp-step-number">1</span>
            <div className="bp-step-content">
              <strong>Start with time-based rollover</strong>
              <p>
                Configure a daily rollover (or every few days). This way each index generation
                stays small and manageable regardless of volume. You don't need to guess a size
                threshold — time handles it for you.
              </p>
            </div>
          </div>
          <div className="bp-step">
            <span className="bp-step-number">2</span>
            <div className="bp-step-content">
              <strong>Use 1 primary shard per node (or 1 total)</strong>
              <p>
                With unknown volume, start with the minimum shard count that gives even
                distribution — typically your node count (1 shard per node). This avoids
                over-sharding. If each daily index turns out to be small (under 10 GB total),
                even 1 shard is fine.
              </p>
            </div>
          </div>
          <div className="bp-step">
            <span className="bp-step-number">3</span>
            <div className="bp-step-content">
              <strong>Monitor for 1–2 weeks, then revisit</strong>
              <p>
                After a week or two of data, check your actual index sizes. Use the
                <code>_cat/indices?v&s=store.size:desc</code> API to see how large each
                index generation is. Now you have real numbers to plug into the calculator.
              </p>
            </div>
          </div>
          <div className="bp-step">
            <span className="bp-step-number">4</span>
            <div className="bp-step-content">
              <strong>Adjust shard count on the next rollover</strong>
              <p>
                Rolling indices let you change the shard count for future generations without
                touching existing data. Update the index template with the new shard count,
                and the next rollover picks it up automatically. No reindexing needed.
              </p>
            </div>
          </div>
        </div>
        <div className="bp-key-takeaway">
          <span className="bp-key-takeaway-icon">💡</span>
          <span className="bp-key-takeaway-text">
            The key insight: with time-based rollover, getting the initial shard count "wrong"
            is low-risk. Each index generation is independent, so you can adjust the template
            at any time and future indices will use the new settings. Start conservative, measure,
            then optimize.
          </span>
        </div>
      </section>

      <section className="bp-section">
        <h3>Quick checklist</h3>
        <ul className="bp-checklist">
          <li>Target 10–50 GB per shard (aim for ~30 GB)</li>
          <li>Shard count should be a multiple of your node count</li>
          <li>For OR1/OR2/OM2/OI2 instances, the most efficient approach is at least 1 primary shard per node</li>
          <li>Node count should be a multiple of your AZ count</li>
          <li>At least 1 replica for durability (2 for read-heavy)</li>
          <li>Keep total shards per node under 20 × JVM heap (GB)</li>
          <li>Don't exceed 1,000 shards per node</li>
          <li>For time-series data, use rollover to keep index sizes manageable</li>
          <li>When running multiple indices, aim for ALL shard counts to be multiples of node count — prioritize even distribution for your most heavily used indices first</li>
        </ul>
      </section>
    </div>
  );
}
