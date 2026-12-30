import json

import adsk.core
import adsk.fusion


def run(_context: str):
    app = adsk.core.Application.get()
    if not app:
        raise RuntimeError("Fusion application is unavailable")

    documents = []
    for index in range(app.documents.count):
        document = app.documents.item(index)
        documents.append(
            {
                "name": document.name,
                "isActive": document == app.activeDocument,
                "isModified": document.isModified,
                "objectType": document.objectType,
            }
        )

    design = adsk.fusion.Design.cast(app.activeProduct)
    active = {
        "document": app.activeDocument.name if app.activeDocument else None,
        "productType": app.activeProduct.objectType if app.activeProduct else None,
        "isDesign": bool(design),
        "hasViewport": bool(app.activeViewport),
    }
    if design:
        root = design.rootComponent
        active.update(
            {
                "designType": design.designType,
                "defaultLengthUnits": design.unitsManager.defaultLengthUnits,
                "rootName": root.name,
                "userParameterCount": design.userParameters.count,
                "occurrenceCount": root.allOccurrences.count,
                "bodyCount": root.bRepBodies.count,
                "sketchCount": root.sketches.count,
                "timelineCount": design.timeline.count,
            }
        )

    print(json.dumps({"documents": documents, "active": active}, sort_keys=True))
