# Manufacturing-aware modeling playbooks

Read the relevant sections before creating or materially changing geometry. These are decision checks, not substitutes for part-specific engineering.

## Shared parametric architecture

Define a compact parameter vocabulary before modeling:

- envelope: `overall_width`, `overall_depth`, `overall_height`;
- stock/process: `material_thickness`, `wall_thickness`, `kerf`, `tool_diameter`;
- interfaces: hole diameter/spacing, shaft axis, mating faces, connector keep-outs;
- fits: `clearance`, `press_interference`, `door_reveal`, or process-specific allowance;
- finishing: a small intentional family of radii and chamfers.

Prefer expressions that expose relationships, such as centered spacing or thickness multiples. Do not create a parameter for every dimension; name the dimensions that communicate intent or are likely to change.

Recommended feature order: stable references and skeleton, primary mass, functional cuts/interfaces, repeated features, assembly relationships, then edge treatment and appearance.

## Mechanical parts and assemblies

Establish load path, datum scheme, mating interfaces, fasteners, degrees of freedom, service access, and assembly sequence. Check minimum sections, edge distances, tool access, interference across motion, and whether modeled joints represent the intended mechanism.

Do not infer a safe load rating from geometry alone. Production claims require material condition, load cases, safety factor, fastener data, and appropriate analysis or testing.

For revisions, keep interface datums stable even when the outer form changes. Use rigid joints for fixed relationships and constrained motion joints only where movement is real.

## FDM or resin printing

Choose print orientation before finalizing geometry. Check wall/nozzle or cure constraints, unsupported overhangs, bridging, anisotropic load direction, elephant-foot-sensitive interfaces, trapped resin/support access, minimum holes, and post-processing.

Fits depend on machine, material, orientation, and calibration. Treat generic clearance ranges as prototypes, not guarantees. Provide test coupons for critical mating fits when feasible.

Avoid decorative fillets that create support-heavy undersides. Add stress-relief radii where layer separation or crack initiation is plausible.

## CNC machining

Model from stock and setup logic. Check cutter access, flute length, reach, workholding, setup count, internal radii, deep-pocket aspect ratios, thin floors/walls, drill depth, and deburring access.

Round tools do not create square internal corners. Size radii for a real cutter with relief; do not make the cutter rub a nominally identical corner radius. Identify features requiring another setup or process.

## Sheet metal

Use the sheet-metal environment and an applicable rule when the deliverable is a fabricated bent part. Validate thickness, inside bend radius, K-factor/bend allowance source, bend relief, minimum flange, hole-to-bend distance, grain direction, tool access, bend sequence, and flat pattern.

Do not model a bent plate as an arbitrary solid and call its flat pattern production-ready. Shop-specific tooling and bend tables override generic assumptions.

## Laser/router-cut sheet goods and cabinetry

Model actual panels/components, not one fused room-sized body. Define material thickness, joinery, face/edge treatment, fillers/scribes, reveals, toe kick, hardware overlays, back construction, and installation clearances.

Check wall/floor irregularity, door and drawer swing, appliance ventilation, outlets/switches/HVAC, chair and human clearance, shelf deflection, sheet yield, fastener access, transport, and installation sequence. Exterior alignment and visual rhythm are functional design inputs, not cleanup.

For router work, account for tool radius and dogbones/T-bones where square mating corners are required. For laser work, kerf and heat effects require process-specific fit tests.

## Review severity

Classify findings so the user can act:

- **Critical:** unsafe, impossible to manufacture/assemble, corrupt, or likely to destroy user work.
- **High:** wrong interface, broken parametric intent, unresolved interference, failed feature, or major tolerance error.
- **Medium:** fragile reference, unnecessary complexity, weak naming, excessive setup cost, or revision risk.
- **Low:** cosmetic inconsistency or maintainability improvement with no immediate functional consequence.

For each finding, cite the observed evidence, consequence, and smallest credible fix. If evidence is missing, label it as a question or risk rather than a defect.

## Completion gates

Use the gates relevant to the deliverable:

- geometry matches envelope and critical dimensions;
- parameters evaluate correctly and a representative change recomputes cleanly;
- sketches/features show no known unhealthy state;
- bodies/components and names reflect the real part structure;
- mating interfaces, motion, and clearances have numeric checks;
- material and process assumptions are explicit;
- assembly and tool access are plausible;
- orthographic plus isometric inspection reveals no obvious mismatch;
- mass/volume/bounding-box values are plausible when applicable;
- any unverified production assumptions are reported, not hidden.
