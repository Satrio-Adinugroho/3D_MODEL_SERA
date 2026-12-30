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
    body = root.bRepBodies.itemByName("FCM_SIM_Beam")
    if not sketch or not body:
        raise RuntimeError("Simulation beam entities are missing")

    lines = []
    for index in range(sketch.sketchCurves.sketchLines.count):
        line = sketch.sketchCurves.sketchLines.item(index)
        lines.append(
            {
                "index": index,
                "start": [line.startSketchPoint.geometry.x, line.startSketchPoint.geometry.y],
                "end": [line.endSketchPoint.geometry.x, line.endSketchPoint.geometry.y],
                "isConstruction": line.isConstruction,
            }
        )
    constraints = []
    for index in range(sketch.geometricConstraints.count):
        constraint = sketch.geometricConstraints.item(index)
        constraints.append(constraint.objectType)
    dimensions = []
    for index in range(sketch.sketchDimensions.count):
        dimension = sketch.sketchDimensions.item(index)
        dimensions.append(
            {
                "objectType": dimension.objectType,
                "expression": dimension.parameter.expression,
                "value": dimension.parameter.value,
            }
        )

    physical = body.getPhysicalProperties(
        adsk.fusion.CalculationAccuracy.VeryHighCalculationAccuracy
    )
    print(
        json.dumps(
            {
                "fullyConstrained": sketch.isFullyConstrained,
                "lines": lines,
                "constraintCount": sketch.geometricConstraints.count,
                "constraints": constraints,
                "dimensions": dimensions,
                "material": body.material.name if body.material else None,
                "physical": {
                    "accuracy": physical.accuracy,
                    "densityKgPerCm3": physical.density,
                    "massKg": physical.mass,
                    "volumeCm3": physical.volume,
                    "centerOfMassCm": [
                        physical.centerOfMass.x,
                        physical.centerOfMass.y,
                        physical.centerOfMass.z,
                    ],
                },
            },
            sort_keys=True,
        )
    )
