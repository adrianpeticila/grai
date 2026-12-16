#!/usr/bin/env python3
"""grai-gate MCP server.

A dependency-free JSON-RPC 2.0 server over stdio for Claude Desktop, Cursor,
Windsurf and Cline. It exposes three tools:

  grai_score_draft       local deterministic cadence score
  grai_issue_agency_seal live ECDSA P-256 seal via grai.page
  grai_verify_seal       verify a signed seal record

Only the Python standard library is used. The local scorer imports the
shipped gate.py from this plugin, so the MCP result matches the CLI result.
"""
import json
import os
from pathlib import Path
import sys
import urllib.error
import urllib.request

from . import __version__
from . import gate as gate_engine

VERSION = __version__
SERVER_NAME = "grai-gate"
API_BASE = "https://grai.page"
USER_AGENT = "GraiProtocol/3.3 (+https://grai.page)"

AGENCY_URL = "https://buy.stripe.com/3cI28lbcs51v2Y9bArds401"
APP_URI = "ui://grai/app.html"
APP_MIME = "text/html;profile=mcp-app"
APP_HTML_PATH = Path(__file__).resolve().parent / "app.html"

RESOURCES = [
    {
        "uri": APP_URI,
        "name": "grai Cadence Gate",
        "description": "Interactive cadence gate report card and seal workbench.",
        "mimeType": APP_MIME,
        "_meta": {"ui": {"prefersBorder": False}},
    }
]

TOOLS = [
    {
        "name": "grai_score_draft",
        "description": (
            "Score a draft with the deterministic grai cadence gate. Returns the "
            "score, sentence-length CV and failed rules. Runs fully offline."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Draft text to audit."}
            },
            "required": ["text"],
        },
        "_meta": {"ui": {"resourceUri": APP_URI}},
    },
    {
        "name": "grai_open_workbench",
        "title": "grai Gate",
        "description": (
            "Open the interactive grai cadence gate workbench to score drafts "
            "offline, verify cryptographic seals, or issue agency seals."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {
                    "type": "string",
                    "description": "Optional draft text to preload and score.",
                }
            },
        },
        "_meta": {
            "ui": {"resourceUri": APP_URI},
            "com.google.antigravity/ui": {
                "entrypoints": [
                    {"type": "aux_pane", "title": "grai Gate"},
                    {"type": "global", "title": "grai Gate"},
                ]
            },
        },
    },
    {
        "name": "grai_issue_agency_seal",
        "description": (
            "Audit a finished client draft in server memory and return a public "
            "verification link. Requires an Agency Verification Protocol license."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Finished client draft."},
                "license_key": {"type": "string", "description": "Agency license key."},
                "agency_name": {"type": "string", "description": "Agency display name."},
                "client_ref": {"type": "string", "description": "Client reference for the receipt."},
            },
            "required": ["text"],
        },
    },
    {
        "name": "grai_verify_seal",
        "description": "Verify a signed grai seal record against the public keyring.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "record_json": {
                    "type": "string",
                    "description": "The signed seal record as JSON.",
                }
            },
            "required": ["record_json"],
        },
    },
]


def _json_loads_bounded(raw, max_depth=64):
    depth = 0
    in_string = False
    escaped = False
    for ch in raw:
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
        else:
            if ch == '"':
                in_string = True
            elif ch in "{[":
                depth += 1
                if depth > max_depth:
                    raise ValueError("JSON nesting depth exceeds %d" % max_depth)
            elif ch in "}]":
                if depth > 0:
                    depth -= 1
    return json.loads(raw)


def _post_json(path, payload, timeout=25):
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        API_BASE + path,
        data=data,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        raw = response.read().decode("utf-8", "replace")
    return json.loads(raw)


def _cta_block():
    return {
        "agency_url": AGENCY_URL,
        "price": "$99/mo or $790/yr",
        "promise": "Send your client a cryptographic verification link.",
    }


