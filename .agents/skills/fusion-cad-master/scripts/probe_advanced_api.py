#!/usr/bin/env python3
"""Map advanced Fusion API surfaces exposed by the installed MCP server.

This is a read-only discovery probe. It queries exact class names so the
adapter's observed five-result cap cannot hide a capability behind a broad
search. Use ``--area`` to keep output focused.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


sys.path.insert(0, str(Path(__file__).resolve().parent))
from fusion_mcp_probe import DEFAULT_ENDPOINT, McpClient  # noqa: E402


AREAS: dict[str, tuple[tuple[str, str], ...]] = {
    "simulation": (
        ("adsk.sim", "SimulationModel"),
        ("adsk.sim", "SimulationModels"),
        ("adsk.sim", "Study"),
        ("adsk.sim", "Studies"),
        ("adsk.sim", "StudyTypes"),
        ("adsk.sim", "LoadCase"),
        ("adsk.sim", "Loads"),
        ("adsk.sim", "Constraints"),
        ("adsk.sim", "Contacts"),
        ("adsk.sim", "StudyMaterials"),
    ),
    "cam": (
        ("adsk.cam", "CAM"),
        ("adsk.cam", "Setups"),
        ("adsk.cam", "Setup"),
        ("adsk.cam", "SetupInput"),
        ("adsk.cam", "Operations"),
        ("adsk.cam", "Operation"),
        ("adsk.cam", "ManufacturingModels"),
        ("adsk.cam", "ManufacturingModel"),
    ),
    "materials": (
        ("adsk.core", "MaterialLibraries"),
        ("adsk.core", "MaterialLibrary"),
        ("adsk.core", "Materials"),
        ("adsk.core", "Material"),
        ("adsk.fusion", "PhysicalProperties"),
        ("adsk.fusion", "CalculationAccuracy"),
    ),
    "mesh": (
        ("adsk.fusion", "MeshManager"),
        ("adsk.fusion", "TriangleMeshCalculator"),
        ("adsk.fusion", "TriangleMesh"),
        ("adsk.fusion", "MeshBodies"),
        ("adsk.fusion", "MeshBody"),
        ("adsk.fusion", "MeshConvertFeatures"),
    ),
    "features": (
        ("adsk.fusion", "RevolveFeatures"),
        ("adsk.fusion", "SweepFeatures"),
        ("adsk.fusion", "LoftFeatures"),
        ("adsk.fusion", "MirrorFeatures"),
        ("adsk.fusion", "ThickenFeatures"),
        ("adsk.fusion", "BoundaryFillFeatures"),
    ),
    "exchange": (
        ("adsk.fusion", "ExportManager"),
        ("adsk.fusion", "STLExportOptions"),
        ("adsk.fusion", "STEPExportOptions"),
        ("adsk.core", "ImportManager"),
        ("adsk.core", "STEPImportOptions"),
    ),
}


def unpack(response: Any) -> Any:
    content = response.get("result", {}).get("content", [])
    if len(content) != 1 or content[0].get("type") != "text":
        return response
    text = content[0].get("text", "")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return text


def class_summary(payload: Any, expected: str) -> dict[str, Any]:
    if not isinstance(payload, dict):
        return {"class": expected, "found": False, "raw": payload}
    classes = payload.get("classes", [])
    if not classes:
        return {
            "class": expected,
            "found": False,
            "success": payload.get("success"),
            "message": payload.get("message"),
        }
    value = classes[0]
    return {
        "class": expected,
        "found": True,
        "namespace": value.get("namespace"),
        "doc": value.get("doc"),
        "functions": [item.get("name") for item in value.get("functions", [])],
        "properties": [item.get("name") for item in value.get("properties", [])],
        "attributes": [item.get("name") for item in value.get("attributes", [])],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--area", choices=("all", *AREAS), default="all")
    parser.add_argument("--endpoint", default=DEFAULT_ENDPOINT)
    args = parser.parse_args()

    client = McpClient(args.endpoint, timeout=45.0)
    initialization = client.initialize()
    selected = AREAS if args.area == "all" else {args.area: AREAS[args.area]}
    results: dict[str, list[dict[str, Any]]] = {}
    for area, classes in selected.items():
        results[area] = []
        for namespace, class_name in classes:
            response = client.call_tool(
                "fusion_mcp_read",
                {
                    "queryType": "apiDocumentation",
                    "searchPattern": f"^{class_name}$",
                    "apiCategory": "class",
                    "filter": namespace,
                },
            )
            results[area].append(class_summary(unpack(response), class_name))

    print(
        json.dumps(
            {
                "server": initialization.get("result", {}).get("serverInfo"),
                "protocolVersion": initialization.get("result", {}).get("protocolVersion"),
                "areas": results,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
