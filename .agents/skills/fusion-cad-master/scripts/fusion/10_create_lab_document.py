import json

import adsk.core
import adsk.fusion


def run(_context: str):
    app = adsk.core.Application.get()
    if not app:
        raise RuntimeError("Fusion application is unavailable")

    previous_name = app.activeDocument.name if app.activeDocument else None
    document = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType, True)
    if not document:
        raise RuntimeError("Fusion did not create the lab document")

    design = adsk.fusion.Design.cast(document.products.itemByProductType("DesignProductType"))
    if not design:
        design = adsk.fusion.Design.cast(app.activeProduct)
    if not design:
        raise RuntimeError("The created document does not contain a Fusion design")

    design.designType = adsk.fusion.DesignTypes.ParametricDesignType
    root = design.rootComponent
    # Fusion rejects attempts to rename the root component of an unsaved design.
    # Metadata and attributes are stable lab markers and do not depend on the UI name.
    root.partNumber = "FCM-MCP-LAB"
    root.description = "Unsaved fusion-cad-master capability probe document"
    attribute = root.attributes.add("fusion-cad-master", "lab-version", "1")
    if not attribute:
        raise RuntimeError("Failed to mark the lab root component")

    print(
        json.dumps(
            {
                "created": True,
                "previousDocument": previous_name,
                "activeDocument": document.name,
                "rootName": root.name,
                "rootPartNumber": root.partNumber,
                "designType": design.designType,
                "isModified": document.isModified,
                "isSaved": bool(document.dataFile),
            },
            sort_keys=True,
        )
    )
