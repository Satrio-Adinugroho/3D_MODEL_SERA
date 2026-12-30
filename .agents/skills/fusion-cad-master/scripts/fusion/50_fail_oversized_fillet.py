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
        raise RuntimeError("Refusing to run a destructive probe outside the marked lab document")
    body = root.bRepBodies.itemByName("FCM_BD_Coupon")
    if not body:
        raise RuntimeError("The coupon body is missing")

    edges = adsk.core.ObjectCollection.create()
    selected = []
    for edge in body.edges:
        geometry = adsk.core.Circle3D.cast(edge.geometry)
        if geometry and math.isclose(geometry.radius, 3.0, rel_tol=0, abs_tol=1e-5):
            edges.add(edge)
            selected.append({"radiusCm": geometry.radius, "lengthCm": edge.length})
    if edges.count == 0:
        raise RuntimeError("Could not find the base outer circular edges")

    fillets = root.features.filletFeatures
    feature_input = fillets.createInput()
    feature_input.edgeSetInputs.addConstantRadiusEdgeSet(
        edges, adsk.core.ValueInput.createByString("20 mm"), False
    )
    feature = fillets.add(feature_input)
    if not feature:
        raise RuntimeError("Oversized fillet returned null without an exception")
    feature.name = "FCM_UNEXPECTED_Oversized_Fillet"
    print(json.dumps({"unexpectedSuccess": True, "selected": selected}, sort_keys=True))
