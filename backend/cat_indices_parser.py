"""Parser for OpenSearch _cat/indices output.

Recognizes index patterns from timestamped suffixes, groups indices by
pattern, and computes average daily ingestion rates.

Supported suffix formats:
  - Date-based: logs-app-2024.03.15, logs-app-2024-03-15, logs-app-20240315
  - Numeric rollover: logs-app-000001, logs-app-000002
  - ISM date: logs-app-2024.03.15-000001

The parser handles both the verbose (_cat/indices?v) and plain formats,
and works with various size units (b, kb, mb, gb, tb).
"""

import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta


@dataclass
class IndexEntry:
    """A single parsed index from _cat/indices output."""
    name: str
    status: str = ""
    health: str = ""
    pri: int = 0
    rep: int = 0
    docs_count: int = 0
    store_size_bytes: float = 0.0


@dataclass
class IndexPattern:
    """A group of indices sharing the same base pattern."""
    pattern: str
    indices: list[IndexEntry] = field(default_factory=list)
    total_size_gb: float = 0.0
    min_date: datetime | None = None
    max_date: datetime | None = None
    date_count: int = 0  # number of distinct dates found
    avg_daily_ingest_gb: float = 0.0
    primary_shards: int = 0
    replicas: int = 0


def _parse_size_to_bytes(size_str: str) -> float:
    """Convert a size string like '1.2gb', '500mb', '1024kb' to bytes."""
    size_str = size_str.strip().lower()
    if not size_str or size_str == '-':
        return 0.0

    multipliers = {
        'b': 1,
        'kb': 1024,
        'mb': 1024 ** 2,
        'gb': 1024 ** 3,
        'tb': 1024 ** 4,
    }

    for suffix, mult in sorted(multipliers.items(), key=lambda x: -len(x[0])):
        if size_str.endswith(suffix):
            num_str = size_str[:-len(suffix)].strip()
            try:
                return float(num_str) * mult
            except ValueError:
                return 0.0

    # No suffix — assume bytes
    try:
        return float(size_str)
    except ValueError:
        return 0.0


# Regex patterns for extracting dates from index names
_DATE_PATTERNS = [
    # 2024.03.15 or 2024-03-15 or 2024_03_15, optionally followed by a sequence number
    (re.compile(r'[-._](\d{4})[.\-_](\d{2})[.\-_](\d{2})(?:[-._]\d{1,6})?$'), '%Y-%m-%d'),
    # 20240315 (compact date), optionally followed by a sequence number
    (re.compile(r'[-._](\d{4})(\d{2})(\d{2})(?:[-._]\d{1,6})?$'), '%Y-%m-%d'),
    # 2024.03 (month-only, no day)
    (re.compile(r'[-._](\d{4})[.\-_](\d{2})$'), '%Y-%m'),
    # Numeric rollover only: -000001 (6 digits)
    (re.compile(r'[-._](\d{6})$'), None),
]


def _extract_pattern_and_date(index_name: str) -> tuple[str, datetime | None]:
    """Extract the base pattern and date from an index name.

    Returns (pattern, date) where pattern is the index name with the
    date/sequence suffix removed, and date is the parsed date or None.
    """
    # Skip system indices
    if index_name.startswith('.'):
        return index_name, None

    # Try full date patterns (year-month-day)
    for regex, _ in _DATE_PATTERNS[:2]:
        m = regex.search(index_name)
        if m:
            year, month, day = int(m.group(1)), int(m.group(2)), int(m.group(3))
            try:
                dt = datetime(year, month, day)
                pattern = index_name[:m.start()]
                pattern = pattern.rstrip('-._')
                return pattern, dt
            except ValueError:
                continue

    # Try month-only pattern (2024.03)
    m = _DATE_PATTERNS[2][0].search(index_name)
    if m:
        year, month = int(m.group(1)), int(m.group(2))
        try:
            dt = datetime(year, month, 1)
            pattern = index_name[:m.start()]
            pattern = pattern.rstrip('-._')
            return pattern, dt
        except ValueError:
            pass

    # Try numeric rollover pattern
    m = _DATE_PATTERNS[3][0].search(index_name)
    if m:
        pattern = index_name[:m.start()]
        pattern = pattern.rstrip('-._')
        return pattern, None

    # No pattern match — treat the whole name as the pattern
    return index_name, None


