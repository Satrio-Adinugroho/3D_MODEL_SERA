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
        raise RuntimeError("The active design is not the marked lab document")

    compute_ok = design.computeAll()
    parameters = []
    for index in range(design.userParameters.count):
        parameter = design.userParameters.item(index)
        parameters.append(
            {
                "name": parameter.name,
                "expression": parameter.expression,
                "unit": parameter.unit,
                "value": parameter.value,
            }
        )

    sketches = []
    for index in range(root.sketches.count):
        sketch = root.sketches.item(index)
        sketches.append(
            {
                "name": sketch.name,
                "fullyConstrained": sketch.isFullyConstrained,
                "profileCount": sketch.profiles.count,
                "curveCount": sketch.sketchCurves.count,
            }
        )

    timeline = []
    unhealthy = []
    for index in range(design.timeline.count):
        item = design.timeline.item(index)
        entity = item.entity
        entry = {
            "index": index,
            "name": getattr(entity, "name", None),
            "objectType": getattr(entity, "objectType", None),
        }
        if hasattr(entity, "healthState"):
            entry["healthState"] = entity.healthState
            entry["message"] = getattr(entity, "errorOrWarningMessage", "")
            if entity.healthState != adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState:
                unhealthy.append(entry.copy())
        timeline.append(entry)

    bodies = []
    for body in root.bRepBodies:
        box = body.boundingBox
        cylinders = []
        for face in body.faces:
            cylinder = adsk.core.Cylinder.cast(face.geometry)
            if cylinder:
                cylinders.append(cylinder.radius)
        physical = body.physicalProperties
        bodies.append(
            {
                "name": body.name,
                "isSolid": body.isSolid,
                "volumeCm3": body.volume,
                "areaCm2": body.area,
                "massKg": physical.mass,
                "faceCount": body.faces.count,
                "edgeCount": body.edges.count,
                "cylinderRadiiCm": sorted(cylinders),
                "boundingBoxCm": {
                    "min": [box.minPoint.x, box.minPoint.y, box.minPoint.z],
                    "max": [box.maxPoint.x, box.maxPoint.y, box.maxPoint.z],
                },
            }
        )

    print(
        json.dumps(
            {
                "computeAll": compute_ok,
                "document": app.activeDocument.name,
                "isModified": app.activeDocument.isModified,
                "rootPartNumber": root.partNumber,
                "parameterCount": len(parameters),
                "parameters": parameters,
                "sketches": sketches,
                "timeline": timeline,
                "unhealthy": unhealthy,
                "bodies": bodies,
                "occurrenceCount": root.allOccurrences.count,
            },
            sort_keys=True,
        )
    )
