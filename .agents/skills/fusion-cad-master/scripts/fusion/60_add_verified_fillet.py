import json
import math

import adsk.core
import adsk.fusion


def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct) if app else None
    if not design:
        raise RuntimeError("The active product is not a Fusion design")
    root = design.rootComponent
    if not root.attributes.itemByName("fusion-cad-master", "lab-version"):
        raise RuntimeError("Refusing to build outside the marked lab document")
    existing = root.features.filletFeatures.itemByName("FCM_FIL_Base_Edges")
    if existing:
        print(json.dumps({"alreadyBuilt": True, "feature": existing.name}, sort_keys=True))
        return

    body = root.bRepBodies.itemByName("FCM_BD_Coupon")
    if not body:
        raise RuntimeError("The coupon body is missing")
    before_volume = body.volume
    before_box = body.boundingBox
    before_x_size = before_box.maxPoint.x - before_box.minPoint.x

    edges = adsk.core.ObjectCollection.create()
    for edge in body.edges:
        geometry = adsk.core.Circle3D.cast(edge.geometry)
        if geometry and math.isclose(geometry.radius, 3.0, rel_tol=0, abs_tol=1e-5):
            edges.add(edge)
    if edges.count != 2:
        raise RuntimeError(f"Expected two outer base edges, found {edges.count}")

    feature_input = root.features.filletFeatures.createInput()
    feature_input.edgeSetInputs.addConstantRadiusEdgeSet(
        edges, adsk.core.ValueInput.createByString("FCM_edge_radius"), False
    )
    feature = root.features.filletFeatures.add(feature_input)
    if not feature:
        raise RuntimeError("Failed to create the verified base fillet")
    feature.name = "FCM_FIL_Base_Edges"
    if not design.computeAll():
        raise RuntimeError("computeAll failed after creating the verified fillet")

    body = root.bRepBodies.itemByName("FCM_BD_Coupon")
    after_box = body.boundingBox
    after_x_size = after_box.maxPoint.x - after_box.minPoint.x
    if abs(after_x_size - before_x_size) > 1e-5:
        raise RuntimeError(
            f"Fillet changed the controlling X envelope from {before_x_size} to {after_x_size} cm"
        )
    print(
        json.dumps(
            {
                "alreadyBuilt": False,
                "feature": feature.name,
                "selectedEdgeCount": edges.count,
                "healthState": feature.healthState,
                "xSizeCm": after_x_size,
                "volumeBeforeCm3": before_volume,
                "volumeAfterCm3": body.volume,
                "faceCount": body.faces.count,
            },
            sort_keys=True,
        )
    )
