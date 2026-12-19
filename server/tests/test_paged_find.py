# Copyright (c) 2026 JG Systems Consulting Ltd. All Rights Reserved.
# SPDX-License-Identifier: LicenseRef-JGSystemsConsulting-Proprietary
"""REQ-07: _all finds read bridge `results`, single call, no offset."""
from __future__ import annotations

from conftest import FakeClient, call_tool, make_server


class TemplateShapeClient(FakeClient):
    """Fake bridge returning real template shape {results, count, truncated}."""

    def __init__(self, total: int):
        super().__init__()
        self._items = [{"id": f"e-{i:04d}"} for i in range(total)]

    async def find_by_name(self, name: str, max_results: int = 5000):
        self.calls.append(("find_by_name", {"name": name, "max_results": max_results}))
        return {"results": self._items, "count": len(self._items), "truncated": True}

    async def find_by_type(self, type_name: str, max_results: int = 5000):
        self.calls.append(("find_by_type", {"type_name": type_name, "max_results": max_results}))
        return {"results": self._items[:130], "count": 130}


def test_find_by_name_all_reads_results_single_call():
    server, fake = make_server(TemplateShapeClient(130))
    out = call_tool(server, "find_by_name_all", {"name": "SN"})
    assert out["count"] == 130
    assert out["truncated"] is True
    calls = [kw for m, kw in fake.calls if m == "find_by_name"]
    assert len(calls) == 1
    assert calls[0]["max_results"] >= 200
    assert "offset" not in calls[0]
    assert "matches" not in calls[0]


def test_find_by_type_all_defaults_truncated_false():
    server, fake = make_server(TemplateShapeClient(130))
    out = call_tool(server, "find_by_type_all", {"type_name": "Requirement"})
    assert out["count"] == 130
    assert out["truncated"] is False
    assert len([kw for m, kw in fake.calls if m == "find_by_type"]) == 1


def test_legacy_finds_still_registered(srv):
    import asyncio

    names = sorted(t.name for t in asyncio.run(srv.mcp.list_tools()))
    assert "find_by_name" in names
    assert "find_by_type" in names
