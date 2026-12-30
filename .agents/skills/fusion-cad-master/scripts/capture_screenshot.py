#!/usr/bin/env python3
"""Capture a Fusion MCP screenshot to a PNG for visual QA."""

from __future__ import annotations

import argparse
import base64
import json
import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parent))
from fusion_mcp_probe import DEFAULT_ENDPOINT, McpClient  # noqa: E402


VIEW_ORIENTATION_NAMES = {
    "front": "FrontViewOrientation",
    "back": "BackViewOrientation",
    "bottom": "BottomViewOrientation",
    "top": "TopViewOrientation",
    "left": "LeftViewOrientation",
    "right": "RightViewOrientation",
    "iso-bottom-left": "IsoBottomLeftViewOrientation",
    "iso-bottom-right": "IsoBottomRightViewOrientation",
    "iso-top-left": "IsoTopLeftViewOrientation",
    "iso-top-right": "IsoTopRightViewOrientation",
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--endpoint", default=DEFAULT_ENDPOINT)
    parser.add_argument("--direction", default="iso-top-right")
    parser.add_argument("--width", type=int, default=960)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--opaque", action="store_true")
    parser.add_argument("--no-fit", action="store_true")
    parser.add_argument(
        "--padding",
        type=float,
        default=1.2,
        help="Multiplier applied to fitted camera extents to avoid aspect-ratio clipping.",
    )
    options = parser.parse_args()

    client = McpClient(options.endpoint, timeout=45.0)
    client.initialize()
    capture_direction = options.direction
    if not options.no_fit:
        orientation_name = VIEW_ORIENTATION_NAMES.get(options.direction)
        orientation_statement = ""
        if orientation_name:
            orientation_statement = f"""    camera = viewport.camera
    camera.viewOrientation = adsk.core.ViewOrientations.{orientation_name}
    viewport.camera = camera
"""
        elif options.direction != "current":
            raise ValueError(f"Unsupported fit direction: {options.direction}")
        fit_script = f"""import adsk.core

def run(_context: str):
    app = adsk.core.Application.get()
    viewport = app.activeViewport if app else None
    if not viewport:
        raise RuntimeError('No active viewport is available to fit')
{orientation_statement}    
    viewport.fit()
    camera = viewport.camera
    camera.viewExtents = camera.viewExtents * {options.padding!r}
    viewport.camera = camera
    viewport.refresh()
    print('viewport oriented and fitted')
"""
        fit_response = client.call_tool(
            "fusion_mcp_execute",
            {"featureType": "script", "object": {"script": fit_script}},
        )
        fit_content = fit_response.get("result", {}).get("content", [])
        if fit_content and fit_content[0].get("type") == "text":
            fit_payload = json.loads(fit_content[0].get("text", "{}"))
            if fit_payload.get("success") is False:
                raise RuntimeError(f"Viewport fit failed: {fit_payload.get('error')}")
        capture_direction = "current"
    response = client.call_tool(
        "fusion_mcp_read",
        {
            "queryType": "screenshot",
            "direction": capture_direction,
            "width": options.width,
            "height": options.height,
            "antiAliasing": True,
            "transparentBackground": not options.opaque,
        },
    )
    content = response.get("result", {}).get("content", [])
    if not content:
        raise RuntimeError("Screenshot response contained no MCP content")
    item = content[0]
    if item.get("type") == "image":
        payload = item
    elif item.get("type") == "text":
        payload = json.loads(item.get("text", "{}"))
    else:
        raise RuntimeError(
            f"Unsupported screenshot content type {item.get('type')!r}; keys={sorted(item)}"
        )
    if payload.get("type") != "image" or not payload.get("data"):
        raise RuntimeError(f"Screenshot failed: {payload.get('error', payload)}")

    options.output.parent.mkdir(parents=True, exist_ok=True)
    options.output.write_bytes(base64.b64decode(payload["data"]))
    print(
        json.dumps(
            {
                "output": str(options.output.resolve()),
                "direction": options.direction,
                "mimeType": payload.get("mimeType"),
                "bytes": options.output.stat().st_size,
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
