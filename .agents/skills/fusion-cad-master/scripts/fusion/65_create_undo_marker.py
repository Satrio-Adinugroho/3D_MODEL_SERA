import json

import adsk.core
import adsk.fusion


def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct) if app else None
    if not design:
        raise RuntimeError("The active product is not a Fusion design")
    if not design.rootComponent.attributes.itemByName("fusion-cad-master", "lab-version"):
        raise RuntimeError("Refusing to create an undo marker outside the marked lab document")
    if design.userParameters.itemByName("FCM_undo_marker"):
        raise RuntimeError("FCM_undo_marker already exists; clean it up before repeating the probe")
    parameter = design.userParameters.add(
        "FCM_undo_marker",
        adsk.core.ValueInput.createByString("1"),
        "",
        "Temporary marker for fusion_mcp_update undo/redo probing",
    )
    if not parameter:
        raise RuntimeError("Failed to create FCM_undo_marker")
    print(json.dumps({"created": True, "parameterCount": design.userParameters.count}))
