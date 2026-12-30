# Advanced Fusion workflows

Read this before using simulation, CAM, materials, mesh, export/import, or advanced feature families. Installed documentation proves that a class exists; it does not prove that the Python binding is complete, headless, or safe.

## Discovery framework

1. Query the exact class and exact member in the installed API documentation. Broad searches were capped at five results.
2. Enumerate `Application.supportedProductTypes`, then enumerate `Document.products` by index. Do not probe absent products with `itemByProductType`: the tested build threw instead of returning null as documented.
3. Create a marked unsaved lab with a single-purpose target body. Record product types, document modification state, and workspace state before activation.
4. Activate a workspace only when needed. Treat an already active workspace as success even if `Workspace.activate()` returns false.
5. Set a short client timeout and watch for a modal. A Fusion API call can open UI and block the MCP request.
6. After any timeout or canceled modal, re-enumerate products, studies, features, and document state. Cancellation does not guarantee rollback.
7. Claim only the last observable invariant. “Study created” is not “study configured,” and neither is “study solved.”

Use `scripts/probe_advanced_api.py --area <area>` to map exact installed classes without mutating Fusion. Use the numbered scripts under `scripts/fusion/` only in marked labs.

## Materials and physical properties

Observed working routes:

- `Application.materialLibraries` and library/material enumeration;
- assignment of `Aluminum 6061` from `Fusion Material Library` to a non-transient `BRepBody`;
- very-high-accuracy physical properties through `BRepBody.getPhysicalProperties(CalculationAccuracy.VeryHighCalculationAccuracy)`;
- expected mass for a 120 x 20 x 10 mm beam: 24 cm3 at 0.0027 kg/cm3 produced 0.0648 kg.

Fusion reports density in database units. Label it as kg/cm3 when printing the raw value; do not relabel it kg/m3 without conversion. Material assignment changes document state.

## Advanced solid features

`130_create_advanced_feature_lab.py` created and recomputed healthy revolve, loft, and sweep features in separate components:

- full 360-degree revolve: 31.4159 cm3;
- two-section offset loft: 15.8755 cm3;
- line-and-arc sweep: 5.6090 cm3.

Those values prove the feature routes, not production design quality. The capability sketches were intentionally minimal and reported under-constrained. A real part still needs named dimensions, constraint closure, stable references, interface checks, and a revision test.

## Simulation: useful API, incomplete automation

The installed `adsk.sim` documentation exposes static stress, nonlinear static, modal, buckling, thermal, thermal stress, electronics cooling, dynamic event, quasi-static event, shape optimization, and injection molding study types. Runtime observations were narrower:

- workspace ID `SimulationEnvironment` initialized `SimStudiesProductType`, `WorkingModelProductType`, and a simulation model;
- `Simulations.createStudy` opened the interactive **New Study** dialog and blocked the MCP request;
- canceling that dialog did not restore the baseline: a default `Study 1 - Static Stress` and `SimCaseProductType` remained;
- the study reported one load case, three precheck messages, zero constraints, and a load count of one;
- `loadCase.loads.item(0)` threw `InternalValidationError`, while `dir(loadCase.loads)` exposed constraint-creation methods instead of load-creation methods;
- installed `Study` documentation exposed precheck state/messages but no solve or results method.

Therefore the tested server can initialize and inspect simulation state, but it has no reliable headless recipe for a complete load/constraint/solve/results loop. Do not automate the modal or claim FEA results from this route. Treat `112_create_static_stress_study.py` as a controlled hybrid probe, not a normal build step.

## CAM, mesh, and exchange

Installed documentation exposes CAM setups/operations/toolpath methods, triangle-mesh calculation, mesh conversion, STEP/STL export, and STEP import. These were documentation-mapped but not runtime-proven in the final probe set. Before advertising them:

- initialize the product in a disposable marked lab;
- build one minimal valid setup or mesh/export target;
- verify generated entities or files outside the API response;
- record licensing, cloud, UI, and machine-library prerequisites;
- keep export and save behind explicit user authorization.

Do not use internal text commands to bridge missing public APIs. A brittle UI shortcut is not a repeatable MCP capability.
