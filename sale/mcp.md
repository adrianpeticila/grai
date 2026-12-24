# grai MCP server

> **grai-gate** is a Model Context Protocol server. It scores a draft for cadence and structural slop, and it verifies signed client seals. Works in Claude Desktop, Cursor, Cline, Windsurf and any other MCP client.

- **Canonical page:** https://grai.page/mcp
- **Package:** https://pypi.org/project/grai-mcp/ (`grai-mcp` on PyPI)
- **Current release:** `0.1.6` on PyPI (bundling `gate.py` engine `0.2.0`), verified 2026-11-26
- **Remote endpoint:** `https://grai.page/api/mcp` (streamable HTTP, no install)
- **Registry name:** `io.github.adrianpeticila/grai-mcp`
- **Source:** https://github.com/adrianpeticila/grai
- **Free checker:** https://grai.page/ai-tells/ (twelve deterministic checks, no account, no upload)
- **Install guide for agents:** https://github.com/adrianpeticila/grai/blob/main/llms-install.md
- **License:** MIT for the package, https://github.com/adrianpeticila/grai/blob/main/packages/grai-mcp/LICENSE

---

## Install

```
uvx --from grai-mcp grai-gate-mcp
```

Without uv: `pip install grai-mcp` and run `grai-gate-mcp`.

## Client configuration

```json
{
  "mcpServers": {
    "grai-gate": {
      "command": "uvx",
      "args": ["--from", "grai-mcp", "grai-gate-mcp"]
    }
  }
}
```

Config locations:

| Client | Path |
|---|---|
| Claude Desktop | `claude_desktop_config.json` |
| Cursor | `.cursor/mcp.json` |
| Cline | MCP Servers panel |
| Windsurf | `mcp_config.json` |

## Remote MCP (no install)

Six tools run as a hosted streamable HTTP server. Point any remote-capable MCP client at this URL.

```
https://grai.page/api/mcp
```

## OAuth and the free quota

The remote endpoint exposes a minimal OAuth 2.1 authorization server (PKCE S256, dynamic client registration, one scope: `grai`):

- Discovery: `https://grai.page/.well-known/oauth-authorization-server`
- Authorization: `https://grai.page/oauth/authorize`
- Token: `https://grai.page/oauth/token`
- Client registration: `https://grai.page/oauth/register`

grai has no accounts. Approving a connection issues an anonymous access token that unlocks 2 free generative repair runs per week. Deterministic scoring and verification stay open with no token. The token stores no personal data (see the privacy policy).

## Tools

| Tool | Input | Output | Network |
|---|---|---|---|
| `grai_score_draft` | `text` | score, CV, pass, failed rules, fail reason, advisory | none |
| `grai_open_workbench` | `text` (optional) | interactive MCP App workbench (score, verify seal, issue seal) | none |
| `grai_issue_agency_seal` | `text`, `license_key`, `agency_name`, `client_ref` | signed record and public verification link | `https://grai.page/api/seal` |
| `grai_verify_seal` | `record_json` | signature validity and key id | `https://grai.page/api/verify` |
| `grai_repair_draft` | `text`, `provider`, `api_key` (BYOK), `confirm` | cost estimate first; with `confirm: true` a repaired draft plus the rescored cadence report | one call to OpenAI or Anthropic, in RAM, never stored |
| `grai_usage` | none | free quota status, BYOK providers, pricing and upgrade links | none |

Scoring runs offline in the local package. On the remote endpoint scoring stays deterministic, free and unlimited for humans. Identified AI agents get a free daily quota on the score and verify endpoints (50 calls per day with an access token, shared anonymous pool otherwise); beyond it the API answers `402 Payment Required` with a Stripe checkout link at $0.01 per call, plus a zero-cost lead capture action for the Q1 Founding Fleet ($3,500/quarter). `grai_repair_draft` always returns the cost estimate before it runs anything: call once without `confirm`, then call with `confirm: true` to execute. With your own `api_key` (BYOK) repairs are unlimited and billed by your provider. Without a key they use the free weekly quota of 2 runs (Bearer access token required); when the quota is exhausted the response carries the prices and the checkout links.

## Score input requirements

The score is computed from at least four sentences. Below four, the score comes back `null` by design. The CV needs four sentences and a mean sentence length of at least four words.

## Language scope

The lexical filters are calibrated for English. A German, French or Romanian draft still gets the cadence score, but word-level tells will not catch local slop. Those drafts come back with `advisory.non_english_detected: true`, and the report card prints one note. The gate does not block, and it does not pretend the draft passed a lexical check it never ran.

## Verify the install

```
echo '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}' | uvx --from grai-mcp grai-gate-mcp
```

A working server answers with `serverInfo` name `grai-gate`.

## Docker

The repository ships a container image definition at `docker/mcp/Dockerfile`, entrypoint `grai-gate-mcp`.

---

Last updated: 2026-11-26.
