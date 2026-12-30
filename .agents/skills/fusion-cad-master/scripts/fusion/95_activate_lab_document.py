import json

import adsk.core
import adsk.fusion


def run(_context: str):
    app = adsk.core.Application.get()
    if not app:
        raise RuntimeError("Fusion application is unavailable")
    for index in range(app.documents.count):
        document = app.documents.item(index)
        design = adsk.fusion.Design.cast(
            document.products.itemByProductType("DesignProductType")
        )
        if not design:
            continue
        marker = design.rootComponent.attributes.itemByName(
            "fusion-cad-master", "lab-version"
        )
        if marker:
            if not document.activate():
                raise RuntimeError("Fusion refused to activate the marked lab document")
            print(
                json.dumps(
                    {
                        "activated": True,
                        "document": document.name,
                        "rootPartNumber": design.rootComponent.partNumber,
                    },
                    sort_keys=True,
                )
            )
            return
    raise RuntimeError("No open document contains the fusion-cad-master lab marker")
