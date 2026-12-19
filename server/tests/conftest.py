# Copyright (c) 2026 JG Systems Consulting Ltd. All Rights Reserved.
# SPDX-License-Identifier: LicenseRef-JGSystemsConsulting-Proprietary
"""Shared fake bridge client and server builder for MCP offline tests."""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from magic_mcp_core.config import DomainConfig  # noqa: E402
from magic_mcp_core.domain_server import DomainServer  # noqa: E402


class FakeClient:
    """Records method calls, returns synthetic payloads, stubs execute_groovy."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []
        self._next = 0
        self.execute_groovy_results: list[dict] = []
        self.dev_mode = True

    def _nid(self, prefix: str) -> str:
        self._next += 1
        return f"{prefix}-{self._next:04d}"

    def _rec(self, method: str, **kwargs):
        self.calls.append((method, dict(kwargs)))
        return {"id": self._nid(method), "type": method, "status": "ok"}

    def methods_called(self, method: str) -> list[dict]:
        return [kw for m, kw in self.calls if m == method]

    def __getattr__(self, name: str):
        if name.startswith("_"):
            raise AttributeError(name)

        async def _method(*args, **kwargs):
            import inspect as _inspect
            if args:
                try:
                    from jgsc_sysmlv1_mcp import http_client as _hc
                    params = list(_inspect.signature(getattr(_hc.HttpClient, name)).parameters)[1:]
                    for pname, val in zip(params, args):
                        kwargs.setdefault(pname, val)
                except (AttributeError, ValueError):
                    kwargs["_args"] = list(args)
            return self._rec(name, **kwargs)

        return _method

    async def execute_groovy(self, script: str):
        self.calls.append(("execute_groovy", {"script": script}))
        if self.execute_groovy_results:
            return self.execute_groovy_results.pop(0)
        return {"success": True, "result": json.dumps({"id": self._nid("groovy")}), "output": ""}


def make_server(client=None):
    from jgsc_sysmlv1_mcp.tools import register_all_v1_tools

    client = client or FakeClient()
    cfg = DomainConfig(
        mcp_name="test",
        endpoint="http://127.0.0.1:9",
        write_token="fake-write-secret",
        bearer_token=None,
        bearer_token_path=None,
        domain_id="sysmlv1",
    )
    server = DomainServer(cfg, client=client)
    register_all_v1_tools(server)
    return server, client


def call_tool(server, name: str, args: dict):
    async def _run():
        return await server.mcp.call_tool(name, args)

    result = asyncio.run(_run())
    # FastMCP call_tool returns (content, result); normalize to payload.
    if isinstance(result, tuple) and len(result) == 2:
        content, payload = result
        if payload is not None:
            return payload
        if content:
            first = content[0]
            text = getattr(first, "text", None)
            if text:
                try:
                    return json.loads(text)
                except (ValueError, TypeError):
                    return text
            return first
        return None
    return result


@pytest.fixture()
def fake():
    return FakeClient()


@pytest.fixture()
def srv(fake):
    server, client = make_server(fake)
    return server
