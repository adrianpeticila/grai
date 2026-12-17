# grai-gate MCP server

<!-- mcp-name: io.github.adrianpeticila/grai-mcp -->

[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-adrianpeticila-grai-5627e07b/badge.svg)](https://www.tensorblock.co/mcp/servers/github-adrianpeticila-grai-5627e07b)

Deterministic cadence scoring and cryptographic seal verification for AI-generated
drafts, exposed as a Model Context Protocol server over stdio.

No API key needed for scoring. The gate is a pure Python scorer with no
dependencies outside the standard library.

Free browser checker, no install: https://grai.page/ai-tells/

## Install

Requires Python 3.9+ and [uv](https://docs.astral.sh/uv/):

```bash
uvx grai-mcp
```

For compatibility with existing configurations, `uvx --from grai-mcp grai-gate-mcp` also remains supported.

Or with pip:

```bash
pip install grai-mcp
grai-mcp
```

## Configure your client

Claude Desktop, Cursor, Cline, Windsurf and any client reading `mcpServers`:

```json
{
  "mcpServers": {
    "grai-gate": {
      "command": "uvx",
      "args": ["grai-mcp"]
    }
  }
}
```

If your client runs with pip instead of uv, use:

```json
{
  "mcpServers": {
    "grai-gate": {
      "command": "grai-mcp"
    }
  }
}
```

### Config file locations

| Client | Configuration Path |
| --- | --- |
| Claude Desktop (macOS) | `~/Library/Application Support/Claude/claude_desktop_config.json` |
| Claude Desktop (Windows) | `%APPDATA%\Claude\claude_desktop_config.json` |
| Cursor | `~/.cursor/mcp.json` or `.cursor/mcp.json` in project root |
| Windsurf | `~/.codeium/windsurf/mcp_config.json` |
| Cline | VS Code MCP Servers panel |

*Note for macOS GUI apps:* Claude Desktop started from Finder does not inherit shell PATH. If the server fails to start with `ENOENT`, run `which uvx` in your terminal and put the absolute path in the `command` field (for example, `/Users/yourname/.local/bin/uvx`). Restart your client after saving the config.

## Tools

| Tool | Mode | Description |
| --- | --- | --- |
| `grai_score_draft` | Local (stdio) & Hosted | Score a draft (0-100) against the 8-rule cadence gate and CV floor offline. |
| `grai_open_workbench` | Local (stdio) | Open the interactive cadence gate workbench to score drafts, verify seals, or issue seals. |
| `grai_issue_agency_seal` | Hosted (via `grai.page`) | Audit a finished client draft and issue a signed ECDSA P-256 verification link. |
| `grai_verify_seal` | Hosted (via `grai.page`) | Verify a signed grai seal record against the public keyring. |
| `grai_repair_draft` | Hosted (Remote MCP) | Generate surgical span-repair suggestions for flagged cadence and slop rules. |
| `grai_usage` | Hosted (Remote MCP) | Check current API quota and plan status for the hosted Remote MCP endpoint (`https://grai.page/api/mcp`). |

`grai_score_draft` and `grai_open_workbench` run entirely offline on stdio. The scorer engine is bundled directly inside the wheel.

## License & Commercial Positioning

- The local cadence gate engine and MCP client wrapper (`grai-mcp`) are open-source under the MIT license.
- The hosted Agency Verification Protocol (cryptographic SHA-256/ECDSA verification seals, hosted workbench, and agency plans) at `grai.page` is paid commercial software.

## How to use in chat

In your AI chat (Claude Desktop, Cursor, etc.), prompt the model directly:

> "Score this draft with grai_score_draft: [paste your text here]"

The tool will return the calculated score, the sentence-length coefficient of variation (CV), and any detected slop rules. A score of 85 or higher passes.

## Input requirements

The score requires at least four sentences with a mean sentence length of at least four words. If you send a draft with fewer than four sentences, the engine returns `score: null` and sets `insufficient_sentences: true` in the advisory dictionary.

## What the gate checks

Sentence-length variance (CV), run-on sentences and comma splices, contrastive negation, epiphany openers, corporate slop words, em dashes, structural monotony, and five other deterministic rules. Same engine as the `grai-gate` CLI, so scores match between the CLI and the MCP server.

A flagged run-on sentence contributes at most 32 words to the CV, so swapping full stops for commas cannot inflate the score.

The lexical rules are calibrated for English. Other languages still get a cadence score, but word-level tells are skipped. The response carries `advisory.non_english_detected`, and the report card prints one note. No block, no silent pass.

## Links

- Product: https://grai.page
- Source: https://github.com/adrianpeticila/grai
- License: MIT
