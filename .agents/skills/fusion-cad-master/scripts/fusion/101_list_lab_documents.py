import json

import adsk.core
import adsk.fusion
import adsk.sim


def run(_context: str):
    app = adsk.core.Application.get()
    if not app:
        raise RuntimeError("Fusion application is unavailable")
    rows = []
    marker_keys = ("lab-version", "simulation-lab-version", "advanced-lab-version")
    for document_index in range(app.documents.count):
        document = app.documents.item(document_index)
        design = None
        simulations = None
        design_products = []
        product_types = []
        for product_index in range(document.products.count):
            product = document.products.item(product_index)
            product_types.append(product.productType)
            candidate = adsk.fusion.Design.cast(product)
            candidate_simulations = adsk.sim.Simulations.cast(product)
            if candidate:
                design_products.append(
                    {
                        "productType": product.productType,
                        "partNumber": candidate.rootComponent.partNumber,
                    }
                )
            if candidate and product.productType == "DesignProductType":
                design = candidate
            if candidate_simulations:
                simulations = candidate_simulations
        markers = []
        if design:
            for key in marker_keys:
                if design.rootComponent.attributes.itemByName("fusion-cad-master", key):
                    markers.append(key)
        rows.append(
            {
                "index": document_index,
                "name": document.name,
                "isActive": document == app.activeDocument,
                "isModified": document.isModified,
                "partNumber": design.rootComponent.partNumber if design else None,
                "markers": markers,
                "productTypes": product_types,
                "designProducts": design_products,
                "simulationStudyCount": simulations.studies.count if simulations else None,
                "simulationModelCount": (
                    simulations.simulationModels.count if simulations else None
                ),
            }
        )
    print(
        json.dumps(
            {
                "activeProduct": app.activeProduct.objectType if app.activeProduct else None,
                "documents": rows,
            },
            sort_keys=True,
        )
    )
