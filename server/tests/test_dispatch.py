# Copyright (c) 2026 JG Systems Consulting Ltd. All Rights Reserved.
# SPDX-License-Identifier: LicenseRef-JGSystemsConsulting-Proprietary
"""REQ-01/REQ-02: M1/M2 dispatch. Each tool hits exactly one client method."""
from __future__ import annotations

import inspect

from conftest import call_tool


def test_m1_list_layout_styles_takes_diagram_id(srv, fake):
    out = call_tool(srv, "list_layout_styles", {"diagram_id": "d1"})
    assert out["status"] == "ok"
    assert fake.methods_called("list_layout_styles") == [{"diagram_id": "d1"}]


def test_m2_compare_layout_styles_single_dispatch(srv, fake):
    out = call_tool(srv, "compare_layout_styles", {"diagram_id": "d9"})
    assert out["status"] == "ok"
    assert fake.methods_called("compare_layout_styles") == [{"diagram_id": "d9"}]


def test_m2_get_edit_history_element_path(srv, fake):
    out = call_tool(srv, "get_element_edit_history", {"element_id": "e1"})
    assert out["status"] == "ok"
    assert fake.methods_called("get_edit_history") == [{"element_id": "e1"}]
    assert fake.methods_called("get_edit_history_stack") == []


def test_m2_client_methods_distinct():
    from jgsc_sysmlv1_mcp import http_client as hc

    src = inspect.getsource(hc)
    assert src.count("async def get_edit_history(") == 1
    assert src.count("async def list_layout_styles(") == 1
    assert src.count("async def compare_layout_styles(") == 1
    assert "async def get_edit_history_stack(" in src
    sig_elem = inspect.signature(hc.HttpClient.get_edit_history)
    sig_stack = inspect.signature(hc.HttpClient.get_edit_history_stack)
    assert list(sig_elem.parameters) == ["self", "element_id"]
    assert list(sig_stack.parameters) == ["self", "max_entries"]
