import json

import adsk.core
import adsk.fusion


def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct) if app else None
    if not design:
        raise RuntimeError("The active product is not a Fusion design")
    root = design.rootComponent
    if not root.attributes.itemByName("fusion-cad-master", "simulation-lab-version"):
        raise RuntimeError("The active design is not the marked simulation lab")
    sketch = root.sketches.itemByName("FCM_SIM_SK_Beam")
    if not sketch:
        raise RuntimeError("Simulation beam sketch is missing")
    if sketch.isFullyConstrained:
        print(json.dumps({"alreadyConstrained": True}, sort_keys=True))
        return
    if sketch.geometricConstraints.count != 1:
        raise RuntimeError(
            "Expected only the origin coincidence before deterministic repair, found "
            f"{sketch.geometricConstraints.count} constraints"
        )

    lines = sketch.sketchCurves.sketchLines
    if lines.count != 4:
        raise RuntimeError(f"Expected four rectangle lines, found {lines.count}")
    constraints = sketch.geometricConstraints
    constraints.addHorizontal(lines.item(0))
    constraints.addVertical(lines.item(1))
    constraints.addHorizontal(lines.item(2))
    constraints.addVertical(lines.item(3))
    if not design.computeAll():
        raise RuntimeError("Sketch constraint repair failed to recompute")
    if not sketch.isFullyConstrained:
        raise RuntimeError("Rectangle remained under-constrained after explicit H/V constraints")

    print(
        json.dumps(
            {
                "alreadyConstrained": False,
                "fullyConstrained": sketch.isFullyConstrained,
                "constraintCount": sketch.geometricConstraints.count,
            },
            sort_keys=True,
        )
    )
