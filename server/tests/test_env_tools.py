# Copyright (c) 2026 JG Systems Consulting Ltd. All Rights Reserved.
# SPDX-License-Identifier: LicenseRef-JGSystemsConsulting-Proprietary
"""REQ-05/REQ-06: env-secret tools read server env, never expose secret."""
from __future__ import annotations

import os

import pytest

from conftest import call_tool, make_server
from magic_mcp_core.config import DomainConfig
from magic_mcp_core.domain_server import DomainServer


def _server_with_token(token):
    from jgsc_sysmlv1_mcp.tools import register_all_v1_tools
    from conftest import FakeClient

    fake = FakeClient()
    cfg = DomainConfig(
        mcp_name="test",
        endpoint="http://127.0.0.1:9",
        write_token=token,
        bearer_token=None,
        bearer_token_path=None,
        domain_id="sysmlv1",
    )
    server = DomainServer(cfg, client=fake)
    register_all_v1_tools(server)
    return server, fake


def test_enable_writes_from_env_present(monkeypatch):
    monkeypatch.delenv("JGS_V1_WRITE_SECRET", raising=False)
    server, fake = _server_with_token("server-side-secret")
    out = call_tool(server, "enable_writes_from_env", {})
    assert out["status"] == "ok"
    assert fake.methods_called("enable_writes") == [{"secret": "server-side-secret"}]
    assert "server-side-secret" not in str(out)


def test_enable_writes_from_env_absent(monkeypatch):
    monkeypatch.delenv("JGS_V1_WRITE_SECRET", raising=False)
    server, fake = _server_with_token(None)
    out = call_tool(server, "enable_writes_from_env", {})
    assert out["status"] == "writes_disabled"
    assert "JGS_V1_WRITE_SECRET" in out["diagnostic"]
    assert fake.methods_called("enable_writes") == []


def test_dev_mode_from_env_present(monkeypatch):
    monkeypatch.setenv("JGS_V1_DEV_SECRET", "dev-secret")
    server, fake = _server_with_token(None)
    out = call_tool(server, "enable_dev_mode_from_env", {})
    assert out["status"] == "ok"
    assert fake.methods_called("enable_dev_mode") == [{"secret": "dev-secret"}]
    assert "dev-secret" not in str(out)


def test_dev_mode_from_env_absent(monkeypatch):
    monkeypatch.delenv("JGS_V1_DEV_SECRET", raising=False)
    server, fake = _server_with_token(None)
    out = call_tool(server, "enable_dev_mode_from_env", {})
    assert out["status"] == "dev_mode_off"
    assert "JGS_V1_DEV_SECRET" in out["diagnostic"]
    assert fake.methods_called("enable_dev_mode") == []


def test_legacy_secret_tools_still_registered(srv):
    import asyncio

    names = sorted(t.name for t in asyncio.run(srv.mcp.list_tools()))
    assert "enable_writes" in names
    assert "enable_dev_mode" in names