def _parse_cat_indices_line(line: str, col_indices: dict[str, int] | None) -> IndexEntry | None:
    """Parse a single line from _cat/indices output.

    Handles both column-header-based parsing (when ?v is used) and
    positional parsing for common formats. Also handles lines where
    the index name is the first recognizable token.
    """
    parts = line.split()
    if len(parts) < 2:
        return None

    # Skip header line
    lower_parts = [p.lower() for p in parts]
    if 'health' in lower_parts and 'index' in lower_parts:
        return None

    if col_indices:
        # Column-based parsing
        def get(col: str, default: str = '') -> str:
            idx = col_indices.get(col)
            if idx is not None and idx < len(parts):
                return parts[idx]
            return default

        name = get('index')
        if not name:
            return None

        return IndexEntry(
            name=name,
            health=get('health'),
            status=get('status'),
            pri=int(get('pri', '0') or '0'),
            rep=int(get('rep', '0') or '0'),
            docs_count=int(get('docs.count', '0') or '0'),
            store_size_bytes=_parse_size_to_bytes(get('pri.store.size', '') or get('store.size', '0')),
        )

    # Auto-detect: find the index name (first part that looks like an index name,
    # not a health/status keyword or UUID)
    health_words = {'green', 'yellow', 'red'}
    status_words = {'open', 'close', 'closed'}

    idx_pos = None
    for i, p in enumerate(parts):
        pl = p.lower()
        if pl in health_words or pl in status_words:
            continue
        # Skip UUIDs (22+ char alphanumeric with dashes)
        if len(p) >= 20 and all(c.isalnum() or c == '-' for c in p):
            continue
        # Skip pure numbers
        if p.replace('.', '').replace('-', '').isdigit() and len(p) <= 12:
            continue
        # This looks like an index name
        idx_pos = i
        break

    if idx_pos is None:
        return None

    name = parts[idx_pos]

    # Find store.size: look for a value with a size suffix (gb, mb, kb, tb, b)
    store_size = 0.0
    pri = 0
    rep = 0
    docs = 0

    remaining = parts[idx_pos + 1:]

    # Skip UUID if it's right after the index name
    if remaining and len(remaining[0]) >= 20 and all(c.isalnum() or c == '-' for c in remaining[0]):
        remaining = remaining[1:]

    # Try to parse: pri rep docs.count docs.deleted store.size pri.store.size
    # or: pri rep docs.count store.size
    numeric_vals = []
    size_vals = []
    for p in remaining:
        pl = p.lower()
        if any(pl.endswith(s) for s in ('gb', 'mb', 'kb', 'tb', 'b')) and pl[0].isdigit():
            size_vals.append(p)
        elif p.isdigit():
            numeric_vals.append(int(p))

    # First size value is store.size, second is pri.store.size — prefer primary
    if len(size_vals) >= 2:
        store_size = _parse_size_to_bytes(size_vals[1])  # pri.store.size
    elif size_vals:
        store_size = _parse_size_to_bytes(size_vals[0])

    # First two small numbers are typically pri and rep
    if len(numeric_vals) >= 2 and numeric_vals[0] < 10000 and numeric_vals[1] < 100:
        pri = numeric_vals[0]
        rep = numeric_vals[1]
        if len(numeric_vals) >= 3:
            docs = numeric_vals[2]

    return IndexEntry(
        name=name,
        health=parts[0].lower() if parts[0].lower() in health_words else '',
        status=parts[1].lower() if len(parts) > 1 and parts[1].lower() in status_words else '',
        pri=pri,
        rep=rep,
        docs_count=docs,
        store_size_bytes=store_size,
    )


def parse_cat_indices(raw_text: str) -> list[dict]:
    """Parse raw _cat/indices output and return per-pattern statistics.

    Supports both plain text tabular format and JSON format (including
    concatenated JSON objects and JSON arrays).

    Returns a list of dicts, each with:
      - pattern: the base index pattern (e.g., "logs-app")
      - index_count: number of indices matching this pattern
      - total_size_gb: total primary store size across all indices
      - avg_index_size_gb: average size per index
      - min_date: earliest date found (ISO string or null)
      - max_date: latest date found (ISO string or null)
      - span_days: number of days between min and max date
      - avg_daily_ingest_gb: total_size_gb / span_days (or total if 1 day)
      - primary_shards: most common primary shard count
      - replicas: most common replica count
    """
    stripped = raw_text.strip()
    if not stripped:
        return []

    # Detect JSON format: starts with { or [
    if stripped[0] in ('{', '['):
        entries = _parse_json_format(stripped)
        if entries:
            return _build_results(entries)

    # Fall back to plain text parsing
    return _parse_text_format(stripped)


