import json

import adsk.core
import adsk.fusion


def snapshot(design):
    root = design.rootComponent
    body = root.bRepBodies.itemByName("FCM_BD_Coupon")
    if not body:
        raise RuntimeError("The coupon body is missing")
    box = body.boundingBox
    unhealthy = []
    for index in range(design.timeline.count):
        entity = design.timeline.item(index).entity
        if hasattr(entity, "healthState"):
            state = entity.healthState
            if state not in (
                adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState,
                adsk.fusion.FeatureHealthStates.WarningFeatureHealthState,
            ):
                unhealthy.append(
                    {
                        "index": index,
                        "name": getattr(entity, "name", None),
                        "healthState": state,
                        "message": getattr(entity, "errorOrWarningMessage", ""),
                    }
                )
    return {
        "xSizeCm": box.maxPoint.x - box.minPoint.x,
        "zSizeCm": box.maxPoint.z - box.minPoint.z,
        "volumeCm3": body.volume,
        "faceCount": body.faces.count,
        "edgeCount": body.edges.count,
        "unhealthy": unhealthy,
    }


def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct) if app else None
    if not design:
        raise RuntimeError("The active product is not a Fusion design")
    root = design.rootComponent
    if not root.attributes.itemByName("fusion-cad-master", "lab-version"):
        raise RuntimeError("Refusing to revise outside the marked lab document")

    parameter = design.userParameters.itemByName("FCM_outer_diameter")
    if not parameter:
        raise RuntimeError("Missing FCM_outer_diameter")
    original_expression = parameter.expression
    before = snapshot(design)

    parameter.expression = "64 mm"
    if not design.computeAll():
        raise RuntimeError("computeAll returned false after the test revision")
    changed = snapshot(design)

    parameter.expression = original_expression
    if not design.computeAll():
        raise RuntimeError("computeAll returned false after restoring the parameter")
    restored = snapshot(design)

    if abs(restored["xSizeCm"] - before["xSizeCm"]) > 1e-6:
        raise RuntimeError("The restored model did not return to its original X envelope")
    print(
        json.dumps(
            {
                "parameter": parameter.name,
                "originalExpression": original_expression,
                "testExpression": "64 mm",
                "before": before,
                "changed": changed,
                "restored": restored,
            },
            sort_keys=True,
        )
    )
