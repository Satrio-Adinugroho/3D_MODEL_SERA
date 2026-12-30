import json

import adsk.core
import adsk.fusion


def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct) if app else None
    if not design:
        raise RuntimeError("The active product is not a Fusion design")
    root = design.rootComponent
    if not root.attributes.itemByName("fusion-cad-master", "lab-version"):
        raise RuntimeError("Refusing to repair sketches outside the marked lab document")

    targets = ("FCM_SK_Base_Profile", "FCM_SK_Center_Hole")
    result = {}
    for name in targets:
        sketch = root.sketches.itemByName(name)
        if not sketch:
            raise RuntimeError(f"Missing expected sketch {name}")
        before = sketch.isFullyConstrained
        if not before:
            if sketch.sketchCurves.sketchCircles.count != 1:
                raise RuntimeError(f"Expected exactly one circle in {name}")
            circle = sketch.sketchCurves.sketchCircles.item(0)
            constraint = sketch.geometricConstraints.addCoincident(
                circle.centerSketchPoint, sketch.originPoint
            )
            if not constraint:
                raise RuntimeError(f"Failed to constrain {name} to its origin")
        result[name] = {"before": before, "after": sketch.isFullyConstrained}

    print(json.dumps(result, sort_keys=True))
