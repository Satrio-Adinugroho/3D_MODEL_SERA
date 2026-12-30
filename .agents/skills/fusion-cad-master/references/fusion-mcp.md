# Fusion MCP contract and operating patterns

Read this reference before the first Fusion MCP call in each task. It reflects MCP Server Adapter 1.0.0 observed on 2026-08-26. The adapter negotiated protocol `2024-11-05` when the client requested `2025-03-26`; use `tools/list` again if the installed server appears different.

## Actual tools

### `fusion_mcp_read`

Supported `queryType` values:

- `projects`: list hub projects.
- `document`: `operation` is `open`, `recent`, or `search`. Search requires `name` and optionally accepts `project`.
- `apiDocumentation`: requires a regular-expression `searchPattern`; optionally accepts `apiCategory` (`class`, `member`, `description`, or `all`) and a namespace/class `filter`.
- `screenshot`: optionally accepts `width`, `height`, `antiAliasing`, `transparentBackground`, and `direction` (`current`, six orthographic directions, or four isometric directions).

Successful screenshots return native MCP image content. Failures return text content containing a JSON error object. A direction change alone does not guarantee the complete model is framed. Use `scripts/capture_screenshot.py`, which orients the Fusion camera, fits, adds aspect-ratio padding, and then captures the current view.

Despite the generic tool description mentioning geometry and parameters, the current schema does not expose dedicated geometry-tree or parameter query types. Inspect them with a read-only script.

### `fusion_mcp_execute`

Supported `featureType` values:

- `script`: `object.script` contains Fusion API Python. The script must define `run(_context: str)`. Printed output is returned. Uncaught exceptions are returned as errors.
- `document`: `object.operation` is `open`, `close`, or `save`. Open requires `fileId`. Save requires explicit user instruction. If closing a modified document, obtain the user's save/discard choice and set exactly the corresponding confirmation flag.

### `fusion_mcp_update`

`featureType` is `undo` or `redo`. These operate on the most recent committed Fusion transaction and may fail during interactive commands.

## Discovery sequence

Use only the calls needed for the task:

1. `fusion_mcp_read({queryType: "document", operation: "open"})`.
2. If necessary, search or inspect recent documents; opening a document changes UI state, so do it only when the target is clear.
3. Capture a baseline screenshot.
4. Run a read-only inventory script.
5. Query `apiDocumentation` before relying on an uncertain class, member, enum, or overload.

Search documentation narrowly. First find the class, then query the specific member with a class filter. Do not trust remembered Fusion API signatures when the server can provide its installed documentation.

Observed documentation searches returned at most five matches for broad member/description queries. Treat broad results as discovery, not completeness; narrow to an exact class/member and query again.

## Script skeleton

```python
import adsk.core
import adsk.fusion

def run(_context: str):
    app = adsk.core.Application.get()
    if not app:
        raise RuntimeError('Fusion application is unavailable')
    product = app.activeProduct
    design = adsk.fusion.Design.cast(product)
    if not design:
        raise RuntimeError('The active product is not a Fusion design')
    root = design.rootComponent
    print({
        'document': app.activeDocument.name if app.activeDocument else None,
        'rootComponent': root.name,
        'componentCount': root.allOccurrences.count,
        'bodyCount': root.bRepBodies.count,
    })
```

Keep inspection output bounded. Print summaries and exceptional items, not every edge or face in a large model.

## Reliable scripting practices

- Treat internal database units and user-visible expressions distinctly. Use `UnitsManager` and parameter expressions; never assume a bare numeric value has the user's display unit.
- Use `ValueInput.createByString` for explicit unit-bearing values and expressions when supported.
- Create sketches on stable origin or construction planes. Project geometry only when the dependency is intentional.
- Use component-local coordinates consistently. Occurrence transforms matter when interrogating or creating assembly geometry.
- Test collection counts and cast results before dereferencing.
- Check feature health/state and timeline validity after recompute.
- Avoid `activeSelections`, `executeTextCommand`, screen-coordinate automation, and commands that require dialogs.
- Do not call `save` from Python. Use the document operation only after explicit user authorization.
- Preflight script syntax and entrypoint shape outside Fusion. On this adapter, a payload without a top-level `run` reused the previous script's `run` symbol and executed it again. A syntax error failed cleanly, but a missing entrypoint did not.

## Read-only inventory targets

Adapt the inventory to the task rather than dumping the whole design:

- document name, modified state, design type, active units;
- user parameters: name, expression, units, value, comment;
- component/occurrence hierarchy and transforms;
- sketches: plane/context, profile count, constraint status if accessible, visibility;
- bodies: solid/surface, visibility, volume, area, bounding box, material;
- timeline/features: name, type, suppression and health state;
- joints/as-built joints and motion limits;
- warnings, failed references, missing materials, and zero-volume or duplicate bodies.

## Mutation boundaries

- Opening a known document is allowed when needed for the requested task; do not close the user's current modified work just to get there.
- Geometry edits must match the user's create/change request. Review requests remain read-only.
- Undo is appropriate for a clearly isolated failed transaction. Do not use repeated undo as blind cleanup.
- Parse the JSON inside text content. This adapter often reports operational failures as HTTP/MCP success with an inner `success: false`; `isError` is not consistently set.
- Saving, overwriting, exporting, closing with save, or closing without save requires the corresponding user intent or confirmation.

## Screenshot evidence

Choose the view for the claim:

- isometric: overall form and component separation;
- front/back/left/right: alignment, hole placement, thicknesses, and elevations;
- top/bottom: footprints and mounting patterns;
- transparent background only when it improves inspection.

Screenshots cannot prove hidden clearances, exact dimensions, feature health, or manufacturability. Pair them with API-derived values.