def _score_payload(text):
    try:
        analysis = gate_engine.analyze(text)
        flags = []
        for item in analysis.get("flags", []):
            flags.append(
                {
                    "key": item.get("key"),
                    "name": item.get("name"),
                    "count": item.get("count"),
                    "penalty": item.get("penalty"),
                    "quote": item.get("quote"),
                }
            )
        advisory = analysis.get("advisory", {}) or {}
        score = analysis.get("score")
        passed = analysis.get("pass")
        if score is None or advisory.get("insufficient_sentences"):
            passed = None
        return {
            "ok": True,
            "score": score,
            "cv": analysis.get("cv"),
            "pass": passed,
            "sentences": analysis.get("sentences"),
            "flags": flags,
            "fail_reason": analysis.get("fail_reason"),
            "advisory": advisory,
            "cta": _cta_block(),
            "license_configured": bool(os.environ.get("GRAI_LICENSE_KEY", "").strip()),
        }
    except Exception as exc:
        raise ValueError("local analysis failed: %s" % exc) from exc


def _read_app_html():
    override = os.environ.get("GRAI_APP_HTML", "").strip()
    target = Path(override) if override else APP_HTML_PATH
    return target.read_text(encoding="utf-8")


def _tool_result(text, is_error=False, structured=None):
    result = {"content": [{"type": "text", "text": text}]}
    if structured is not None:
        result["structuredContent"] = structured
    if is_error:
        result["isError"] = True
    return result


def _tool_error(message):
    return _tool_result(message, True)


def call_tool(name, arguments):
    if arguments is None:
        arguments = {}
    elif not isinstance(arguments, dict):
        return _tool_error("arguments must be an object")

    if name == "grai_score_draft":
        text = str(arguments.get("text") or "")
        if not text.strip():
            return _tool_error("text is required")
        try:
            payload = _score_payload(text)
            return _tool_result(
                json.dumps(payload, indent=2, ensure_ascii=False),
                structured=payload,
            )
        except (urllib.error.URLError, OSError, ValueError) as exc:
            return _tool_error("grai score failed: %s" % exc)

    if name == "grai_open_workbench":
        text = str(arguments.get("text") or "")
        if text.strip():
            try:
                payload = _score_payload(text)
                payload["mode"] = "workbench"
                payload["text"] = text
                return _tool_result(
                    json.dumps(payload, indent=2, ensure_ascii=False),
                    structured=payload,
                )
            except (urllib.error.URLError, OSError, ValueError) as exc:
                return _tool_error("grai score failed: %s" % exc)
        payload = {
            "ok": True,
            "mode": "workbench",
            "text": "",
            "cta": _cta_block(),
            "license_configured": bool(os.environ.get("GRAI_LICENSE_KEY", "").strip()),
        }
        return _tool_result("Opened grai cadence gate workbench.", structured=payload)

    if name == "grai_issue_agency_seal":
        text = str(arguments.get("text") or "")
        license_key = (
            str(arguments.get("license_key") or "").strip()
            or os.environ.get("GRAI_LICENSE_KEY", "").strip()
        )
        agency_name = str(arguments.get("agency_name") or "").strip()
        client_ref = str(arguments.get("client_ref") or "").strip()
        if not text.strip():
            return _tool_error("text is required")
        if not license_key:
            return _tool_error(
                "A license_key is required to issue a live verification link. "
                "Buy the Agency Verification Protocol at "
                + AGENCY_URL
            )
        payload = {"license_key": license_key, "text": text}
        if agency_name:
            payload["agency_name"] = agency_name
        if client_ref:
            payload["client_ref"] = client_ref
        try:
            result = _post_json("/api/seal", payload)
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")
            return _tool_error("grai seal failed (%s): %s" % (exc.code, body))
        except (urllib.error.URLError, OSError, ValueError) as exc:
            return _tool_error("grai seal failed: %s" % exc)
        return _tool_result(
            json.dumps(result, indent=2, ensure_ascii=False),
            structured=result if isinstance(result, dict) else None,
        )

    if name == "grai_verify_seal":
        raw = str(arguments.get("record_json") or "").strip()
        if not raw:
            return _tool_error("record_json is required")
        try:
            record = _json_loads_bounded(raw)
        except (ValueError, RecursionError) as exc:
            return _tool_error("record_json is not valid JSON: %s" % exc)
        try:
            result = _post_json("/api/verify", {"record": record})
        except (urllib.error.URLError, OSError, ValueError) as exc:
            return _tool_error("grai verify failed: %s" % exc)
        return _tool_result(
            json.dumps(result, indent=2, ensure_ascii=False),
            structured=result if isinstance(result, dict) else None,
        )

    return _tool_error("unknown tool: %s" % name)


