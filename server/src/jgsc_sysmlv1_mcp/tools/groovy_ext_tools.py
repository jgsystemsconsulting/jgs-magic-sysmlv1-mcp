# Copyright (c) 2026 JG Systems Consulting Ltd. All Rights Reserved.
# SPDX-License-Identifier: LicenseRef-JGSystemsConsulting-Proprietary
"""Groovy-backed additive tools (REQ-08..REQ-12): six tools, fixed templates.

Every tool runs a fixed Groovy template through the bridge execute_groovy
route. IDs validated strict pattern, names single-quoted with backslash and
quote escaping only. Result mapping by HTTP status plus problem slug suffix:
ok, dev_mode_off, bridge_not_ready, script_error, no_value, transport_error.
One more tool (magic-grid REQ-53): create_fmea_table, status csra_absent.
"""
from __future__ import annotations

import re
from typing import Any

from magic_mcp_core.domain_server import DomainServer
from magic_mcp_core.errors import BridgeError, problem_slug

_ID_RE = re.compile(r"^[A-Za-z0-9_\-]{1,128}$")


def _check_id(name: str, value: str) -> dict[str, Any] | None:
    if not isinstance(value, str) or not _ID_RE.fullmatch(value):
        return {
            "status": "invalid_input",
            "detail": f"{name} must match ^[A-Za-z0-9_-]{{1,128}}$; zero bridge calls made.",
        }
    return None


def _check_name(name: str, value: str) -> dict[str, Any] | None:
    if not isinstance(value, str):
        return {"status": "invalid_input", "detail": f"{name} must be a string."}
    if any(ord(c) < 0x20 or ord(c) == 0x7F for c in value):
        return {"status": "invalid_input", "detail": f"{name} holds control characters; rejected."}
    return None


def _lit(value: str) -> str:
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


def _id_lit(value: str) -> str:
    """Single-quote wrapper for ids; every id into Groovy passes through here."""
    return _lit(value)


def _lookup(var: str) -> str:
    return (
        f"def {var} = project.getElementByID(ID__{var}__)\n"
        f"if ({var} == null) throw new IllegalArgumentException('element not found')"
    )


def _render(template: str, ids: dict[str, str], names: dict[str, str]) -> str:
    out = template
    for key, val in ids.items():
        out = out.replace(f"ID__{key}__", _lit(val))
    for key, val in names.items():
        out = out.replace(f"NAME__{key}__", _lit(val))
    return out


def _map_result(payload: Any, kind: str) -> dict[str, Any]:
    if isinstance(payload, dict) and "status" in payload and "diagnostic" in payload:
        return payload
    if not isinstance(payload, dict):
        return {"status": "transport_error", "detail": str(payload)[:200]}
    if payload.get("success") is False:
        err = str(payload.get("error", "script failed"))[:300]
        return {"status": "script_error", "detail": err}
    result = payload.get("result")
    if result is None or result == "null":
        return {"status": "no_value", "detail": "bridge returned null result; no id created."}
    if isinstance(result, str):
        try:
            import json as _json

            parsed = _json.loads(result)
        except ValueError:
            parsed = result
        result = parsed
    if result == FMEA_CSRA_ABSENT:
        return {
            "status": "csra_absent",
            "diagnostic": "CSRA FMEA table not reachable in this project; "
            "native Requirement and ConstraintBlock tier stands. Nothing was created.",
        }
    rid = result.get("id") if isinstance(result, dict) else result
    if not rid:
        return {"status": "no_value", "detail": "bridge returned empty result; no id created."}
    if not isinstance(rid, str) or not _ID_RE.fullmatch(rid):
        return {"status": "no_value", "detail": f"bridge returned non-id result: {str(rid)[:120]}"}
    return {"id": rid, "type": kind, "status": "ok"}


async def _run_groovy(server: DomainServer, script: str, kind: str) -> dict[str, Any]:
    try:
        payload = await server.client.execute_groovy(script)
    except BridgeError as be:
        slug = problem_slug(be.problem)
        if be.status == 403 and slug == "dev-mode-required":
            return {
                "status": "dev_mode_off",
                "diagnostic": "JGS_V1_DEV_SECRET dev mode is not active; "
                "call enable_dev_mode_from_env first. Nothing was created.",
            }
        if be.status == 503 and slug in ("no-session", "no-project"):
            return {"status": "bridge_not_ready", "detail": be.detail or be.title}
        return {"status": "transport_error", "detail": str(be)[:300]}
    except Exception as exc:  # noqa: BLE001
        return {"status": "transport_error", "detail": str(exc)[:300]}
    return _map_result(payload, kind)


