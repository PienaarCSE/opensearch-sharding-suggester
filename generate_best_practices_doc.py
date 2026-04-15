"""Generate a Word document from the Best Practices content."""

from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

doc = Document()

# Title
title = doc.add_heading("OpenSearch Sharding Best Practices", level=0)
title.alignment = WD_ALIGN_PARAGRAPH.CENTER

# ── What is a shard? ──
doc.add_heading("What is a shard?", level=1)
doc.add_paragraph(
    "Think of an OpenSearch index like a big book. A shard is a chapter of that book. "
    "Instead of storing the entire book on one shelf, you split it into chapters and spread "
    "them across multiple shelves (nodes). This lets multiple people read different chapters "
    "at the same time, making searches faster."
)
doc.add_paragraph(
    "Each shard is a self-contained search engine. It holds a portion of your data and can "
    "answer queries independently. More shards means more parallelism — but too many creates "
    "overhead."
)

# ── What are replicas? ──
doc.add_heading("What are replicas?", level=1)
doc.add_paragraph(
    "A replica is a copy of a shard stored on a different node. If a node goes down, "
    "the replica takes over — no data loss. Replicas also help with read performance because "
    "search queries can be served from any copy."
)
doc.add_paragraph(
    "Typically 1 replica is enough for durability. Read-heavy workloads benefit from 2 replicas "
    "(3 total copies). Write-heavy workloads stick with 1 to minimize the write amplification "
    "of copying data to multiple places."
)

# ── The Goldilocks zone ──
doc.add_heading("The Goldilocks zone: 10–50 GB per shard", level=1)
doc.add_paragraph(
    "Shards that are too small (under 10 GB) waste resources — each shard has fixed overhead "
    "for file handles, memory, and cluster state tracking. Hundreds of tiny shards bog down "
    "the cluster master."
)
doc.add_paragraph(
    "Shards that are too large (over 50 GB) are slow to recover when a node fails, take "
    "longer to merge segments, and can cause uneven resource usage. The sweet spot is "
    "around 30 GB, with 10–50 GB being acceptable."
)

# ── Why even distribution matters ──
doc.add_heading("Why even distribution matters", level=1)
doc.add_paragraph(
    "OpenSearch distributes shards across nodes, but it can only work with what you give it. "
    "If your shard count isn't a multiple of your node count, some nodes end up with more "
    "shards than others. This creates hot spots — nodes that do more work, use more "
    "CPU, and become bottlenecks."
)
doc.add_paragraph(
    "Example: 5 primary shards across 3 nodes. Since 5 doesn't divide evenly by 3, "
    "two nodes get 2 shards and one node gets only 1. Nodes 1 and 2 handle twice the "
    "indexing and search load of Node 3."
)

# Uneven distribution table
table = doc.add_table(rows=4, cols=3, style="Light Grid Accent 1")
table.cell(0, 0).text = "Node"
table.cell(0, 1).text = "Shards"
table.cell(0, 2).text = "Load"
table.cell(1, 0).text = "Node 1 (HOT)"
table.cell(1, 1).text = "S1, S2"
table.cell(1, 2).text = "40%"
table.cell(2, 0).text = "Node 2 (HOT)"
table.cell(2, 1).text = "S3, S4"
table.cell(2, 2).text = "40%"
table.cell(3, 0).text = "Node 3"
table.cell(3, 1).text = "S5"
table.cell(3, 2).text = "20%"

doc.add_paragraph("")
p = doc.add_paragraph()
run = p.add_run("Fix: ")
run.bold = True
p.add_run(
    "Use 6 shards (a multiple of 3). Every node handles exactly the same amount of work. "
    "No hot spots, predictable performance, and efficient resource usage."
)

# Even distribution table
table2 = doc.add_table(rows=4, cols=3, style="Light Grid Accent 1")
table2.cell(0, 0).text = "Node"
table2.cell(0, 1).text = "Shards"
table2.cell(0, 2).text = "Load"
table2.cell(1, 0).text = "Node 1"
table2.cell(1, 1).text = "S1, S2"
table2.cell(1, 2).text = "33%"
table2.cell(2, 0).text = "Node 2"
table2.cell(2, 1).text = "S3, S4"
table2.cell(2, 2).text = "33%"
table2.cell(3, 0).text = "Node 3"
table2.cell(3, 1).text = "S5, S6"
table2.cell(3, 2).text = "33%"

