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
    occurrence = find_occurrence(root, "FCM_COMP_Sleeve")
    if not occurrence:
        raise RuntimeError("Create FCM_COMP_Sleeve before this probe")
    component = occurrence.component

    hole = component.features.holeFeatures.itemByName("FCM_HOLE_Sleeve")
    if not hole:
        body = component.bRepBodies.itemByName("FCM_BD_Sleeve")
        if not body:
            raise RuntimeError("The sleeve body is missing")
        top_face = None
        for face in body.faces:
            plane = adsk.core.Plane.cast(face.geometry)
            if plane and math.isclose(plane.origin.z, 1.2, rel_tol=0, abs_tol=1e-5):
                top_face = face
        if not top_face:
            raise RuntimeError("Could not identify the sleeve top face")

        point_sketch = component.sketches.add(top_face)
        point_sketch.name = "FCM_SK_Sleeve_Hole_Point"
        point = point_sketch.sketchPoints.add(adsk.core.Point3D.create(0, 0, 0))
        points = adsk.core.ObjectCollection.create()
        points.add(point)
        hole_input = component.features.holeFeatures.createSimpleInput(
            adsk.core.ValueInput.createByString("6 mm")
        )
        if not hole_input.setPositionBySketchPoints(points):
            raise RuntimeError("Failed to position the sleeve hole from its sketch point")
        if not hole_input.setDistanceExtent(adsk.core.ValueInput.createByString("13 mm")):
            raise RuntimeError("Failed to set the sleeve hole depth")
        hole = component.features.holeFeatures.add(hole_input)
        if not hole:
            raise RuntimeError("Failed to create the sleeve hole")
        hole.name = "FCM_HOLE_Sleeve"

    chamfer = component.features.chamferFeatures.itemByName("FCM_CH_Sleeve_Ends")
    if not chamfer:
        body = component.bRepBodies.itemByName("FCM_BD_Sleeve")
        edges = adsk.core.ObjectCollection.create()
        for edge in body.edges:
            circle = adsk.core.Circle3D.cast(edge.geometry)
            if circle and math.isclose(circle.radius, 0.8, rel_tol=0, abs_tol=1e-5):
                edges.add(edge)
        if edges.count != 2:
            raise RuntimeError(f"Expected two sleeve outer edges, found {edges.count}")
        chamfer_input = component.features.chamferFeatures.createInput2()
        if not chamfer_input.chamferEdgeSets.addEqualDistanceChamferEdgeSet(
            edges, adsk.core.ValueInput.createByString("1 mm"), False
        ):
            raise RuntimeError("Failed to define sleeve chamfer edge set")
        chamfer = component.features.chamferFeatures.add(chamfer_input)
        if not chamfer:
            raise RuntimeError("Failed to create the sleeve chamfer")
        chamfer.name = "FCM_CH_Sleeve_Ends"

    body = component.bRepBodies.itemByName("FCM_BD_Sleeve")
    print(
        json.dumps(
            {
                "hole": hole.name,
                "holeHealth": hole.healthState,
                "chamfer": chamfer.name,
                "chamferHealth": chamfer.healthState,
                "bodyFaceCount": body.faces.count,
                "bodyVolumeCm3": body.volume,
            },
            sort_keys=True,
        )
    )
