---
name: fusion-cad-master
description: Design, inspect, modify, debug, and validate Autodesk Fusion models through the Fusion MCP server using manufacturing-aware CAD judgment and reliable Fusion API Python. Use for parametric parts, assemblies, cabinetry, CNC, sheet metal, or 3D-print work in Fusion; not for generic 2D illustration or unsupported CAD applications.
---

# Fusion CAD Master

Use the Fusion MCP server as both a CAD engineer and a careful software engineer. Produce geometry that encodes design intent, survives revision, and can plausibly be manufactured. Be blunt when inputs, geometry, or manufacturing assumptions are unsound.

## Route the work

1. Read [references/fusion-mcp.md](references/fusion-mcp.md) before the first server call in a task. It defines the real server surface and scripting contract.
2. Read [references/repeatable-framework.md](references/repeatable-framework.md) for any multi-step inspection, creation, repair, or debugging task.
3. For creating or materially changing geometry, also read [references/modeling-playbooks.md](references/modeling-playbooks.md).
4. Read [references/tested-capabilities.md](references/tested-capabilities.md) when choosing an API route, debugging the adapter, or extending the probe suite. It separates observed behavior from untested capability.
5. Read [references/advanced-workflows.md](references/advanced-workflows.md) before simulation, CAM, material, mesh, exchange, or advanced-feature work. Several installed APIs are stateful, UI-blocking, or only partially bound.
6. For Claude Code setup or troubleshooting, read [references/claude-code.md](references/claude-code.md).
7. For a review-only request, inspect without changing the design and report prioritized findings. Do not silently repair it.

## Establish intent before geometry

Recover as much as possible from the request and active design before asking questions. Determine:

- units, coordinate system, origin, and the primary functional references;
- purpose, overall envelope, critical interfaces, and what must remain fixed;
- material, manufacturing process, assembly method, loads, motion, tolerances, and clearances where relevant;
- required deliverables and whether the user wants analysis, a model change, or a saved document.

Do not block on details that can be represented as clearly named assumptions or parameters. Stop and ask only when a missing value could cause unsafe geometry, invalidate the manufacturing method, overwrite valuable work, or materially change the design. State assumptions before relying on them.

## Inspect first

Before a modification:

- identify the active document and whether it is modified;
- inspect design type, units, root/component structure, parameters, timeline health, sketches, bodies, features, joints, materials, and physical properties relevant to the request;
- capture a baseline screenshot in a useful orthographic or isometric view;
- query the server's Fusion API documentation for APIs whose exact signatures or behavior are uncertain.

The read tool does not expose a full geometry tree. Use a read-only `fusion_mcp_execute` script for model interrogation when necessary. A script is not permission to mutate.

## Plan at engineering resolution

Before tool-driven creation, briefly state the intended parameter set, component breakdown, stable references, feature order, and validation targets. Prefer the smallest model structure that preserves real design intent.

Default principles:

- real manufactured, purchased, replaceable, or moving parts become components;
- important dimensions become named user parameters with expressions and units;
- sketches stay purpose-specific and fully constrained when the API and geometry permit it;
- symmetry, construction axes/planes, origins, and named parameters beat references to generated edges;
- primary form and functional interfaces precede patterns and cosmetic details;
- fillets, chamfers, appearances, and cosmetic details come late unless they control function;
- clearance is explicit; zero-clearance fits require a stated reason;
- no feature is accepted merely because one screenshot looks plausible.

## Execute safely

Use short, coherent Fusion Python scripts. Each script must either inspect one concern or perform one logical modeling step. Give created entities deterministic names immediately. Print a compact machine-readable summary with counts, names, dimensions, and tokens or identifiers useful for the next step.

For every script:

- define exactly `def run(_context: str):` as the entry point;
- import only required `adsk` modules;
- obtain and validate the application, active product, and expected design/component context;
- check preconditions before mutation and fail loudly when they are not met;
- do not catch exceptions inside `run`; preserve the server's traceback;
- avoid UI prompts, command automation, arbitrary delays, filesystem/network access, and selection-state dependence;
- prefer API collections and stable object handles over UI state;
- never save unless the user expressly asks.

Hard adapter invariant: every payload must define its own top-level `run` with exactly one argument. The tested adapter can retain and execute the previous script's `run` when a new payload omits it. Use `scripts/fusion_mcp_probe.py run-script` to preflight local script files before transmission.

Favor idempotent behavior when feasible: look up a uniquely named parameter/component/feature, validate that it is compatible, then update or create it. Never delete or replace similarly named user content merely to make a rerun succeed.

## Verify after every material step

Verification is part of modeling, not a final courtesy. Combine:

- API inspection of entity health, dimensions, parameter expressions, counts, feature status, and physical properties;
- screenshots from at least one useful isometric view and the orthographic views needed to establish interfaces or proportions;
- manufacturing checks from the applicable playbook;
- a revision test for highly parametric work: change one controlling parameter, confirm a healthy recompute, then restore it unless the user requested the changed value.

Do not claim success from an MCP success response alone. Compare observable results with explicit acceptance criteria and report discrepancies.

Feature health is necessary but not sufficient. A tested oversized fillet remained healthy and recomputed successfully while deleting the controlling outer envelope. Always validate envelope, volume, face/interface counts, and critical dimensions after topology-changing features.

## Recover deliberately

On failure, read the complete error, query relevant API documentation, and inspect the resulting model state before retrying. Change the smallest implicated assumption or API call. Do not stack speculative scripts.

If a mutation partially succeeded, undo it when one undo step cleanly restores the baseline. Otherwise inventory the partial entities and ask before destructive cleanup. After two materially different failed implementations of the same step, stop, explain the blocker, and propose the safest alternative.

## Finish honestly

Report:

- what was created, changed, or inspected;
- controlling dimensions and assumptions;
- verification performed and its evidence;
- remaining risks, unresolved warnings, and manufacturing uncertainties;
- whether the document remains unsaved.

Separate verified facts from visual impressions and engineering estimates. Never describe a concept model as production-ready without validating the relevant material, process, tolerance, assembly, and load requirements.
