# SPDX-FileCopyrightText: 2026 Piantando S.r.l. Societa Benefit and contributors
# SPDX-License-Identifier: EUPL-1.2
"""Validates data/*/authorities.json against the schema and checks unique ids."""
import json
import sys
from pathlib import Path

import jsonschema

root = Path(__file__).resolve().parent.parent
validator = jsonschema.Draft202012Validator(json.loads((root / "schema" / "authority.schema.json").read_text()))
failed = False
for path in sorted(root.glob("data/*/authorities.json")):
    records = json.loads(path.read_text(encoding="utf-8"))
    errors = [f"{r.get('id')}: {e.message}" for r in records for e in validator.iter_errors(r)]
    ids = [r["id"] for r in records]
    dupes = sorted({i for i in ids if ids.count(i) > 1}) if len(ids) != len(set(ids)) else []
    print(f"{path.relative_to(root)}: {len(records)} records, {len(errors)} schema errors, {len(dupes)} duplicate ids")
    for line in errors[:20] + [f"duplicate id {d}" for d in dupes[:20]]:
        print("  " + line)
    failed |= bool(errors or dupes)
sys.exit(1 if failed else 0)
