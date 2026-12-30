import json

import adsk.cam
import adsk.core
import adsk.fusion
import adsk.sim


def run(_context: str):
    app = adsk.core.Application.get()
    if not app or not app.activeDocument:
        raise RuntimeError("Fusion application or active document is unavailable")

    document = app.activeDocument
    products = document.products
    product_types = list(app.supportedProductTypes)
    product_rows = []
    product_by_type = {}
    for index in range(products.count):
        product = products.item(index)
        product_by_type[product.productType] = product
        product_rows.append(
            {
                "productType": product.productType,
                "objectType": product.objectType,
            }
        )

    workspaces = []
    for index in range(app.userInterface.workspaces.count):
        workspace = app.userInterface.workspaces.item(index)
        if "CAM" in workspace.id or "Simulation" in workspace.id:
            workspaces.append(
                {
                    "id": workspace.id,
                    "name": workspace.name,
                    "isActive": workspace.isActive,
                }
            )

    cam_product = product_by_type.get("CAMProductType")
    cam = adsk.cam.CAM.cast(cam_product) if cam_product else None
    simulation_product = product_by_type.get("SimStudiesProductType")
    simulations = adsk.sim.Simulations.cast(simulation_product) if simulation_product else None

    print(
        json.dumps(
            {
                "document": document.name,
                "isModified": document.isModified,
                "activeProduct": app.activeProduct.objectType if app.activeProduct else None,
                "supportedProductTypes": product_types,
                "products": product_rows,
                "cam": {
                    "cast": cam is not None,
                    "setupCount": cam.setups.count if cam else None,
                    "manufacturingModelCount": cam.manufacturingModels.count if cam else None,
                    "compatibleSetupTypes": [
                        "MillingOperation",
                        "TurningOperation",
                        "JetOperation",
                        "AdditiveOperation",
                    ],
                },
                "simulation": {
                    "cast": simulations is not None,
                    "studyCount": simulations.studies.count if simulations else None,
                    "simulationModelCount": (
                        simulations.simulationModels.count if simulations else None
                    ),
                },
                "workspaces": workspaces,
            },
            sort_keys=True,
        )
    )