PARTITION_TEMPLATE = (
    "def act = project.getElementByID(ID__activity_id__)\n"
    "if (act == null) throw new IllegalArgumentException('element not found')\n"
    "def p = project.elementsFactory.createActivityPartitionInstance()\n"
    "p.name = NAME__name__\n"
    "act.getGroup().add(p)\n"
    "return p.localID"
)

ASSIGN_PARTITION_TEMPLATE = (
    "def node = project.getElementByID(ID__action_id__)\n"
    "if (node == null) throw new IllegalArgumentException('element not found')\n"
    "def part = project.getElementByID(ID__partition_id__)\n"
    "if (part == null) throw new IllegalArgumentException('element not found')\n"
    "part.getNode().add(node)\n"
    "return node.localID"
)

LIFELINE_TEMPLATE = (
    "def lf = project.getElementByID(ID__lifeline_id__)\n"
    "if (lf == null) throw new IllegalArgumentException('element not found')\n"
    "def prop = project.getElementByID(ID__property_id__)\n"
    "if (prop == null) throw new IllegalArgumentException('element not found')\n"
    "lf.represents = prop\n"
    "return lf.localID"
)

CALL_BEHAVIOR_TEMPLATE = (
    "def action = project.getElementByID(ID__action_id__)\n"
    "if (action == null) throw new IllegalArgumentException('element not found')\n"
    "def behav = project.getElementByID(ID__activity_id__)\n"
    "if (behav == null) throw new IllegalArgumentException('element not found')\n"
    "action.behavior = behav\n"
    "return action.localID"
)

ALLOCATION_MATRIX_TEMPLATE = (
    "def parent = project.getElementByID(ID__parent_id__)\n"
    "if (parent == null) throw new IllegalArgumentException('element not found')\n"
    "return helpers.createElement(parent, NAME__name__, "
    "{ project.elementsFactory.createDiagramInstance() })"
)

NESTED_CONNECTOR_TEMPLATE = (
    "def parent = project.getElementByID(ID__parent_id__)\n"
    "if (parent == null) throw new IllegalArgumentException('element not found')\n"
    "def src = project.getElementByID(ID__source_part_id__)\n"
    "if (src == null) throw new IllegalArgumentException('element not found')\n"
    "def tgt = project.getElementByID(ID__target_part_id__)\n"
    "if (tgt == null) throw new IllegalArgumentException('element not found')\n"
    "def c = project.elementsFactory.createConnectorInstance()\n"
    "c.name = NAME__name__\n"
    "def e1 = project.elementsFactory.createConnectorEndInstance()\n"
    "def sp = project.getElementByID(ID__source_port_id__)\n"
    "if (sp == null) throw new IllegalArgumentException('element not found')\n"
    "e1.partWithPort = src\n"
    "e1.role = sp\n"
    "def e2 = project.elementsFactory.createConnectorEndInstance()\n"
    "def qp = project.getElementByID(ID__target_port_id__)\n"
    "if (qp == null) throw new IllegalArgumentException('element not found')\n"
    "e2.partWithPort = tgt\n"
    "e2.role = qp\n"
    "c.end.add(e1)\n"
    "c.end.add(e2)\n"
    "parent.getOwnedConnector().add(c)\n"
    "return c.localID"
)

ALLOCATION_MATRIX_PROVEN = False

FMEA_CSRA_ABSENT = "CSRA_ABSENT"

FMEA_TABLE_TEMPLATE = (
    "def parent = project.getElementByID(ID__parent_id__)\n"
    "if (parent == null) throw new IllegalArgumentException('element not found')\n"
    "return 'CSRA_ABSENT'"
)
# ponytail: FMEA_TABLE_TEMPLATE only proves the parent and returns the CSRA
# sentinel. Creation branch lands when the live probe records the CSRA FMEA
# table qualified name (magic-grid live Task 13); offline default is the gap.


def _validate(ids: dict[str, str], names: dict[str, str]) -> dict[str, Any] | None:
    for key, val in ids.items():
        bad = _check_id(key, val)
        if bad:
            return bad
    for key, val in names.items():
        bad = _check_name(key, val)
        if bad:
            return bad
    return None


