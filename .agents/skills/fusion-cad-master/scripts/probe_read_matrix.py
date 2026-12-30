#!/usr/bin/env python3
"""Exercise Fusion MCP read routes and safe validation failures.

The probe never opens, saves, closes, or modifies a Fusion document. Large image
and documentation payloads are reduced to summaries before printing.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any


sys.path.insert(0, str(Path(__file__).resolve().parent))
from fusion_mcp_probe import DEFAULT_ENDPOINT, McpClient  # noqa: E402


DIRECTIONS = (
    "current",
    "front",
    "back",
    "bottom",
    "top",
    "left",
    "right",
    "iso-bottom-left",
    "iso-bottom-right",
    "iso-top-left",
    "iso-top-right",
)


def unpack_tool_text(response: Any) -> Any:
    try:
        content = response["result"]["content"]
    except (KeyError, TypeError):
        return response
    result: list[Any] = []
    for item in content:
        if item.get("type") == "image":
            result.append(
                {
                    "type": "image",
                    "mimeType": item.get("mimeType"),
                    "base64Chars": len(item.get("data", "")),
                }
            )
            continue
        if item.get("type") != "text":
            result.append({"type": item.get("type"), "keys": sorted(item)})
            continue
        text = item.get("text", "")
        try:
            result.append(json.loads(text))
        except json.JSONDecodeError:
            result.append(text)
    return result[0] if len(result) == 1 else result


def summarize(value: Any) -> Any:
    if isinstance(value, dict):
        if value.get("type") == "image" and isinstance(value.get("data"), str):
            return {
                "type": "image",
                "mimeType": value.get("mimeType"),
                "base64Chars": len(value["data"]),
            }
        return {key: summarize(item) for key, item in value.items()}
    if isinstance(value, list):
        if len(value) > 12:
            return {
                "count": len(value),
                "first": [summarize(item) for item in value[:3]],
            }
        return [summarize(item) for item in value]
    if isinstance(value, str) and len(value) > 1000:
        return value[:1000] + f"... <{len(value) - 1000} chars omitted>"
    return value


def record(results: list[dict[str, Any]], label: str, fn) -> None:
    try:
        response = fn()
        results.append(
            {"probe": label, "transportOk": True, "result": summarize(unpack_tool_text(response))}
        )
    except Exception as exc:
        results.append(
            {"probe": label, "transportOk": False, "error": f"{type(exc).__name__}: {exc}"}
        )


def main() -> int:
    endpoint = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_ENDPOINT
    client = McpClient(endpoint, timeout=45.0)
    initialization = client.initialize()
    results: list[dict[str, Any]] = []

    record(results, "projects", lambda: client.call_tool("fusion_mcp_read", {"queryType": "projects"}))
    record(
        results,
        "documents.open",
        lambda: client.call_tool(
            "fusion_mcp_read", {"queryType": "document", "operation": "open"}
        ),
    )
    record(
        results,
        "documents.recent",
        lambda: client.call_tool(
            "fusion_mcp_read", {"queryType": "document", "operation": "recent"}
        ),
    )
    record(
        results,
        "documents.search.no-match",
        lambda: client.call_tool(
            "fusion_mcp_read",
            {"queryType": "document", "operation": "search", "name": "__FCM_NO_MATCH__"},
        ),
    )

    documentation_probes = (
        (
            "api.class",
            {"queryType": "apiDocumentation", "searchPattern": "^ExtrudeFeatures$", "apiCategory": "class"},
        ),
        (
            "api.member.filtered",
            {
                "queryType": "apiDocumentation",
                "searchPattern": "^add$",
                "apiCategory": "member",
                "filter": "adsk.fusion.ExtrudeFeatures",
            },
        ),
        (
            "api.description.filtered",
            {
                "queryType": "apiDocumentation",
                "searchPattern": "symmetric",
                "apiCategory": "description",
                "filter": "adsk.fusion",
            },
        ),
        (
            "api.all.filtered",
            {
                "queryType": "apiDocumentation",
                "searchPattern": "^ValueInput$|^createByString$",
                "apiCategory": "all",
                "filter": "adsk.core",
            },
        ),
    )
    for label, arguments in documentation_probes:
        record(results, label, lambda args=arguments: client.call_tool("fusion_mcp_read", args))

    for index, direction in enumerate(DIRECTIONS):
        arguments = {
            "queryType": "screenshot",
            "direction": direction,
            "width": 320,
            "height": 240,
            "antiAliasing": index % 2 == 0,
            "transparentBackground": index % 3 == 0,
        }
        record(
            results,
            f"screenshot.{direction}",
            lambda args=arguments: client.call_tool("fusion_mcp_read", args),
        )

    failure_probes = (
        ("invalid.document.search.missing-name", {"queryType": "document", "operation": "search"}),
        ("invalid.api.missing-pattern", {"queryType": "apiDocumentation"}),
        ("invalid.api.regex", {"queryType": "apiDocumentation", "searchPattern": "["}),
        ("invalid.screenshot.width", {"queryType": "screenshot", "width": 16, "height": 240}),
        ("invalid.screenshot.direction", {"queryType": "screenshot", "direction": "northwest"}),
        ("invalid.query-type", {"queryType": "geometryTree"}),
    )
    for label, arguments in failure_probes:
        record(results, label, lambda args=arguments: client.call_tool("fusion_mcp_read", args))

    record(
        results,
        "invalid.unknown-tool",
        lambda: client.call_tool("fusion_mcp_does_not_exist", {}),
    )

    print(
        json.dumps(
            {
                "initialization": initialization,
                "probeCount": len(results),
                "results": results,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