def _parse_json_format(raw_text: str) -> list[IndexEntry]:
    """Parse JSON format _cat/indices output.

    Handles:
      - JSON array: [{"index": "...", ...}, ...]
      - Concatenated JSON objects: {"index": "..."}{"index": "..."}
      - Newline-delimited JSON (NDJSON): one object per line
    """
    import json

    entries: list[IndexEntry] = []
    text = raw_text.strip()

    # Try as a JSON array first
    if text.startswith('['):
        try:
            items = json.loads(text)
            for item in items:
                entry = _json_obj_to_entry(item)
                if entry:
                    entries.append(entry)
            return entries
        except json.JSONDecodeError:
            pass

    # Try as concatenated JSON objects: split on }{ boundaries
    # Insert newlines between concatenated objects
    text_split = text.replace('}{', '}\n{')
    for line in text_split.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            item = json.loads(line)
            entry = _json_obj_to_entry(item)
            if entry:
                entries.append(entry)
        except json.JSONDecodeError:
            continue

    return entries


def _json_obj_to_entry(obj: dict) -> IndexEntry | None:
    """Convert a JSON object from _cat/indices to an IndexEntry."""
    if not isinstance(obj, dict):
        return None

    name = obj.get('index', '')
    if not name or name.startswith('.'):
        return None

    store_size_str = str(obj.get('pri.store.size', obj.get('store.size', '0')))

    return IndexEntry(
        name=name,
        health=str(obj.get('health', '')),
        status=str(obj.get('status', '')),
        pri=int(obj.get('pri', 0)),
        rep=int(obj.get('rep', 0)),
        docs_count=int(obj.get('docs.count', 0)),
        store_size_bytes=_parse_size_to_bytes(store_size_str),
    )


def _parse_text_format(raw_text: str) -> list[dict]:
    """Parse plain text tabular _cat/indices output."""
    lines = raw_text.strip().splitlines()
    if not lines:
        return []

    # Detect column headers (from ?v output)
    col_indices: dict[str, int] | None = None
    first_line_parts = lines[0].lower().split()
    if 'index' in first_line_parts and ('health' in first_line_parts or 'status' in first_line_parts):
        col_indices = {col: i for i, col in enumerate(first_line_parts)}
        lines = lines[1:]  # skip header

    # Parse all lines
    entries: list[IndexEntry] = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        entry = _parse_cat_indices_line(line, col_indices)
        if entry and entry.name and not entry.name.startswith('.'):
            entries.append(entry)

    if not entries:
        return []

    return _build_results(entries)


def _build_results(entries: list[IndexEntry]) -> list[dict]:
    """Group entries by pattern and compute statistics."""
    if not entries:
        return []

    # Group by pattern
    pattern_groups: dict[str, list[tuple[IndexEntry, datetime | None]]] = {}
    for entry in entries:
        pattern, dt = _extract_pattern_and_date(entry.name)
        if pattern not in pattern_groups:
            pattern_groups[pattern] = []
        pattern_groups[pattern].append((entry, dt))

    # Build results
    results: list[dict] = []
    for pattern, group in sorted(pattern_groups.items()):
        total_bytes = sum(e.store_size_bytes for e, _ in group)
        total_gb = total_bytes / (1024 ** 3)

        dates = [dt for _, dt in group if dt is not None]
        min_date = min(dates) if dates else None
        max_date = max(dates) if dates else None

        span_days = 1
        if min_date and max_date and max_date > min_date:
            span_days = (max_date - min_date).days + 1

        avg_daily = total_gb / span_days if span_days > 0 else total_gb

        # Most common shard/replica counts
        pri_counts: dict[int, int] = {}
        rep_counts: dict[int, int] = {}
        for entry, _ in group:
            pri_counts[entry.pri] = pri_counts.get(entry.pri, 0) + 1
            rep_counts[entry.rep] = rep_counts.get(entry.rep, 0) + 1

        most_common_pri = max(pri_counts, key=pri_counts.get) if pri_counts else 0
        most_common_rep = max(rep_counts, key=rep_counts.get) if rep_counts else 0

        results.append({
            'pattern': pattern,
            'index_count': len(group),
            'total_size_gb': round(total_gb, 2),
            'avg_index_size_gb': round(total_gb / len(group), 2) if group else 0,
            'min_date': min_date.strftime('%Y-%m-%d') if min_date else None,
            'max_date': max_date.strftime('%Y-%m-%d') if max_date else None,
            'span_days': span_days if dates else None,
            'avg_daily_ingest_gb': round(avg_daily, 2) if dates else None,
            'primary_shards': most_common_pri,
            'replicas': most_common_rep,
        })

    # Sort by total size descending (largest patterns first)
    results.sort(key=lambda r: r['total_size_gb'], reverse=True)
    return results