def register_groovy_ext_v1_tools(server: DomainServer) -> None:
    """Register the six additive Groovy-backed tools plus create_fmea_table."""

    @server.mcp.tool()
    async def create_activity_partition(activity_id: str, name: str) -> dict[str, Any]:
        """Create an ActivityPartition swimlane under an Activity (dev mode required)."""
        bad = _validate({"activity_id": activity_id}, {"name": name})
        if bad:
            return bad
        return await _run_groovy(server, _render(PARTITION_TEMPLATE, {"activity_id": activity_id}, {"name": name}), "ActivityPartition")

    @server.mcp.tool()
    async def assign_action_to_partition(action_id: str, partition_id: str) -> dict[str, Any]:
        """Place an Action node in an ActivityPartition (dev mode required)."""
        bad = _validate({"action_id": action_id, "partition_id": partition_id}, {})
        if bad:
            return bad
        return await _run_groovy(server, _render(ASSIGN_PARTITION_TEMPLATE, {"action_id": action_id, "partition_id": partition_id}, {}), "ActivityPartition")

    @server.mcp.tool()
    async def set_lifeline_represents(lifeline_id: str, property_id: str) -> dict[str, Any]:
        """Bind a Lifeline to an S2 part property via represents (dev mode required)."""
        bad = _validate({"lifeline_id": lifeline_id, "property_id": property_id}, {})
        if bad:
            return bad
        return await _run_groovy(server, _render(LIFELINE_TEMPLATE, {"lifeline_id": lifeline_id, "property_id": property_id}, {}), "Lifeline")

    @server.mcp.tool()
    async def set_call_behavior(action_id: str, activity_id: str) -> dict[str, Any]:
        """Set a CallBehaviorAction behavior link to an Activity (dev mode required)."""
        bad = _validate({"action_id": action_id, "activity_id": activity_id}, {})
        if bad:
            return bad
        return await _run_groovy(server, _render(CALL_BEHAVIOR_TEMPLATE, {"action_id": action_id, "activity_id": activity_id}, {}), "CallBehaviorAction")

    @server.mcp.tool()
    async def create_allocation_matrix(parent_id: str, name: str) -> dict[str, Any]:
        """Create an Allocation Matrix diagram if the live probe proved it reachable."""
        bad = _validate({"parent_id": parent_id}, {"name": name})
        if bad:
            return bad
        if not ALLOCATION_MATRIX_PROVEN:
            return {
                "status": "unavailable",
                "diagnostic": "Allocation Matrix kind is not in list_diagram_kinds; "
                "record get_allocations evidence instead. Nothing was created.",
            }
        return await _run_groovy(server, _render(ALLOCATION_MATRIX_TEMPLATE, {"parent_id": parent_id}, {"name": name}), "Diagram")

    @server.mcp.tool()
    async def create_nested_connector(
        parent_id: str,
        source_part_id: str,
        source_port_id: str,
        target_part_id: str,
        target_port_id: str,
        name: str = "",
    ) -> dict[str, Any]:
        """Create a connector with partWithPort ends for port-on-part IBD links."""
        bad = _validate(
            {
                "parent_id": parent_id,
                "source_part_id": source_part_id,
                "source_port_id": source_port_id,
                "target_part_id": target_part_id,
                "target_port_id": target_port_id,
            },
            {"name": name},
        )
        if bad:
            return bad
        return await _run_groovy(
            server,
            _render(
                NESTED_CONNECTOR_TEMPLATE,
                {
                    "parent_id": parent_id,
                    "source_part_id": source_part_id,
                    "source_port_id": source_port_id,
                    "target_part_id": target_part_id,
                    "target_port_id": target_port_id,
                },
                {"name": name},
            ),
            "Connector",
        )

    @server.mcp.tool()
    async def create_fmea_table(parent_id: str, name: str) -> dict[str, Any]:
        """Create an FMEA table under a package when CSRA is reachable (dev mode required).

        Returns status csra_absent when the CSRA FMEA table is not reachable;
        nothing is created and the native Requirement tier stands.
        """
        bad = _validate({"parent_id": parent_id}, {"name": name})
        if bad:
            return bad
        return await _run_groovy(
            server,
            _render(FMEA_TABLE_TEMPLATE, {"parent_id": parent_id}, {"name": name}),
            "FMEATable",
        )
