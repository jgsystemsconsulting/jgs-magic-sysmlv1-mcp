# Copyright (c) 2026 JG Systems Consulting Ltd. All Rights Reserved.
# SPDX-License-Identifier: LicenseRef-JGSystemsConsulting-Proprietary
"""REQ-13 oracle: compare must fail on a mutated baseline copy."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from test_inventory import compare_inventories, read_baseline


def test_oracle_mutated_baseline_fails():
    baseline = read_baseline()
    assert len(baseline) == 133
    mutated = dict(baseline)
    first = sorted(mutated)[0]
    del mutated[first]
    mutated["fake_tool_never_shipped"] = ["parent_id"]
    failures = compare_inventories(mutated, baseline)
    assert failures, "compare passed on known-bad input; oracle void"
    assert "unknown_added" in failures
