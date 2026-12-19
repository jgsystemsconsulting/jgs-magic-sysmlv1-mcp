# Copyright (c) 2026 JG Systems Consulting Ltd. All Rights Reserved.
# SPDX-License-Identifier: LicenseRef-JGSystemsConsulting-Proprietary
"""List MCP tool inventory: name plus sorted parameter names via FastMCP list_tools.

Stdlib only. Run from server/ dir with src on PYTHONPATH, or with the
package installed::

    cd server && PYTHONPATH=src python scripts/tool_inventory.py > after.txt

Output: one JSON object per line: {"name": ..., "params": [...]} sorted by name.
"""
from __future__ import annotations

import asyncio
import json
import sys


def main() -> None:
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
    rows = []
    for tool in tools:
        props = (tool.inputSchema or {}).get("properties", {})
        rows.append({"name": tool.name, "params": sorted(props)})
    for row in sorted(rows, key=lambda r: r["name"]):
        print(json.dumps(row))
    print(f"total: {len(rows)} tools", file=sys.stderr)


if __name__ == "__main__":
    main()
