# Copyright (c) 2026 JG Systems Consulting Ltd. All Rights Reserved.
# SPDX-License-Identifier: LicenseRef-JGSystemsConsulting-Proprietary
"""REQ-08..REQ-12, REQ-43: templates, escaping, status taxonomy."""
from __future__ import annotations

from conftest import FakeClient, call_tool, make_server
from magic_mcp_core.errors import BridgeError


class DevOffClient(FakeClient):
    async def execute_groovy(self, script: str):
        self.calls.append(("execute_groovy", {"script": script}))
        raise BridgeError({"type": "https://x/dev-mode-required", "status": 403,
                           "title": "dev", "detail": "call enable_dev_mode"})


class ScriptErrClient(FakeClient):
    async def execute_groovy(self, script: str):
        self.calls.append(("execute_groovy", {"script": script}))
        return {"success": False, "error": "boom", "output": ""}


class NullClient(FakeClient):
    async def execute_groovy(self, script: str):
        self.calls.append(("execute_groovy", {"script": script}))
        return {"success": True, "result": "null", "output": ""}


class DownClient(FakeClient):
    async def execute_groovy(self, script: str):
        self.calls.append(("execute_groovy", {"script": script}))
        raise BridgeError({"type": "https://x/no-session", "status": 503,
                           "title": "down", "detail": "not running"})


OK_ID = "abc-123_X"
PAYLOADS = ["${1+1}", "$name", "lone $ here", "back`tick", "it'''s", "a\\b", "say 'hi'"]


def _script(tool, args):
    server, fake = make_server()
    out = call_tool(server, tool, args)
    assert out["status"] == "ok", out
    scripts = [kw["script"] for m, kw in fake.calls if m == "execute_groovy"]
    assert len(scripts) == 1
    return scripts[0]


def test_templates_use_getelementbyid_group_node_ownedconnector():
    s = _script("create_activity_partition", {"activity_id": OK_ID, "name": "n"})
    assert "project.getElementByID(" in s and "if (act == null)" in s
    assert "getGroup()" in s
    s = _script("assign_action_to_partition", {"action_id": OK_ID, "partition_id": OK_ID})
    assert "getNode()" in s
    s = _script("create_nested_connector", {"parent_id": OK_ID, "source_part_id": OK_ID,
                                            "source_port_id": OK_ID, "target_part_id": OK_ID,
                                            "target_port_id": OK_ID, "name": "c"})
    assert "getOwnedConnector()" in s
    assert "partWithPort" in s
    for tool, args in (("set_lifeline_represents", {"lifeline_id": OK_ID, "property_id": OK_ID}),
                       ("set_call_behavior", {"action_id": OK_ID, "activity_id": OK_ID})):
        s = _script(tool, args)
        assert "project.getElementByID(" in s and "null" in s


def test_no_forbidden_template_tokens():
    import pathlib

    src = pathlib.Path(__file__).resolve().parent.parent.joinpath(
        "src/jgsc_sysmlv1_mcp/tools/groovy_ext_tools.py").read_text(encoding="utf-8")
    for tok in ("findById", "ownedGroup", "ownedNode", "ownedElement", "json.dumps"):
        assert tok not in src, tok


def test_escaping_single_quotes_only():
    import re as _re

    for payload in PAYLOADS:
        s = _script("create_activity_partition", {"activity_id": OK_ID, "name": payload})
        m = _re.search(r"p\.name = ('(?:[^'\\]|\\.)*')", s)
        assert m, payload
        lit = m.group(1)
        assert lit.startswith("'") and lit.endswith("'")
        assert "ID__" not in s and "NAME__" not in s


def test_invalid_input_zero_bridge_calls():
    server, fake = make_server()
    out = call_tool(server, "create_activity_partition", {"activity_id": "bad id!", "name": "n"})
    assert out["status"] == "invalid_input"
    assert [c for c in fake.calls if c[0] == "execute_groovy"] == []
    server2, fake2 = make_server()
    out2 = call_tool(server2, "create_nested_connector",
                     {"parent_id": OK_ID, "source_part_id": "x\x00y", "source_port_id": OK_ID,
                      "target_part_id": OK_ID, "target_port_id": OK_ID})
    assert out2["status"] == "invalid_input"
    assert [c for c in fake2.calls if c[0] == "execute_groovy"] == []


class TransportClient(FakeClient):
    async def execute_groovy(self, script: str):
        self.calls.append(("execute_groovy", {"script": script}))
        raise RuntimeError("socket closed")