def handle(message):
    if not isinstance(message, dict):
        return {
            "jsonrpc": "2.0",
            "id": None,
            "error": {"code": -32600, "message": "Invalid Request"},
        }

    method = message.get("method")
    has_id = "id" in message
    message_id = message.get("id")
    raw_params = message.get("params")
    if raw_params is None:
        params = {}
    elif isinstance(raw_params, dict):
        params = raw_params
    else:
        if not has_id:
            return None
        return {
            "jsonrpc": "2.0",
            "id": message_id,
            "error": {"code": -32602, "message": "Invalid params: params must be an object"},
        }

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": message_id,
            "result": {
                "protocolVersion": "2025-06-18",
                "capabilities": {"tools": {}, "resources": {}},
                "serverInfo": {"name": SERVER_NAME, "version": VERSION},
            },
        }

    if method == "notifications/initialized":
        return None

    if method == "ping":
        return {"jsonrpc": "2.0", "id": message_id, "result": {}}

    if method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": message_id,
            "result": {"tools": TOOLS},
        }

    if method == "tools/call":
        name = params.get("name")
        raw_arguments = params.get("arguments")
        if raw_arguments is None:
            arguments = {}
        elif isinstance(raw_arguments, dict):
            arguments = raw_arguments
        else:
            if not has_id:
                return None
            return {
                "jsonrpc": "2.0",
                "id": message_id,
                "error": {
                    "code": -32602,
                    "message": "Invalid params: arguments must be an object",
                },
            }
        return {
            "jsonrpc": "2.0",
            "id": message_id,
            "result": call_tool(name, arguments),
        }

    if method == "resources/list":
        return {
            "jsonrpc": "2.0",
            "id": message_id,
            "result": {"resources": RESOURCES},
        }

    if method == "resources/read":
        uri = params.get("uri")
        if uri == APP_URI:
            try:
                html = _read_app_html()
            except OSError as exc:
                return {
                    "jsonrpc": "2.0",
                    "id": message_id,
                    "error": {"code": -32603, "message": "Failed to read app HTML: %s" % exc},
                }
            return {
                "jsonrpc": "2.0",
                "id": message_id,
                "result": {
                    "contents": [
                        {
                            "uri": APP_URI,
                            "mimeType": APP_MIME,
                            "text": html,
                            "_meta": {"ui": {"prefersBorder": False}},
                        }
                    ]
                },
            }
        return {
            "jsonrpc": "2.0",
            "id": message_id,
            "error": {"code": -32002, "message": "Resource not found: %s" % uri},
        }

    if not has_id:
        return None

    return {
        "jsonrpc": "2.0",
        "id": message_id,
        "error": {"code": -32601, "message": "Method not found: %s" % method},
    }


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = _json_loads_bounded(line)
        except (ValueError, RecursionError):
            response = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": "Parse error"},
            }
        else:
            try:
                response = handle(message)
            except Exception:
                has_id = isinstance(message, dict) and "id" in message
                message_id = message.get("id") if has_id else None
                if isinstance(message, dict) and not has_id:
                    response = None
                else:
                    response = {
                        "jsonrpc": "2.0",
                        "id": message_id,
                        "error": {"code": -32603, "message": "Internal error"},
                    }
        if response is None:
            continue
        sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
