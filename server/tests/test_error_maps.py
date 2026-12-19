# Copyright (c) 2026 JG Systems Consulting Ltd. All Rights Reserved.
# SPDX-License-Identifier: LicenseRef-JGSystemsConsulting-Proprietary
"""REQ-47: error-shaped template maps raise, normal payloads pass through."""
from __future__ import annotations

import json

import httpx
import pytest

from jgsc_sysmlv1_mcp.http_client import HttpClient, _raise_on_error_map
from magic_mcp_core.errors import BridgeError


def _resp(payload: dict) -> httpx.Response:
    return httpx.Response(200, json={"success": True, "result": json.dumps(payload), "output": ""})


async def _run(payload: dict) -> dict:
    async def _handler(request: httpx.Request) -> httpx.Response:
        return _resp(payload)

    transport = httpx.MockTransport(_handler)
    client = HttpClient("http://127.0.0.1:9")
    client._client = httpx.AsyncClient(base_url="http://127.0.0.1:9/v1", transport=transport)
    try:
        return await client.get_relationships("abc-123")
    finally:
        await client.aclose()


def _await(coro):
    import asyncio

    return asyncio.run(coro)


def test_error_key_raises():
    with pytest.raises(BridgeError, match="No project open"):
        _await(_run({"error": "No project open"}))


def test_404_problem_map_raises():
    with pytest.raises(BridgeError):
        _await(_run({"type": "https://jgs-sysmlv1-bridge/errors/not-found",
                     "title": "missing", "status": 404, "detail": "no element"}))


def test_profile_unavailable_raises():
    with pytest.raises(BridgeError):
        _await(_run({"type": "https://jgs-sysmlv1-bridge/errors/profile-unavailable",
                     "title": "profile", "status": 503, "detail": "not loaded"}))


def test_normal_payloads_pass_through():
    assert _raise_on_error_map({"outgoing": [], "incoming": []}, "t") is None
    assert _raise_on_error_map({"id": "x", "name": "n", "type": "Block"}, "t") is None
    assert _raise_on_error_map({"error": "", "results": []}, "t") is None
    assert _raise_on_error_map({"success": True, "result": "{}"}, "t") is None
