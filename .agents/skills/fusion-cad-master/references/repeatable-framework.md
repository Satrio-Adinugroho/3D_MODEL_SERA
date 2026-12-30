# Repeatable Fusion MCP framework

Use this loop for any non-trivial Fusion task. The probe scripts live in `../scripts/` and require only standard Python outside Fusion.

## 1. Protect state

List open documents and record active/modified/saved state. Never use a user's modified document as a test bed. For capability experiments, create a new unsaved Fusion design and mark it with a unique root attribute or part number. Root component names cannot be changed in an unsaved design on the tested Fusion build.

Define acceptance criteria before mutation: envelope, critical dimensions, component/body counts, expected feature names, clearances, volume/mass ranges, interference expectation, and required views.

## 2. Discover, then narrow

Run `tools/list` and query installed Fusion API documentation. Query an exact class, then the exact member under a class filter. Broad documentation results are capped or incomplete on the tested adapter.

```powershell
python .agents\skills\fusion-cad-master\scripts\fusion_mcp_probe.py list-tools
python .agents\skills\fusion-cad-master\scripts\fusion_mcp_probe.py call fusion_mcp_read --args '{"queryType":"apiDocumentation","searchPattern":"^add$","apiCategory":"member","filter":"adsk.fusion.ExtrudeFeatures"}'
```

## 3. Baseline with data and views

Run the inventory script, capture an isometric view plus the orthographic views needed for the claim, and record the active design's parameters, bodies, features, health, and bounding boxes.

```powershell
python .agents\skills\fusion-cad-master\scripts\fusion_mcp_probe.py run-script .agents\skills\fusion-cad-master\scripts\fusion\00_inventory.py
python .agents\skills\fusion-cad-master\scripts\capture_screenshot.py artifacts\baseline.png --direction iso-top-right --opaque
```

Do not infer dimensions, hidden clearances, or health from screenshots. Do not infer overall correctness from feature health.

## 4. Execute one logical transaction

Use a small script with a unique precondition, deterministic names, and bounded JSON output. The local probe validates Python syntax and enforces exactly one top-level `run(_context)` before sending.

Prefer this mutation shape:

1. Assert the expected document marker and required predecessor entities.
2. If the uniquely named output exists, validate it and return `alreadyBuilt`.
3. Create or change one logical feature group.
4. Name outputs immediately.
5. Call `computeAll()` when downstream recompute matters.
6. Print the observed counts, expressions, dimensions, health, and envelope.

Never use `--unsafe-script` outside a deliberately isolated adapter test. A missing `run` can repeat the previous payload's mutation.

## 5. Verify at three levels

- **API:** parameter expressions/units, fully constrained sketches, feature health/messages, component/body counts, bounding boxes, volume/mass, joints, and interference.
- **Visual:** fitted/padded isometric and relevant orthographic screenshots.
- **Behavioral:** change one controlling parameter, recompute, measure the intended change, restore it, recompute, and compare with the baseline.

For topology-changing features, assert more than health. The tested 20 mm fillet on an 8 mm thick, 60 mm diameter base remained healthy but reduced the envelope to the 24 mm boss. Envelope and volume checks caught what health did not.

## 6. Recover from evidence

If a step throws, inventory the partial state before doing anything else. Use one MCP undo only when the failed operation is certainly the most recent committed transaction. If other operations intervened, use a uniquely named feature's `deleteMe()` in an isolated lab or ask before destructive cleanup in user work.

Stop after two materially different implementations fail at the same step. Query exact API docs, preserve the traceback, explain the blocker, and choose a safer modeling strategy.

## 7. Report and preserve authority

Report changes, verification evidence, assumptions, risks, document state, and whether work is unsaved. Saving, exporting, overwriting, closing a modified document, or discarding changes remains a separate user-authorized action.

## Probe suite order

The scripts in `../scripts/fusion/` form a reproducible lab:

1. `00_inventory.py`
2. `10_create_lab_document.py`
3. `20_build_parametric_base.py`
4. `30_add_offset_boss.py`
5. `40_add_circular_hole_pattern.py`
6. `60_add_verified_fillet.py`
7. `70_revision_roundtrip.py`
8. `75_add_component_joint_test.py`
9. `76_add_hole_and_chamfer.py`
10. `77_add_shell_cup.py`
11. `80_verify_lab.py`
12. `82_interference_probe.py`

Advanced discovery probes are intentionally separate:

- `100_probe_advanced_products.py` and `101_list_lab_documents.py`: read-only product/workspace inventory.
- `105_create_simulation_lab.py` through `114_inspect_simulation_precheck.py`: material/physical-property and simulation boundary probes. `112` can open a blocking modal and is never a headless default step.
- `121_list_engineering_materials.py`: read-only material-library inventory.
- `130_create_advanced_feature_lab.py`: isolated revolve, loft, and sweep capability lab.

Files prefixed `50`, `91`, `92`, `93`, or `94` are controlled failure probes. Run them only in a disposable marked lab. `55_remove_oversized_fillet.py` removes the uniquely named topology-destructive fillet created by probe `50`.