# ── JVM heap and shard limits ──
doc.add_heading("JVM heap and shard limits", level=1)
doc.add_paragraph(
    "Each shard consumes JVM heap memory for segment metadata, caches, and bookkeeping. "
    "A safe rule of thumb: no more than ~20 shards per GB of JVM heap. OpenSearch sets "
    "heap to half of instance memory, capped at 32 GB (to keep garbage collection efficient)."
)
doc.add_paragraph(
    "Example: a node with 64 GB memory gets 32 GB heap, supporting roughly 640 shards. "
    "A node with 16 GB memory gets 8 GB heap, supporting about 160 shards."
)

# ── Availability Zones ──
doc.add_heading("OpenSearch Optimized instances: 1 primary per node", level=1)
doc.add_paragraph(
    "For most instance types (R-series, M-series, C-series, I-series), having 1 shard per "
    "node — whether it's a primary or a replica — is perfectly fine. OpenSearch treats "
    "primaries and replicas identically for search, and the workload distributes evenly "
    "either way."
)
doc.add_paragraph(
    "The exception is OpenSearch Optimized instances (OR1, OR2, OM2, OI2). These "
    "instances use segment replication — primary shards build Lucene segments and "
    "replicate them directly to replica shards, skipping redundant re-indexing on replicas. "
    "If a node only has replica shards, it passively receives pre-built segments rather "
    "than actively participating in indexing and segment replication."
)

p = doc.add_paragraph()
run = p.add_run("Key takeaway: ")
run.bold = True
run.font.color.rgb = RGBColor(0x63, 0x66, 0xF1)
p.add_run(
    "When using OR1, OR2, OM2, or OI2 instances, the most efficient configuration is "
    "at least 1 primary shard per node, so each node actively participates in indexing "
    "via segment replication. For other instance families, "
    "1 shard per node (primary or replica) is sufficient for even distribution."
)

doc.add_heading("Availability Zones", level=1)
doc.add_paragraph(
    "If you run across multiple AZs (availability zones), your node count should be a "
    "multiple of the AZ count. 3 AZs with 6 nodes = 2 nodes per AZ. This ensures that "
    "if an entire AZ goes down, the remaining nodes can still serve all your data from "
    "replicas."
)

# ── Multi-index rollover compounding ──
doc.add_heading("Multi-index rollover: how uneven sharding compounds", level=1)
doc.add_paragraph(
    "Things get trickier when you run multiple indices on the same cluster, especially "
    "with rolling indices. Even if one index has perfect shard distribution, a second "
    "index with an uneven shard count can throw the whole cluster off balance — and "
    "this compounds with every rollover cycle."
)
doc.add_paragraph(
    "Scenario: 3 nodes, two rolling indices. logs-app has 3 primary shards (evenly divisible). "
    "logs-audit has 5 primary shards (not divisible by 3). Both use 1 replica."
)

doc.add_heading("Day 1 — First rollover: already uneven", level=2)
doc.add_paragraph(
    "logs-app-000001 (3 shards × 2 = 6 total) + logs-audit-000001 (5 shards × 2 = 10 total) "
    "= 16 shards. Since 16 doesn't divide evenly by 3, Node 1 gets 6 shards while Nodes 2 "
    "and 3 get 5 each. The 'even' index is fine on its own, but the cluster as a whole is unbalanced."
)

doc.add_heading("Day 2 — Second rollover: the imbalance grows", level=2)
doc.add_paragraph(
    "Now there are 4 index generations: 2 × logs-app + 2 × logs-audit = 32 total shards. "
    "Each rollover cycle adds another 16 shards, and the remainder from the 5-shard audit "
    "index keeps accumulating. After just 2 days, Node 1 and Node 3 have 11 shards while "
    "Node 2 has 10. Over weeks, this drift gets worse."
)

doc.add_heading("Fix: prioritize even shard counts for your most heavily used indices", level=2)
doc.add_paragraph(
    "When logs-audit uses 6 primary shards instead of 5, every rollover cycle produces "
    "a total shard count that divides evenly by 3. The balance holds indefinitely — no "
    "drift, no compounding, no hot spots."
)

