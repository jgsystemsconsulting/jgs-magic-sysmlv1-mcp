# Copyright (c) 2026 JG Systems Consulting Ltd. All Rights Reserved.
# SPDX-License-Identifier: LicenseRef-JGSystemsConsulting-Proprietary
"""REQ-45: render oracle. Six templates render realistic ids, parse CONVERSION.

Skips with reason when MSOSA Groovy absent (CI). Mutation check strips one
quote copy and shows oracle failing before green run in session.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS.parent / "src"))

import pytest

REAL_IDS = {
    "activity_id": "_18_0_1_62c0d0a1_1770000000000_111111_1",
    "action_id": "_18_0_1_62c0d0a1_1770000000000_222222_2",
    "partition_id": "_18_0_1_62c0d0a1_1770000000000_333333_3",
    "lifeline_id": "_18_0_1_62c0d0a1_1770000000000_444444_4",
    "property_id": "_18_0_1_62c0d0a1_1770000000000_555555_5",
    "parent_id": "_18_0_1_62c0d0a1_1770000000000_666666_6",
    "source_part_id": "_18_0_1_62c0d0a1_1770000000000_777777_7",
    "source_port_id": "_18_0_1_62c0d0a1_1770000000000_888888_8",
    "target_part_id": "_18_0_1_62c0d0a1_1770000000000_999999_9",
    "target_port_id": "hyphen-id_01-2",
}

TEMPLATES = ("PARTITION_TEMPLATE", "ASSIGN_PARTITION_TEMPLATE", "LIFELINE_TEMPLATE",
             "CALL_BEHAVIOR_TEMPLATE", "ALLOCATION_MATRIX_TEMPLATE", "NESTED_CONNECTOR_TEMPLATE",
             "FMEA_TABLE_TEMPLATE")


def _render_all() -> dict[str, str]:
    from jgsc_sysmlv1_mcp.tools import groovy_ext_tools as g

    out = {}
    for name in TEMPLATES:
        tmpl = getattr(g, name)
        out[name + ".groovy"] = g._render(tmpl, dict(REAL_IDS), {"name": "Probe Name"})
    return out


def _run_oracle(scripts: dict[str, str]) -> subprocess.CompletedProcess:
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        for fname, text in scripts.items():
            (d / fname).write_text(text, encoding="utf-8")
        return subprocess.run([sys.executable, str(TESTS / "parse_phase.py"), str(d)],
                              capture_output=True, text=True, timeout=180)


def test_render_oracle_parses_all_templates():
    scripts = _render_all()
    assert len(scripts) == len(TEMPLATES) == 7
    for fname, text in scripts.items():
        assert "getElementByID('" in text, fname
        assert "ID__" not in text and "NAME__" not in text, fname
    proc = _run_oracle(scripts)
    if proc.returncode == 77:
        pytest.skip("MSOSA Groovy not available")
    assert "parse_fail=0" in proc.stdout, proc.stdout + proc.stderr


def test_render_oracle_negative_control():
    proc = _run_oracle({"broken_syntax.groovy": "def x = ((("})
    if proc.returncode == 77:
        pytest.skip("MSOSA Groovy not available")
    assert proc.returncode != 0
    assert "parse_fail" in proc.stdout


def test_render_oracle_quote_strip_mutation_fails():
    scripts = _render_all()
    first = next(iter(scripts))
    scripts[first] = scripts[first].replace("'", "", 1)
    proc = _run_oracle(scripts)
    if proc.returncode == 77:
        pytest.skip("MSOSA Groovy not available")
    assert proc.returncode != 0, "stripped-quote copy must fail oracle"
