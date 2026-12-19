# Copyright (c) 2026 JG Systems Consulting Ltd. All Rights Reserved.
# SPDX-License-Identifier: LicenseRef-JGSystemsConsulting-Proprietary
"""Safety/write-gate tools for the SysML v1 MCP bridge."""
from __future__ import annotations
from typing import Any
import os

from magic_mcp_core.domain_server import DomainServer


def register_safety_v1_tools(server: DomainServer) -> None:
    """Register v1 safety/write-gate tools."""

    @server.mcp.tool()
    async def enable_writes(secret: str) -> dict[str, Any]:
        """Enable write operations. Requires the write secret."""
        return await server.client.enable_writes(secret)

    @server.mcp.tool()
    async def disable_writes(secret: str) -> dict[str, Any]:
        """Disable write operations. Requires the write secret."""
        return await server.client.disable_writes(secret)

    @server.mcp.tool()
    async def enable_dangerous_writes(secret: str) -> dict[str, Any]:
        """Enable dangerous write operations (delete, structural changes). Requires the write secret."""
        return await server.client.enable_dangerous_writes(secret)

    @server.mcp.tool()
    async def enable_dev_mode(secret: str) -> dict[str, Any]:
        """Enable developer mode. Requires the write secret."""
        return await server.client.enable_dev_mode(secret)

    @server.mcp.tool()
    async def disable_dev_mode(secret: str) -> dict[str, Any]:
        """Disable developer mode. Requires the write secret."""
        return await server.client.disable_dev_mode(secret)

    @server.mcp.tool()
    async def enable_writes_from_env() -> dict[str, Any]:
        """Enable write operations using the server-side write secret.

        Reads JGS_V1_WRITE_SECRET from the MCP server process environment
        (server.config.write_token). Never exposes the secret to the caller.
        If unset, returns a diagnostic and calls no bridge route.
        """
        secret = server.config.write_token or os.environ.get("JGS_V1_WRITE_SECRET")
        if not secret:
            return {
                "status": "writes_disabled",
                "diagnostic": "JGS_V1_WRITE_SECRET is not set in the MCP server environment; "
                "write operations stay disabled and no bridge call was made.",
            }
        return await server.client.enable_writes(secret)

    @server.mcp.tool()
    async def disable_writes_from_env() -> dict[str, Any]:
        """Disable write operations using the server-side write secret."""
        secret = server.config.write_token or os.environ.get("JGS_V1_WRITE_SECRET")
        if not secret:
            return {
                "status": "writes_disabled",
                "diagnostic": "JGS_V1_WRITE_SECRET is not set in the MCP server environment; "
                "no bridge call was made.",
            }
        return await server.client.disable_writes(secret)

    @server.mcp.tool()
    async def enable_dev_mode_from_env() -> dict[str, Any]:
        """Enable developer mode using the server-side dev secret.

        Reads JGS_V1_DEV_SECRET from the MCP server process environment.
        Never LLM-visible. If absent, returns a diagnostic and calls no bridge.
        """
        secret = os.environ.get("JGS_V1_DEV_SECRET")
        if not secret:
            return {
                "status": "dev_mode_off",
                "diagnostic": "JGS_V1_DEV_SECRET is not set in the MCP server environment; "
                "dev-mode Groovy tools stay unavailable and no bridge call was made.",
            }
        return await server.client.enable_dev_mode(secret)
