"""Parser for OpenSearch ISM (Index State Management) policies.

Extracts rollover conditions and retention periods from ISM policy JSON.
Supports both single policy and multiple policy formats.

ISM policy structure:
{
  "policy": {
    "policy_id": "...",
    "states": [
      {
        "name": "hot",
        "actions": [{ "rollover": { "min_size": "50gb", "min_index_age": "1d" } }],
        "transitions": [{ "state_name": "delete", "conditions": { "min_index_age": "30d" } }]
      },
      {
        "name": "delete",
        "actions": [{ "delete": {} }]
      }
    ]
  }
}
"""

import json
import re
from dataclasses import dataclass


@dataclass
class ISMRolloverConfig:
    """Extracted rollover and retention config from an ISM policy."""
    policy_id: str
    rollover_size_gb: float | None = None
    rollover_age_days: float | None = None
    rollover_doc_count: int | None = None
    retention_days: float | None = None
    delete_age_days: float | None = None
    index_patterns: list[str] | None = None


def _parse_duration_to_days(duration_str: str) -> float | None:
    """Parse an ISM duration string to days.

    Supports: 1d, 7d, 24h, 30m, 720h, etc.
    """
    if not duration_str:
        return None
    duration_str = duration_str.strip().lower()

    match = re.match(r'^(\d+(?:\.\d+)?)\s*(d|h|m|s|ms)$', duration_str)
    if not match:
        return None

    value = float(match.group(1))
    unit = match.group(2)

    if unit == 'd':
        return value
    elif unit == 'h':
        return value / 24
    elif unit == 'm':
        return value / (24 * 60)
    elif unit == 's':
        return value / (24 * 3600)
    elif unit == 'ms':
        return value / (24 * 3600 * 1000)
    return None


def _parse_size_to_gb(size_str: str) -> float | None:
    """Parse an ISM size string to GB.

    Supports: 50gb, 1tb, 500mb, etc.
    """
    if not size_str:
        return None
    size_str = size_str.strip().lower()

    match = re.match(r'^(\d+(?:\.\d+)?)\s*(tb|gb|mb|kb|b)$', size_str)
    if not match:
        return None

    value = float(match.group(1))
    unit = match.group(2)

    multipliers = {'b': 1/(1024**3), 'kb': 1/(1024**2), 'mb': 1/1024, 'gb': 1, 'tb': 1024}
    return value * multipliers.get(unit, 1)


def _extract_from_policy(policy_obj: dict) -> ISMRolloverConfig | None:
    """Extract rollover and retention config from a single ISM policy object."""
    policy = policy_obj.get('policy', policy_obj)
    policy_id = (
        policy.get('policy_id')
        or policy_obj.get('_id')
        or policy_obj.get('policy_id', 'unknown')
    )

    states = policy.get('states', [])
    if not states:
        return None

    # Also extract index patterns for matching
    ism_templates = policy.get('ism_template', [])
    index_patterns: list[str] = []
    for tmpl in ism_templates:
        index_patterns.extend(tmpl.get('index_patterns', []))

    config = ISMRolloverConfig(policy_id=policy_id)
    if index_patterns:
        config.index_patterns = index_patterns

    for state in states:
        actions = state.get('actions', [])
        transitions = state.get('transitions', [])

        # Check actions for rollover
        for action in actions:
            rollover = action.get('rollover', action.get('retry', {}).get('rollover'))
            if rollover and isinstance(rollover, dict):
                if 'min_size' in rollover:
                    config.rollover_size_gb = _parse_size_to_gb(str(rollover['min_size']))
                if 'min_index_age' in rollover:
                    config.rollover_age_days = _parse_duration_to_days(str(rollover['min_index_age']))
                if 'min_doc_count' in rollover:
                    try:
                        config.rollover_doc_count = int(rollover['min_doc_count'])
                    except (ValueError, TypeError):
                        pass

            # Check for delete action — the state's transition age is the retention
            if 'delete' in action:
                # This state performs deletion. Check transitions TO this state
                # from other states to find the retention age.
                pass

        # Check transitions for retention (min_index_age to delete state)
        for transition in transitions:
            conditions = transition.get('conditions', {})
            if 'min_index_age' in conditions:
                age = _parse_duration_to_days(str(conditions['min_index_age']))
                if age is not None:
                    # Track the largest age as potential retention
                    if config.delete_age_days is None or age > config.delete_age_days:
                        config.delete_age_days = age

    # The retention period is the delete age (time from index creation to deletion)
    config.retention_days = config.delete_age_days

    # Only return if we found at least rollover or retention info
    if config.rollover_size_gb or config.rollover_age_days or config.retention_days:
        return config
    return None


def parse_ism_policies(raw_text: str) -> list[dict]:
    """Parse ISM policy JSON and return extracted rollover/retention configs.

    Accepts:
      - Single policy: {"policy": {...}}
      - Multiple policies: {"policies": [{"policy": {...}}, ...]}
      - Array of policies: [{"policy": {...}}, ...]
      - GET _plugins/_ism/policies response format

    Returns list of dicts with:
      - policy_id: string
      - rollover_size_gb: float | null
      - rollover_age_days: float | null
      - rollover_doc_count: int | null
      - retention_days: float | null
    """
    text = raw_text.strip()
    if not text:
        return []

    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return []

    policies_to_parse: list[dict] = []

    if isinstance(data, list):
        # Could be [{"policies": [...]}, ...] or [{"policy": {...}}, ...]
        for item in data:
            if isinstance(item, dict):
                if 'policies' in item:
                    policies_to_parse.extend(item['policies'])
                elif 'policy' in item:
                    policies_to_parse.append(item)
                elif 'states' in item:
                    policies_to_parse.append({'policy': item})
                else:
                    policies_to_parse.append(item)
    elif isinstance(data, dict):
        if 'policies' in data:
            policies_to_parse = data['policies']
        elif 'policy' in data:
            policies_to_parse = [data]
        elif 'states' in data:
            policies_to_parse = [{'policy': data}]
        else:
            policies_to_parse = [data]

    results: list[dict] = []
    for policy_obj in policies_to_parse:
        config = _extract_from_policy(policy_obj)
        if config:
            results.append({
                'policy_id': config.policy_id,
                'rollover_size_gb': round(config.rollover_size_gb, 2) if config.rollover_size_gb else None,
                'rollover_age_days': round(config.rollover_age_days, 2) if config.rollover_age_days else None,
                'rollover_doc_count': config.rollover_doc_count,
                'retention_days': round(config.retention_days, 2) if config.retention_days else None,
                'index_patterns': config.index_patterns or [],
            })

    return results
