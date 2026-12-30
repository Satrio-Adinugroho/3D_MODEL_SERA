# Tested capabilities and observed failures

Test dates: 2026-08-26 through 2026-08-31. Server: `MCP Server Adapter` 1.0.0. Negotiated MCP protocol: `2024-11-05`. Fusion changes were confined to marked unsaved labs; no document was saved or discarded.

## Transport and MCP routes

| Area | Worked | Failure or boundary observed |
|---|---|---|
| Lifecycle | `initialize`, `notifications/initialized`, `tools/list` | Server negotiated an older protocol than requested; client must accept the server response. |
| Projects | Listed five hub projects | None in this environment. |
| Documents | Listed open/recent, searched globally and by project, opened a saved cloud design, closed saved/unmodified and blank/unmodified documents | Missing search name, missing/invalid file ID, and close of a modified document without confirmation failed cleanly. Save and confirmed close were intentionally not tested. |
| API docs | Class, member, description, and all-category regex searches with namespace/class filters | Invalid regex returned a useful error. Broad searches returned only five matches and were incomplete. |
| Screenshots | All 11 accepted directions, sizes, antialiasing, transparent/opaque backgrounds, native PNG content | Before a viewport existed: `No active graphics view available`. Success and failure use different MCP content shapes. Direction alone may crop geometry; camera orientation, fit, and padding are required. |
| Schema validation | Correct calls for all three tools | Invalid query type, direction, width, execute feature type, update feature type, and unknown tool returned bounded validation errors. |

## Fusion script behavior

| Probe | Result | Lesson |
|---|---|---|
| Read-only inventory | Returned document/design/units/timeline/body/sketch counts | Geometry inspection must currently use execute-script even when logically read-only. |
| Runtime exception | Full traceback returned inside text JSON with `success: false` | Do not catch exceptions in `run`; parse the inner JSON rather than relying on MCP `isError`. |
| Syntax error | Failed cleanly before execution | Local AST validation prevents a needless round trip. |
| Wrong `run` signature | Python `TypeError` returned | Enforce exactly one argument locally. |
| Missing `run` | Re-executed the previous script's stale `run` symbol | Critical adapter hazard. Never transmit a payload without a fresh valid entrypoint. |
| Root rename | New document was created, then root rename threw `root component name cannot be changed` | A script can partially succeed before throwing. Mark unsaved labs with attributes/part number, then inventory partial state. |

## CAD and engineering paths exercised

- Named user parameters with explicit unit-bearing expressions.
- Fully constrained circle sketches using explicit coincident-to-origin, diameter, distance, and horizontal-point constraints.
- New-body, cut, and join extrusions.
- Offset construction planes and sketches on those planes.
- Circular feature pattern with quantity and 360-degree expressions.
- Constant-radius fillet, equal-distance chamfer, simple hole, and face-removal shell.
- Separate components and occurrences, occurrence transforms, grounded occurrence, rigid as-built joint.
- Physical properties, bounding boxes, analytical cylinder/plane inspection, feature health/messages, timeline inventory.
- Parameter revision/recompute/restore round trip.
- Baseline and deliberately positive interference analysis; temporary overlapping occurrence deleted and occurrence count restored.
- MCP undo/redo on an isolated user-parameter transaction, including verification after each operation.
- Engineering material-library enumeration, Aluminum 6061 body assignment, and very-high-accuracy physical properties.
- Healthy full revolve, two-section loft, and line-and-arc sweep features in isolated components.
- Simulation workspace/product initialization and static-stress study inspection, including precheck state.

## High-value failures

### Coordinates are not constraints

Circles created at `(0, 0)` remained under-constrained. Adding an explicit coincident constraint between the circle center sketch point and the sketch origin made them fully constrained. Never equate initial coordinates with captured design intent.

### Healthy does not mean correct

A deliberately oversized 20 mm fillet on both outer edges of an 8 mm thick, 60 mm diameter base succeeded, reported healthy, and survived `computeAll()`. It consumed the base until the body's X envelope became the 24 mm boss diameter and volume fell from about 24.35 cm³ to 4.56 cm³. Targeted deletion of the uniquely named fillet restored the 60 mm envelope and original volume. Validate geometry invariants after every topology-changing operation.

### Screenshot framing is stateful

Changing direction and capturing does not prove the full assembly is visible. Fusion camera fit depends on orientation and the capture aspect ratio. The tested helper sets the camera orientation through the Fusion API, fits, increases `viewExtents` by 20%, and captures the current direction.

### Product and workspace APIs disagree with their docs

`Products.itemByProductType` threw when a supported product was absent even though the installed documentation says it returns null. Enumerating `Document.products` by index was reliable. Reading `Workspace.productType` from the general workspace collection also threw; use product-scoped workspace access or stable workspace IDs.

### Simulation study creation is not headless

`Simulations.createStudy` opened a modal New Study dialog and blocked the MCP request. Canceling the dialog still left a default static-stress study and simulation case product. The returned load collection reported one item but `item(0)` threw `InternalValidationError`, and its Python surface exposed constraint methods rather than load constructors. No solve/results method was found on the installed `Study` API. See [advanced-workflows.md](advanced-workflows.md).

## Not yet proven

The general script route can theoretically access much more of Fusion, but this run did not establish reliable recipes for mirror, thicken, boundary fill, sheet-metal rules/flat patterns, mesh conversion, drawings, CAM toolpaths, a complete simulation solve/results loop, generative design, electronics, appearances, export/import round trips, save/versioning, or cloud upload. Treat those as discovery tasks: query installed API docs, build an isolated probe, and add evidence before advertising support.

The lab geometry is a capability test, not a production design. No structural loads, fatigue, shop process, tolerances, material assignment, or drawing release were validated.
