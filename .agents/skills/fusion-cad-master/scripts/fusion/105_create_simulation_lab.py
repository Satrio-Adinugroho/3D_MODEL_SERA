import json

import adsk.core
import adsk.fusion


GROUP = "fusion-cad-master"
KEY = "simulation-lab-version"


def add_parameter(design, name, expression, units, comment):
    parameter = design.userParameters.itemByName(name)
    if parameter:
        if parameter.expression != expression:
            raise RuntimeError(
                f"Parameter {name} is {parameter.expression!r}, expected {expression!r}"
            )
        return parameter
    return design.userParameters.add(
        name, adsk.core.ValueInput.createByString(expression), units, comment
    )


def find_open_lab(app):
    for index in range(app.documents.count):
        document = app.documents.item(index)
        if document.products.count == 0:
            continue
        product = document.products.item(0)
        design = adsk.fusion.Design.cast(product)
        if design and design.rootComponent.attributes.itemByName(GROUP, KEY):
            return document, design
    return None, None


def run(_context: str):
    app = adsk.core.Application.get()
    if not app:
        raise RuntimeError("Fusion application is unavailable")

    existing_document, existing_design = find_open_lab(app)
    if existing_document:
        if not existing_document.activate():
            raise RuntimeError("Fusion refused to activate the simulation lab")
        body = existing_design.rootComponent.bRepBodies.itemByName("FCM_SIM_Beam")
        print(
            json.dumps(
                {
                    "alreadyBuilt": True,
                    "document": existing_document.name,
                    "bodyPresent": body is not None,
                },
                sort_keys=True,
            )
        )
        return

    document = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    if not document:
        raise RuntimeError("Failed to create the simulation lab document")
    design = adsk.fusion.Design.cast(app.activeProduct)
    if not design:
        raise RuntimeError("New document did not expose a Fusion design")
    root = design.rootComponent
    root.partNumber = "FCM-SIM-LAB"
    root.attributes.add(GROUP, KEY, "1")

    add_parameter(design, "FCM_sim_length", "120 mm", "mm", "Beam span")
    add_parameter(design, "FCM_sim_width", "20 mm", "mm", "Beam width")
    add_parameter(design, "FCM_sim_thickness", "10 mm", "mm", "Beam thickness")

    sketch = root.sketches.add(root.xYConstructionPlane)
    sketch.name = "FCM_SIM_SK_Beam"
    lines = sketch.sketchCurves.sketchLines.addTwoPointRectangle(
        adsk.core.Point3D.create(0, 0, 0),
        adsk.core.Point3D.create(12, 2, 0),
    )
    sketch.geometricConstraints.addCoincident(
        lines.item(0).startSketchPoint, sketch.originPoint
    )
    sketch.geometricConstraints.addHorizontal(lines.item(0))
    sketch.geometricConstraints.addVertical(lines.item(1))
    sketch.geometricConstraints.addHorizontal(lines.item(2))
    sketch.geometricConstraints.addVertical(lines.item(3))
    length_dimension = sketch.sketchDimensions.addDistanceDimension(
        lines.item(0).startSketchPoint,
        lines.item(0).endSketchPoint,
        adsk.fusion.DimensionOrientations.HorizontalDimensionOrientation,
        adsk.core.Point3D.create(6, -1, 0),
    )
    length_dimension.parameter.expression = "FCM_sim_length"
    width_dimension = sketch.sketchDimensions.addDistanceDimension(
        lines.item(1).startSketchPoint,
        lines.item(1).endSketchPoint,
        adsk.fusion.DimensionOrientations.VerticalDimensionOrientation,
        adsk.core.Point3D.create(13, 1, 0),
    )
    width_dimension.parameter.expression = "FCM_sim_width"
    if sketch.profiles.count != 1:
        raise RuntimeError(f"Expected one beam profile, found {sketch.profiles.count}")

    feature = root.features.extrudeFeatures.addSimple(
        sketch.profiles.item(0),
        adsk.core.ValueInput.createByString("FCM_sim_thickness"),
        adsk.fusion.FeatureOperations.NewBodyFeatureOperation,
    )
    if not feature or feature.bodies.count != 1:
        raise RuntimeError("Failed to extrude the simulation beam")
    feature.name = "FCM_SIM_EX_Beam"
    body = feature.bodies.item(0)
    body.name = "FCM_SIM_Beam"

    material_library = app.materialLibraries.itemByName("Fusion Material Library")
    if not material_library:
        raise RuntimeError("Fusion Material Library is unavailable")
    material = material_library.materials.itemByName("Aluminum 6061")
    if not material:
        raise RuntimeError("Aluminum 6061 is unavailable")
    body.material = material

    if not design.computeAll():
        raise RuntimeError("Simulation lab failed to recompute")
    physical = body.getPhysicalProperties(
        adsk.fusion.CalculationAccuracy.VeryHighCalculationAccuracy
    )
    box = body.boundingBox
    print(
        json.dumps(
            {
                "alreadyBuilt": False,
                "document": document.name,
                "rootPartNumber": root.partNumber,
                "sketchFullyConstrained": sketch.isFullyConstrained,
                "material": body.material.name,
                "accuracy": physical.accuracy,
                "densityKgPerCm3": physical.density,
                "massKg": physical.mass,
                "volumeCm3": physical.volume,
                "boundingBoxCm": {
                    "min": [box.minPoint.x, box.minPoint.y, box.minPoint.z],
                    "max": [box.maxPoint.x, box.maxPoint.y, box.maxPoint.z],
                },
            },
            sort_keys=True,
        )
    )