p = doc.add_paragraph()
run = p.add_run("Key takeaway: ")
run.bold = True
run.font.color.rgb = RGBColor(0x63, 0x66, 0xF1)
p.add_run(
    "When running multiple rolling indices on the same cluster, aim for each index's "
    "total shard count (primary × (1 + replicas)) to be divisible by the node count. "
    "Prioritize even distribution for your largest and most heavily used indices first. "
    "Smaller or less active indices can use best-effort shard counts — perfect "
    "distribution across every index isn't always achievable with varying data sizes, "
    "and that's okay."
)

# ── Fewer shards than nodes: the co-location trap ──
doc.add_heading("Fewer shards than nodes: the co-location trap", level=1)
doc.add_paragraph(
    "When an index has fewer total shards (primaries × (1 + replicas)) than nodes, "
    "some nodes end up with zero shards for that index. This creates uneven node weights "
    "across the cluster, and OpenSearch's balancer compensates by stacking other indices' "
    "shards on those 'empty' nodes — which can cause co-location of shards from the same "
    "index generation and reduce fault tolerance."
)
doc.add_paragraph(
    "For OpenSearch Optimized instances (OR1, OR2, OM2, OI2), the most efficient "
    "configuration is to have at least 1 primary shard per node. These instances use segment "
    "replication, so nodes with only replica shards passively receive pre-built segments "
    "rather than actively participating in indexing."
)
doc.add_paragraph(
    "Consider 3 nodes with two rolling indices: metrics has 3 primary shards (1 per node — "
    "perfect), and alerts has only 2 primary shards. Both use 1 replica."
)
doc.add_paragraph(
    "With 2 primary shards + 2 replicas = 4 total shards for alerts, OpenSearch places "
    "them across 3 nodes. Two nodes get 2 alert shards, one node gets 0. Now when alerts "
    "rolls over, the new generation's shards land on whichever nodes have the fewest "
    "shards — but that changes the balance for everything else on the cluster."
)

doc.add_heading("Day 1 — alerts creates uneven node weights", level=2)

table_coloc1 = doc.add_table(rows=4, cols=3, style="Light Grid Accent 1")
table_coloc1.cell(0, 0).text = "Node"
table_coloc1.cell(0, 1).text = "Shards"
table_coloc1.cell(0, 2).text = "Count"
table_coloc1.cell(1, 0).text = "Node 1 (HOT)"
table_coloc1.cell(1, 1).text = "M×2, AL×2"
table_coloc1.cell(1, 2).text = "4"
table_coloc1.cell(2, 0).text = "Node 2 (HOT)"
table_coloc1.cell(2, 1).text = "M×2, AL×2"
table_coloc1.cell(2, 2).text = "4"
table_coloc1.cell(3, 0).text = "Node 3"
table_coloc1.cell(3, 1).text = "M×2 only"
table_coloc1.cell(3, 2).text = "2"

doc.add_paragraph(
    "Node 3 has no alert shards at all. Metrics distributes evenly, but the 4 alert "
    "shards can only cover 2 of the 3 nodes."
)

doc.add_heading("Day 2 — metrics rolls over, co-locates on the 'light' node", level=2)
doc.add_paragraph(
    "OpenSearch sees Node 3 has fewer shards, so it preferentially places new metrics-000002 "
    "shards there. Two primary shards from the same index generation end up on Node 3."
)

table_coloc2 = doc.add_table(rows=4, cols=3, style="Light Grid Accent 1")
table_coloc2.cell(0, 0).text = "Node"
table_coloc2.cell(0, 1).text = "Shards"
table_coloc2.cell(0, 2).text = "Count"
table_coloc2.cell(1, 0).text = "Node 1"
table_coloc2.cell(1, 1).text = "M1×2, AL×2, M2×1"
table_coloc2.cell(1, 2).text = "5"
table_coloc2.cell(2, 0).text = "Node 2"
table_coloc2.cell(2, 1).text = "M1×2, AL×2, M2×1"
table_coloc2.cell(2, 2).text = "5"
table_coloc2.cell(3, 0).text = "Node 3 (CO-LOCATED)"
table_coloc2.cell(3, 1).text = "M1×2, M2×4"
table_coloc2.cell(3, 2).text = "6"

