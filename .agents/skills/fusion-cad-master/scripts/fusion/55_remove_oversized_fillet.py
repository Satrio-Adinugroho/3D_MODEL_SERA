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
        raise RuntimeError("Refusing to delete a feature outside the marked lab document")

    feature = root.features.filletFeatures.itemByName("FCM_UNEXPECTED_Oversized_Fillet")
    if not feature:
        print(json.dumps({"alreadyRemoved": True}, sort_keys=True))
        return
    if not feature.deleteMe():
        raise RuntimeError("Fusion refused to delete the uniquely named oversized fillet")
    if not design.computeAll():
        raise RuntimeError("computeAll failed after removing the oversized fillet")

    body = root.bRepBodies.itemByName("FCM_BD_Coupon")
    if not body:
        raise RuntimeError("The coupon body did not recover after fillet removal")
    box = body.boundingBox
    x_size = box.maxPoint.x - box.minPoint.x
    if abs(x_size - 6.0) > 1e-5:
        raise RuntimeError(f"Expected recovered X envelope of 6 cm, observed {x_size}")
    print(
        json.dumps(
            {
                "removed": True,
                "xSizeCm": x_size,
                "volumeCm3": body.volume,
                "faceCount": body.faces.count,
                "timelineCount": design.timeline.count,
            },
            sort_keys=True,
        )
    )
