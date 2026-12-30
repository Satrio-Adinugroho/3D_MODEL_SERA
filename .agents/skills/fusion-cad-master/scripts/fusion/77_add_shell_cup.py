import json
import math

import adsk.core
import adsk.fusion


def find_occurrence(root, component_name):
    for occurrence in root.occurrences:
        if occurrence.component.name == component_name:
            return occurrence
    return None


def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct) if app else None
    if not design:
        raise RuntimeError("The active product is not a Fusion design")
    root = design.rootComponent
    if not root.attributes.itemByName("fusion-cad-master", "lab-version"):
        raise RuntimeError("Refusing to build outside the marked lab document")

    occurrence = find_occurrence(root, "FCM_COMP_Cup")
    if occurrence:
        shell = occurrence.component.features.shellFeatures.itemByName("FCM_SH_Cup")
        if shell:
            print(json.dumps({"alreadyBuilt": True, "feature": shell.name}, sort_keys=True))
            return
        raise RuntimeError("Cup component exists without its shell; inspect partial state")

    transform = adsk.core.Matrix3D.create()
    transform.translation = adsk.core.Vector3D.create(12.5, 0, 0)
    occurrence = root.occurrences.addNewComponent(transform)
    component = occurrence.component
    component.name = "FCM_COMP_Cup"
    component.partNumber = "FCM-CUP"

    sketch = component.sketches.add(component.xYConstructionPlane)
    sketch.name = "FCM_SK_Cup_Profile"
    circle = sketch.sketchCurves.sketchCircles.addByCenterRadius(
        adsk.core.Point3D.create(0, 0, 0), 1.0
    )
    sketch.geometricConstraints.addCoincident(circle.centerSketchPoint, sketch.originPoint)
    diameter = sketch.sketchDimensions.addDiameterDimension(
        circle, adsk.core.Point3D.create(1.2, 0, 0)
    )
    diameter.parameter.expression = "20 mm"
    extrude = component.features.extrudeFeatures.addSimple(
        sketch.profiles.item(0),
        adsk.core.ValueInput.createByString("20 mm"),
        adsk.fusion.FeatureOperations.NewBodyFeatureOperation,
    )
    extrude.name = "FCM_EX_Cup_Blank"
    body = extrude.bodies.item(0)
    body.name = "FCM_BD_Cup"

    top_face = None
    for face in body.faces:
        plane = adsk.core.Plane.cast(face.geometry)
        if plane and math.isclose(plane.origin.z, 2.0, rel_tol=0, abs_tol=1e-5):
            top_face = face
    if not top_face:
        raise RuntimeError("Could not identify the cup top face")
    entities = adsk.core.ObjectCollection.create()
    entities.add(top_face)
    shell_input = component.features.shellFeatures.createInput(entities, False)
    if not shell_input:
        raise RuntimeError("Failed to create shell input")
    shell_input.insideThickness = adsk.core.ValueInput.createByString("1.5 mm")
    shell_input.outsideThickness = adsk.core.ValueInput.createByString("0 mm")
    shell = component.features.shellFeatures.add(shell_input)
    if not shell:
        raise RuntimeError("Failed to shell the cup")
    shell.name = "FCM_SH_Cup"

    body = component.bRepBodies.itemByName("FCM_BD_Cup")
    print(
        json.dumps(
            {
                "alreadyBuilt": False,
                "component": component.name,
                "sketchFullyConstrained": sketch.isFullyConstrained,
                "extrude": extrude.name,
                "shell": shell.name,
                "shellHealth": shell.healthState,
                "bodyFaceCount": body.faces.count,
                "bodyVolumeCm3": body.volume,
            },
            sort_keys=True,
        )
    )
