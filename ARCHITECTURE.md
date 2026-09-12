# Architecture

## Purpose

AI-to-CATIA Magic bridge for SysML v1 models. Exposes your SysML v1 project to AI agents via the Model Context Protocol (MCP).

## Runtime / deliverable shape

editor/agent plugin manifest

## Major parts

| Path | Role |
|------|------|
| `.agents/` | agent skills / config |
| `.claude-plugin/` | top-level directory |
| `.cursor-plugin/` | top-level directory |
| `.github/` | CI / GitHub metadata |
| `.superpowers/` | top-level directory |
| `docs/` | documentation |
| `examples/` | examples |
| `plugin/` | plugin |
| `scripts/` | scripts |
| `server/` | top-level directory |
| `tools/` | tooling |

## Boundaries

unknown

## Entry points

- `You are installing jgs-magic-sysmlv1-mcp, a proprietary MCP bridge (JG Systems Consulting`

## Doc map

- [`docs/configuration.md`](./docs/configuration.md)
- [`docs/install.md`](./docs/install.md)
- [`docs/licensing.md`](./docs/licensing.md)
- [`docs/TOOL-REFERENCE.md`](./docs/TOOL-REFERENCE.md)

## Freshness

- Date: 2026-09-12
- Identity: 87fe32bf7d384835d87d03f41bfef5bd318f2ddb
- Structural hash: 91ffce1244810de9d52664aa0dbf148cba09dcf2a5f99cadc6005b3d9773763a
- Engine: lightweight
