# Copyright (c) 2026 JG Systems Consulting Ltd. All Rights Reserved.
# SPDX-License-Identifier: LicenseRef-JGSystemsConsulting-Proprietary
"""REQ-01/REQ-02: M1/M2 dispatch. Each tool hits exactly one client method."""
from __future__ import annotations

import inspect

from conftest import call_tool


def test_m1_list_layout_styles_is_global_no_arg(srv, fake):
    out = call_tool(srv, "list_layout_styles", {})
    assert out["status"] == "ok"
    assert fake.methods_called("list_layout_styles") == [{}]


def test_m2_compare_layout_styles_single_dispatch(srv, fake):
    out = call_tool(srv, "compare_layout_styles", {"diagram_id": "d9"})
    assert out["status"] == "ok"
    assert fake.methods_called("compare_layout_styles") == [{"diagram_id": "d9"}]


def test_m2_get_edit_history_max_entries_path(srv, fake):
    out = call_tool(srv, "get_edit_history", {"max_entries": 5})
    assert out["status"] == "ok"
    assert fake.methods_called("get_edit_history") == [{"max_entries": 5}]


def test_m2_client_methods_distinct():
    from jgsc_sysmlv1_mcp import http_client as hc

    src = inspect.getsource(hc)
    assert src.count("async def get_edit_history(") == 1
    assert src.count("async def list_layout_styles(") == 1
    assert src.count("async def compare_layout_styles(") == 1
    assert "get_edit_history_stack" not in src
    sig = inspect.signature(hc.HttpClient.get_edit_history)
    assert list(sig.parameters) == ["self", "max_entries"]
    sig = inspect.signature(hc.HttpClient.list_layout_styles)
    assert list(sig.parameters) == ["self"]
