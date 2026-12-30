#!/usr/bin/env python3
"""Small dependency-free client for repeatable Fusion MCP probes.

This is a diagnostic helper, not a replacement for an MCP-aware agent. It makes
the transport and raw server responses observable while developing or debugging
the fusion-cad-master skill.
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


DEFAULT_ENDPOINT = "http://127.0.0.1:27182/mcp"
PROTOCOL_VERSION = "2025-03-26"


class McpClient:
    def __init__(self, endpoint: str, timeout: float = 30.0) -> None:
        self.endpoint = endpoint
        self.timeout = timeout
        self.session_id: str | None = None
        self.next_id = 1

    def _decode_body(self, body: str) -> Any:
        body = body.strip()
        if not body:
            return None
        if body.startswith("{") or body.startswith("["):
            return json.loads(body)

        events: list[Any] = []
        for line in body.splitlines():
            if line.startswith("data:"):
                payload = line[5:].strip()
                if payload and payload != "[DONE]":
                    events.append(json.loads(payload))
        if not events:
            raise ValueError(f"Unsupported MCP response body: {body[:200]!r}")
        return events[-1] if len(events) == 1 else events

    def _post(self, payload: dict[str, Any]) -> Any:
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        }
        if self.session_id:
            headers["Mcp-Session-Id"] = self.session_id
        request = urllib.request.Request(
            self.endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                session_id = response.headers.get("Mcp-Session-Id")
                if session_id:
                    self.session_id = session_id
                return self._decode_body(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            try:
                decoded = self._decode_body(body)
            except Exception:
                decoded = body
            raise RuntimeError(f"HTTP {exc.code}: {decoded}") from exc

    def initialize(self) -> Any:
        response = self.request(
            "initialize",
            {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "fusion-cad-master-probe", "version": "1.0"},
            },
        )
        # This server currently accepts calls without the initialized notification,
        # but sending it keeps the probe compliant with the MCP lifecycle.
        self.notify("notifications/initialized", {})
        return response

    def request(self, method: str, params: dict[str, Any]) -> Any:
        request_id = self.next_id
        self.next_id += 1
        return self._post(
            {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}
        )

    def notify(self, method: str, params: dict[str, Any]) -> Any:
        return self._post({"jsonrpc": "2.0", "method": method, "params": params})

    def call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        return self.request("tools/call", {"name": name, "arguments": arguments})


def parse_json_object(value: str, label: str) -> dict[str, Any]:
    parsed = json.loads(value)
    if not isinstance(parsed, dict):
        raise ValueError(f"{label} must contain a JSON object")
    return parsed


def tool_error(response: Any) -> bool:
    if isinstance(response, dict):
        if "error" in response:
            return True
        result = response.get("result")
        if isinstance(result, dict):
            if result.get("isError") is True or "error" in result:
                return True
            for item in result.get("content", []):
                if item.get("type") != "text":
                    continue
                try:
                    payload = json.loads(item.get("text", ""))
                except json.JSONDecodeError:
                    continue
                if isinstance(payload, dict) and (
                    payload.get("success") is False or "error" in payload
                ):
                    return True
    return False


def validate_fusion_script(script: str) -> None:
    try:
        module = ast.parse(script)
    except SyntaxError as exc:
        raise ValueError(f"Fusion script has invalid Python syntax: {exc}") from exc
    entrypoints = [
        node
        for node in module.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "run"
    ]
    if len(entrypoints) != 1:
        raise ValueError(
            "Fusion script must define exactly one top-level run function; "
            "a missing run can make this server execute the previous script's stale run symbol"
        )
    run = entrypoints[0]
    argument_count = (
        len(run.args.posonlyargs)
        + len(run.args.args)
        + len(run.args.kwonlyargs)
    )
    if argument_count != 1 or run.args.vararg or run.args.kwarg:
        raise ValueError("Fusion script run function must accept exactly one argument")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--endpoint", default=DEFAULT_ENDPOINT)
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--compact", action="store_true")
    parser.add_argument(
        "--allow-error",
        action="store_true",
        help="Return exit code 0 when the MCP response reports an error.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("list-tools")

    call_parser = subparsers.add_parser("call")
    call_parser.add_argument("tool")
    args_group = call_parser.add_mutually_exclusive_group(required=True)
    args_group.add_argument("--args", help="JSON object containing tool arguments")
    args_group.add_argument("--args-file", type=Path)

    script_parser = subparsers.add_parser("run-script")
    script_parser.add_argument("script", type=Path)
    script_parser.add_argument(
        "--unsafe-script",
        action="store_true",
        help="Bypass local entrypoint validation for an intentional server failure probe.",
    )

    options = parser.parse_args()
    started = time.perf_counter()
    client = McpClient(options.endpoint, options.timeout)

    try:
        initialize_response = client.initialize()
        if options.command == "list-tools":
            response = client.request("tools/list", {})
        elif options.command == "call":
            if options.args_file:
                arguments = parse_json_object(
                    options.args_file.read_text(encoding="utf-8"), "--args-file"
                )
            else:
                arguments = parse_json_object(options.args, "--args")
            response = client.call_tool(options.tool, arguments)
        else:
            script = options.script.read_text(encoding="utf-8")
            if not options.unsafe_script:
                validate_fusion_script(script)
            response = client.call_tool(
                "fusion_mcp_execute",
                {"featureType": "script", "object": {"script": script}},
            )
    except Exception as exc:
        envelope = {
            "transportOk": False,
            "elapsedMs": round((time.perf_counter() - started) * 1000, 1),
            "error": f"{type(exc).__name__}: {exc}",
        }
        print(json.dumps(envelope, indent=None if options.compact else 2))
        return 0 if options.allow_error else 2

    envelope = {
        "transportOk": True,
        "elapsedMs": round((time.perf_counter() - started) * 1000, 1),
        "initialize": initialize_response,
        "response": response,
    }
    print(json.dumps(envelope, indent=None if options.compact else 2))
    if tool_error(response) and not options.allow_error:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
