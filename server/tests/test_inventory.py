# Copyright (c) 2026 JG Systems Consulting Ltd. All Rights Reserved.
# SPDX-License-Identifier: LicenseRef-JGSystemsConsulting-Proprietary
"""REQ-13: backward compatibility against git-archive HEAD baseline.

Baseline file generated from `git archive HEAD` pre-uplift commit
(2bd472c), never from the live worktree. Run from server/ with
PYTHONPATH=src.
"""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

BASELINE = Path(__file__).resolve().parent / "tool_inventory_baseline.txt"


def compare_inventories(baseline: dict, live: dict) -> dict:
    """Return failure dict. Empty means compatible. Pure function for oracle."""
    removed = sorted(set(baseline) - set(live))
    changed = {
        name: (baseline[name], live[name])
        for name in baseline
        if name in live and baseline[name] != live[name]
    }
    added = set(live) - set(baseline) - {"get_edit_history"}
    known = {
        "enable_writes_from_env",
        "get_element_edit_history",
        "get_edit_history",
        "disable_writes_from_env",
        "enable_dev_mode_from_env",
        "find_by_name_all",
        "find_by_type_all",
        "create_activity_partition",
        "assign_action_to_partition",
        "set_lifeline_represents",
        "set_call_behavior",
        "create_allocation_matrix",
        "create_nested_connector",
        "create_fmea_table",
    }
    unknown = sorted(added - known)
    failures: dict = {}
    if removed:
        failures["removed"] = removed
    if changed:
        failures["changed"] = changed
    if unknown:
        failures["unknown_added"] = unknown
    return failures


def live_rows():
    from magic_mcp_core.config import DomainConfig
    from magic_mcp_core.domain_server import DomainServer
    from jgsc_sysmlv1_mcp.tools import register_all_v1_tools

    class _NoClient:
        pass

    cfg = DomainConfig(
        mcp_name="inventory",
        endpoint="http://127.0.0.1:9",
        write_token=None,
        bearer_token=None,
        bearer_token_path=None,
        domain_id="sysmlv1",
    )
    server = DomainServer(cfg, client=_NoClient())
    register_all_v1_tools(server)
    tools = asyncio.run(server.mcp.list_tools())
    rows = {}
    for tool in tools:
        props = (tool.inputSchema or {}).get("properties", {})
        rows[tool.name] = sorted(props)
    return rows


def read_baseline():
    rows = {}
    for line in BASELINE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("{"):
            row = json.loads(line)
            rows[row["name"]] = sorted(row["params"])
    return rows


def test_inventory_no_removals_or_signature_changes():
    failures = compare_inventories(read_baseline(), live_rows())
    assert failures == {}, failures


def test_baseline_covers_head_tool_count():
    assert len(read_baseline()) == 133
