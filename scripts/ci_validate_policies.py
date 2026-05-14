#!/usr/bin/env python
"""
CI script: validates all YAML governance policy files against the expected schema.
Fails the pipeline if any policy is malformed or missing required keys.
"""
import sys
import os
import yaml
from pathlib import Path

REQUIRED_KEYS = {"name", "description", "category", "severity", "rule_type", "rule_definition"}
VALID_SEVERITIES = {"info", "low", "medium", "high", "critical"}
VALID_RULE_TYPES = {"metadata_check", "column_check", "quality_check"}
VALID_CATEGORIES = {"pii", "quality", "retention", "access", "lineage"}

policies_dir = Path(__file__).parent.parent / "policies"
errors = []
loaded = 0

for policy_file in policies_dir.glob("*.yaml"):
    try:
        docs = list(yaml.safe_load_all(policy_file.read_text()))
        # Skip empty docs (e.g. comment-only files)
        docs = [d for d in docs if d]
        for doc in docs:
            missing = REQUIRED_KEYS - set(doc.keys())
            if missing:
                errors.append(f"{policy_file.name}: missing keys: {missing}")
                continue
            if doc["severity"] not in VALID_SEVERITIES:
                errors.append(f"{policy_file.name}: invalid severity '{doc['severity']}'")
            if doc["rule_type"] not in VALID_RULE_TYPES:
                errors.append(f"{policy_file.name}: invalid rule_type '{doc['rule_type']}'")
            if doc["category"] not in VALID_CATEGORIES:
                errors.append(f"{policy_file.name}: unknown category '{doc['category']}'")
            if not doc.get("rule_definition"):
                errors.append(f"{policy_file.name}: rule_definition is empty")
            loaded += 1
    except yaml.YAMLError as e:
        errors.append(f"{policy_file.name}: YAML parse error: {e}")

print(f"Validated {loaded} policy document(s) from {policies_dir}")

if errors:
    print("\n❌ Policy validation FAILED:")
    for e in errors:
        print(f"   • {e}")
    sys.exit(1)

print("✅ All governance policies are valid.")
