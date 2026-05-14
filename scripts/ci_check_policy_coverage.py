#!/usr/bin/env python
"""
CI script: ensures governance policy coverage across required categories.
Every required category must have at least one active policy.
"""
import sys
import yaml
from pathlib import Path

REQUIRED_CATEGORIES = {"pii", "quality"}  # minimum required coverage

policies_dir = Path(__file__).parent.parent / "policies"
found_categories = set()

for policy_file in policies_dir.glob("*.yaml"):
    docs = list(yaml.safe_load_all(policy_file.read_text()))
    for doc in docs:
        if doc and doc.get("is_active", True):
            found_categories.add(doc.get("category", ""))

missing = REQUIRED_CATEGORIES - found_categories
print(f"Policy categories found: {sorted(found_categories)}")

if missing:
    print(f"\n❌ Missing required policy categories: {missing}")
    sys.exit(1)

print("✅ Policy coverage check passed.")
