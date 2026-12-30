import json

import adsk.core
import adsk.fusion
import adsk.sim


def run(_context: str):
    app = adsk.core.Application.get()
    if not app or not app.activeDocument:
        raise RuntimeError("Fusion application or active document is unavailable")
    design = None
    for index in range(app.activeDocument.products.count):
        product = app.activeDocument.products.item(index)
        if product.productType == "DesignProductType":
            design = adsk.fusion.Design.cast(product)
            break
    if not design:
        raise RuntimeError("The active document does not contain a Fusion design")
    if not design.rootComponent.attributes.itemByName(
        "fusion-cad-master", "simulation-lab-version"
    ):
        raise RuntimeError("The active design is not the marked simulation lab")

    workspace = app.userInterface.workspaces.itemById("SimulationEnvironment")
    if not workspace:
        raise RuntimeError("Simulation workspace is unavailable")
    if not workspace.isActive and not workspace.activate():
        raise RuntimeError("Fusion refused to activate the Simulation workspace")

    products = app.activeDocument.products
    product_rows = []
    simulation_product = None
    for index in range(products.count):
        product = products.item(index)
        product_rows.append(
            {"productType": product.productType, "objectType": product.objectType}
        )
        if product.productType == "SimStudiesProductType":
            simulation_product = product
    simulations = adsk.sim.Simulations.cast(simulation_product)
    print(
        json.dumps(
            {
                "workspace": workspace.name,
                "workspaceActive": workspace.isActive,
                "activeProduct": app.activeProduct.objectType if app.activeProduct else None,
                "products": product_rows,
                "simulationCast": simulations is not None,
                "studyCount": simulations.studies.count if simulations else None,
                "simulationModelCount": (
                    simulations.simulationModels.count if simulations else None
                ),
                "documentModified": app.activeDocument.isModified,
            },
            sort_keys=True,
        )
    )