doc.add_paragraph(
    "Node 3 now has 4 shards from metrics-000002 — both primaries and replicas from the "
    "same generation co-located on one node. If Node 3 goes down, you lose multiple "
    "shards from the same index simultaneously. The 'evenly distributed' metrics index "
    "is no longer even because the alerts index created an imbalance that influenced "
    "shard placement for everything else."
)

doc.add_heading("Fix: aim for total shards ≥ node count per index", level=2)
doc.add_paragraph(
    "When alerts uses 3 primary shards (matching node count), every node gets exactly "
    "2 alert shards and 2 metrics shards. No node is 'light' or 'heavy', so future "
    "rollovers distribute evenly without co-location risk."
)

p = doc.add_paragraph()
run = p.add_run("Key takeaway: ")
run.bold = True
run.font.color.rgb = RGBColor(0x63, 0x66, 0xF1)
p.add_run(
    "Aim for each index to have at least as many total shards (primaries × (1 + replicas)) "
    "as nodes, so every node participates. For OpenSearch Optimized instances "
    "(OR1/OR2/OM2/OI2), the most efficient approach is to have at least 1 primary per "
    "node, since segment replication means nodes with only replicas passively receive "
    "segments rather than actively indexing."
)

# ── Don't know your data size? ──
doc.add_heading("Don't know your data size?", level=1)
doc.add_paragraph(
    "This is common for new workloads. You can't calculate an ideal shard count without "
    "knowing how much data you'll have — but you can set yourself up so the cluster "
    "self-adjusts as data arrives."
)

steps = [
    (
        "Start with time-based rollover",
        "Configure a daily rollover (or every few days). This way each index generation "
        "stays small and manageable regardless of volume. You don't need to guess a size "
        "threshold — time handles it for you."
    ),
    (
        "Use 1 primary shard per node (or 1 total)",
        "With unknown volume, start with the minimum shard count that gives even "
        "distribution — typically your node count (1 shard per node). This avoids "
        "over-sharding. If each daily index turns out to be small (under 10 GB total), "
        "even 1 shard is fine."
    ),
    (
        "Monitor for 1–2 weeks, then revisit",
        "After a week or two of data, check your actual index sizes. Use the "
        "_cat/indices?v&s=store.size:desc API to see how large each index generation is. "
        "Now you have real numbers to plug into the calculator."
    ),
    (
        "Adjust shard count on the next rollover",
        "Rolling indices let you change the shard count for future generations without "
        "touching existing data. Update the index template with the new shard count, "
        "and the next rollover picks it up automatically. No reindexing needed."
    ),
]

for i, (title_text, body_text) in enumerate(steps, 1):
    p = doc.add_paragraph()
    run = p.add_run(f"Step {i}: {title_text}")
    run.bold = True
    doc.add_paragraph(body_text)

p = doc.add_paragraph()
run = p.add_run("Key insight: ")
run.bold = True
run.font.color.rgb = RGBColor(0x63, 0x66, 0xF1)
p.add_run(
    "With time-based rollover, getting the initial shard count 'wrong' is low-risk. "
    "Each index generation is independent, so you can adjust the template at any time "
    "and future indices will use the new settings. Start conservative, measure, then optimize."
)

# ── Quick checklist ──
doc.add_heading("Quick checklist", level=1)
checklist = [
    "Target 10–50 GB per shard (aim for ~30 GB)",
    "Shard count should be a multiple of your node count",
    "For OR1/OR2/OM2/OI2 instances, the most efficient approach is at least 1 primary shard per node",
    "Node count should be a multiple of your AZ count",
    "At least 1 replica for durability (2 for read-heavy)",
    "Keep total shards per node under 20 × JVM heap (GB)",
    "Don't exceed 1,000 shards per node",
    "For time-series data, use rollover to keep index sizes manageable",
    "When running multiple indices, aim for ALL shard counts to be multiples of node count — prioritize even distribution for your most heavily used indices first",
]
for item in checklist:
    doc.add_paragraph(item, style="List Bullet")

# Save
doc.save("OpenSearch_Sharding_Best_Practices.docx")
print("Created: OpenSearch_Sharding_Best_Practices.docx")
