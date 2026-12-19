<!--
Copyright (c) 2026 JG Systems Consulting Ltd. All Rights Reserved.
-->

# Changelog

All notable changes to the JGS SysML v1 MCP Bridge are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [0.1.3] - 2026-12-19

### Added
- Additive tool family (tools 133 to 145) for SysML v1 structure: parts, interface blocks, flow properties, ports, connectors, item flows, associations, call behavior, constraint expressions and properties, nested bindings, value type units, state machines and allocation matrices.
- Groovy-backed tools (`create_nested_connector`, `create_activity_partition`, `assign_action_to_partition`, `set_lifeline_represents`, `set_call_behavior`, `create_allocation_matrix`) and `create_fmea_table`, which proves its parent and returns `csra_absent` until a live safety analyzer FMEA table is available.
- Offline test suite for the new tools and a tool inventory baseline (145 tools) that fails on removals or signature changes.
- Architecture spec and pins under `.ael/`.

### Fixed
- The server sent the write secret as a static bearer token whenever `JGS_V1_WRITE_SECRET` was set and `JGS_V1_TOKEN` was not, so the rotating token file was ignored and the bridge answered 401 on every call. `__main__.py`, `server.py` and `bridge_client.py` now pass `config.bearer_token` only; `DomainConfig.from_env_v1()` already falls back to the write secret when neither an env token nor a token file exists. Found in the first live run against MSOSA 2026x on 2026-12-19.
- `set_value_type_unit` returns an `invalid_input` status instead of raising when `unit_id` is empty (`find_unit` found no unit), so a recipe records a gap and continues.
- Error-map raising ported onto the client; `get_edit_history` and `list_layout_styles` call the right client methods.
- Tool reference on the website lists 145 tools with the Groovy-backed family.

## [0.1.2] - 2026-12-11

### Fixed
- Bridge URL double-`/v1/v1` requests now resolve to a single `/v1` (`http_client.py` strips a trailing `/v1` from the configured endpoint; `DomainConfig.from_env_v1()` endpoints already end in `/v1`). Previously every request in the standard `server.py` path 404'd.
- Combined v1+v2 startup (`MAGIC_MCP_DOMAINS=v1,v2`) no longer crashes: `_build_v1_domain_server()` now uses `DomainConfig.from_env_v1()` with all required fields, and unknown/empty `MAGIC_MCP_DOMAINS` values fail with a clear message instead of a misleading "v2 not installed" error.
- Duplicate tool/client definitions removed (`create_diagram`, `list_layout_styles`, `compare_layout_styles`, `get_edit_history`): the surviving `list_layout_styles` tool no longer always raises `TypeError`; registration is 133 unique tools with no duplicate warnings.
- `verify_licence.py` hardened: fields after the `signature=` line can no longer override signed expiry/tier; malformed key/signature/licence inputs return `INVALID` instead of tracebacks; docstring corrected to sysmlv1; `--pub` is required (no shipped pubkey).
- Error handling: malformed RFC 7807 problem docs degrade to plain `BridgeError` (status 0) instead of bare `ValueError`; empty/non-JSON 2xx bodies return `{}` or a typed `BridgeError`; ping problem type spelling corrected to `jgsc-sysmlv1-mcp`; `jgs-sysmlv1-mcp` fallback type corrected.
- `execute_template` cache keys JSON-encoded so list/dict params no longer crash with `TypeError: unhashable type`.
- `shrink_and_encode` clamps resize to >=1px so extreme aspect ratios (e.g. 8192x1) no longer raise bare `ValueError`.
- `mount_into()` forwards tool title/annotations/icons/meta into the combined server.
- Bearer-token precedence implemented as documented: env `JGS_V1_TOKEN` wins over token file; write-token fallback added in `V1BridgeClient`; empty token files and out-of-range ports rejected at config load.
- `_run_template` rejects malformed wrappers (missing `success`/`result` keys) with `RuntimeError` instead of silently returning `{}`.

### Changed
- CLI: both `jgsc-sysmlv1-mcp` and `jgs-magic-sysmlv1-mcp` entry points registered (docs used the latter).
- Marketplace plugins (Claude Code, Cursor) now declare `mcpServers` so install actually registers the bridge.
- `plugin/plugin.xml` version aligned to release version; CI version gate extended to plugin.xml, Cursor/Gemini plugin.json, CITATION.cff.
- Website: tools catalogue completed (133 rows, 39 FREE / 91 PRO / 3 ENTERPRISE; four missing PRO tools added, four duplicates removed); configuration safety-tier table corrected (`enable_dev_mode`/`disable_dev_mode` rows, `disable_writes(secret)` requires PRO); licensing page regains registered address; `TOOL-REFERENCE.md` malformed rows fixed.
- `.github/ISSUE_TEMPLATE/improvement.yml` restored.

## [0.1.1] - 2026-09-09

### Fixed
- `validate_model` no longer throws `ScriptException` when a validation result targets a
  presentation element (PartView / diagram symbol); the `localID` access is now guarded to
  model `Element`s only.
- `create_association` / `create_association_block` no longer corrupt the model (the
  "model inconsistency" dialog): association ends are validated and built atomically with
  rollback instead of leaving malformed 4-end associations.
- `create_allocation` now accepts Action sources into a valid container; `create_transition`
  3-argument calls succeed (name defaults to empty); `set_constraint` makes `name` optional.
- Activity / StateMachine behavioral containment is now surfaced by `get_element_structure`,
  `list_children`, and `walk_tree` (Activity nodes/edges, StateMachine regions/states/
  transitions); previously reported as empty.
- Sequence-diagram Message arrows now render when populating a diagram.
- WRITE-tier deletion of orphan-leaf elements (no children, no incoming references).

### Added
- `set_aggregation` tool: set a Property's UML aggregation (composite / shared / none).

### Quality
- Full v1 contract QA suite hardened to green: 509 / 518 PASS, 0 FAIL, 0 SKIP
  (remaining 7 expected-fail tool-reality gaps + 2 deferred dispatcher gaps).
- Cross-case test contamination eliminated (deep-clean fixture reset).

## [0.1.0] - 2026-06-02

### Added
- Initial release of the JGS SysML v1 MCP Bridge.
- CATIA Magic plugin (free tier) with read and navigation tools.
- Python MCP server with automatic bridge endpoint discovery via port and token files.
- Pro tier: write tools for creating and modifying SysML v1 elements.
- Enterprise tier: `execute_groovy` and `delete_element` capabilities.