def test_status_taxonomy():
    server, _ = make_server(DevOffClient())
    out = call_tool(server, "set_call_behavior", {"action_id": OK_ID, "activity_id": OK_ID})
    assert out["status"] == "dev_mode_off"
    server, _ = make_server(ScriptErrClient())
    out = call_tool(server, "set_call_behavior", {"action_id": OK_ID, "activity_id": OK_ID})
    assert out["status"] == "script_error" and "boom" in out["detail"]
    server, _ = make_server(NullClient())
    out = call_tool(server, "create_activity_partition", {"activity_id": OK_ID, "name": "n"})
    assert out["status"] == "no_value"
    server, _ = make_server(DownClient())
    out = call_tool(server, "create_activity_partition", {"activity_id": OK_ID, "name": "n"})
    assert out["status"] == "bridge_not_ready"
    server, _ = make_server(TransportClient())
    out = call_tool(server, "create_activity_partition", {"activity_id": OK_ID, "name": "n"})
    assert out["status"] == "transport_error"
    server, fake = make_server()
    out = call_tool(server, "create_activity_partition", {"activity_id": OK_ID, "name": "bad\x01name"})
    assert out["status"] == "invalid_input"
    assert [c for c in fake.calls if c[0] == "execute_groovy"] == []


def test_nested_connector_partwithport_role_mapping():
    s = _script("create_nested_connector", {"parent_id": OK_ID, "source_part_id": "SRC-part",
                                            "source_port_id": "SP-port", "target_part_id": "TGT-part",
                                            "target_port_id": "QP-port", "name": "c"})
    assert "e1.partWithPort = src" in s and "e1.role = sp" in s
    assert "e2.partWithPort = tgt" in s and "e2.role = qp" in s


def test_allocation_matrix_unavailable_gate():
    import pathlib

    server, fake = make_server()
    out = call_tool(server, "create_allocation_matrix", {"parent_id": OK_ID, "name": "m"})
    assert out["status"] == "unavailable"
    assert "list_diagram_kinds" in out["diagnostic"]
    assert [c for c in fake.calls if c[0] == "execute_groovy"] == []

    src = pathlib.Path(__file__).resolve().parent.parent.joinpath(
        "src/jgsc_sysmlv1_mcp/tools/groovy_ext_tools.py").read_text(encoding="utf-8")
    assert "MATRIX_PROVEN" in src
    assert "ALLOCATION_MATRIX_PROVEN = False" in src


class CsraAbsentClient(FakeClient):
    """CSRA sentinel: bridge ran the template, no table came back."""

    async def execute_groovy(self, script: str):
        self.calls.append(("execute_groovy", {"script": script}))
        return {"success": True, "result": "CSRA_ABSENT", "output": ""}


class OkNoIdClient(FakeClient):
    """Mutant: bridge claims ok but returns no table id."""

    async def execute_groovy(self, script: str):
        self.calls.append(("execute_groovy", {"script": script}))
        return {"success": True, "result": "{\"status\": \"ok\"}", "output": ""}


FMEA_ARGS = {"parent_id": OK_ID, "name": "FMEA Black Box"}


def test_fmea_table_csra_absent_records_gap_no_table():
    server, fake = make_server(CsraAbsentClient())
    out = call_tool(server, "create_fmea_table", FMEA_ARGS)
    assert out["status"] == "csra_absent", out
    assert "id" not in out, out
    assert "native" in out["diagnostic"]
    scripts = [kw["script"] for m, kw in fake.calls if m == "execute_groovy"]
    assert len(scripts) == 1 and "getElementByID('" + OK_ID + "')" in scripts[0]


def test_fmea_table_ok_without_id_is_no_value():
    server, _ = make_server(OkNoIdClient())
    out = call_tool(server, "create_fmea_table", FMEA_ARGS)
    assert out["status"] == "no_value", out


def test_fmea_table_payloads_stay_single_quoted_or_rejected():
    import re as _re

    for payload in PAYLOADS:
        server, fake = make_server()
        out = call_tool(server, "create_fmea_table",
                        {"parent_id": payload, "name": payload})
        if out["status"] == "invalid_input":
            assert [c for c in fake.calls if c[0] == "execute_groovy"] == [], payload
            continue
        scripts = [kw["script"] for m, kw in fake.calls if m == "execute_groovy"]
        assert len(scripts) == 1, payload
        assert "getElementByID('" in scripts[0] and "ID__" not in scripts[0], payload


def test_fmea_table_dev_secret_gated():
    server, _ = make_server(DevOffClient())
    out = call_tool(server, "create_fmea_table", FMEA_ARGS)
    assert out["status"] == "dev_mode_off", out
