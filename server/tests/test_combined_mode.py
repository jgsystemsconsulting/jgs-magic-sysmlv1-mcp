# Copyright (c) 2026 JG Systems Consulting Ltd. All Rights Reserved.
# SPDX-License-Identifier: LicenseRef-JGSystemsConsulting-Proprietary
"""REQ-03/REQ-04: M5 combined-mode DomainConfig, M6 docstring names V1 secret."""
from __future__ import annotations

import inspect
from pathlib import Path


def test_m5_combined_mode_builds_full_domain_config():
    from magic_mcp_core.config import DomainConfig

    cfg = DomainConfig(
        mcp_name="jgs-sysmlv1",
        endpoint="http://127.0.0.1:18751",
        write_token=None,
        bearer_token=None,
        bearer_token_path=None,
        domain_id="sysmlv1",
    )
    assert cfg.mcp_name == "jgs-sysmlv1"
    assert cfg.bearer_token is None
    assert cfg.bearer_token_path is None
    # __main__ single path must delegate to the same env-driven config and
    # pass its token resolution into the client.
    src = Path(__file__).resolve().parent.parent.joinpath(
        "src/jgsc_sysmlv1_mcp/__main__.py"
    ).read_text(encoding="utf-8")
    assert "DomainConfig.from_env_v1()" in src
    assert "token_file=config.bearer_token_path" in src
    # config already falls back to the write secret when no env token and no
    # token file exist. Passing it here made the static token override the
    # rotating token file, so the bridge answered 401 on every call (live 2026-12-19).
    assert "token=config.bearer_token," in src
    assert "or config.write_token" not in src


def test_m5_domain_config_requires_no_positional_gaps():
    from magic_mcp_core.config import DomainConfig

    try:
        DomainConfig(
            mcp_name="x",
            endpoint="http://127.0.0.1:9",
            write_token=None,
            domain_id="sysmlv1",
        )
    except TypeError:
        pass
    else:
        raise AssertionError("DomainConfig built without required fields; REQ-03 gate void")


def test_m6_docstring_names_v1_secret():
    import jgsc_sysmlv1_mcp.tools.macro_tools as mt

    src = Path(mt.__file__).read_text(encoding="utf-8")
    assert src.count("JGS_V1_DEV_SECRET") >= 1
    assert "JGS_V2_DEV_SECRET" not in src
    tools_src = inspect.getsource(mt.register_macro_v1_tools)
    assert "execute_groovy" in tools_src
