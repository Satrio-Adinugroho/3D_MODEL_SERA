import json
import math

import adsk.core
import adsk.fusion


GROUP = "fusion-cad-master"
KEY = "advanced-lab-version"


def find_open_lab(app):
    for index in range(app.documents.count):
        document = app.documents.item(index)
        if document.products.count == 0:
            continue
        design = adsk.fusion.Design.cast(document.products.item(0))
        if design and design.rootComponent.attributes.itemByName(GROUP, KEY):
            return document, design
    return None, None


def new_component(root, name, x_cm, y_cm):
    transform = adsk.core.Matrix3D.create()
    transform.translation = adsk.core.Vector3D.create(x_cm, y_cm, 0)
    occurrence = root.occurrences.addNewComponent(transform)
    if not occurrence:
        raise RuntimeError(f"Failed to create occurrence {name}")
    occurrence.component.name = name
    occurrence.component.partNumber = name
    return occurrence.component


def build_revolve(component):
    sketch = component.sketches.add(component.xZConstructionPlane)
    sketch.name = "FCM_ADV_SK_Revolve"
    lines = sketch.sketchCurves.sketchLines.addTwoPointRectangle(
        adsk.core.Point3D.create(2, -1, 0),
        adsk.core.Point3D.create(3, 1, 0),
    )
    sketch.geometricConstraints.addHorizontal(lines.item(0))
    sketch.geometricConstraints.addVertical(lines.item(1))
    sketch.geometricConstraints.addHorizontal(lines.item(2))
    sketch.geometricConstraints.addVertical(lines.item(3))
    if sketch.profiles.count != 1:
        raise RuntimeError("Revolve sketch did not produce one profile")
    features = component.features.revolveFeatures
    feature_input = features.createInput(
        sketch.profiles.item(0),
        component.zConstructionAxis,
        adsk.fusion.FeatureOperations.NewBodyFeatureOperation,
    )
    if not feature_input.setAngleExtent(
        False, adsk.core.ValueInput.createByString("360 deg")
    ):
        raise RuntimeError("Failed to set the full revolve extent")
    feature = features.add(feature_input)
    if not feature or feature.bodies.count != 1:
        raise RuntimeError("Failed to create revolve body")
    feature.name = "FCM_ADV_REV_Ring"
    feature.bodies.item(0).name = "FCM_ADV_BD_Revolve"
    return feature, sketch


def build_loft(component):
    start_sketch = component.sketches.add(component.xYConstructionPlane)
    start_sketch.name = "FCM_ADV_SK_Loft_Start"
    start_circle = start_sketch.sketchCurves.sketchCircles.addByCenterRadius(
        adsk.core.Point3D.create(0, 0, 0), 1.5
    )
    start_sketch.geometricConstraints.addCoincident(
        start_circle.centerSketchPoint, start_sketch.originPoint
    )

    plane_input = component.constructionPlanes.createInput()
    plane_input.setByOffset(
        component.xYConstructionPlane, adsk.core.ValueInput.createByString("40 mm")
    )
    end_plane = component.constructionPlanes.add(plane_input)
    end_plane.name = "FCM_ADV_PL_Loft_End"
    end_sketch = component.sketches.add(end_plane)
    end_sketch.name = "FCM_ADV_SK_Loft_End"
    end_circle = end_sketch.sketchCurves.sketchCircles.addByCenterRadius(
        adsk.core.Point3D.create(0.5, 0, 0), 0.7
    )

    feature_input = component.features.loftFeatures.createInput(
        adsk.fusion.FeatureOperations.NewBodyFeatureOperation
    )
    feature_input.loftSections.add(start_sketch.profiles.item(0))
    feature_input.loftSections.add(end_sketch.profiles.item(0))
    feature = component.features.loftFeatures.add(feature_input)
    if not feature or feature.bodies.count != 1:
        raise RuntimeError("Failed to create loft body")
    feature.name = "FCM_ADV_LOFT_Transition"
    feature.bodies.item(0).name = "FCM_ADV_BD_Loft"
    return feature, (start_sketch, end_sketch)


def build_sweep(component):
    profile_sketch = component.sketches.add(component.yZConstructionPlane)
    profile_sketch.name = "FCM_ADV_SK_Sweep_Profile"
    profile_circle = profile_sketch.sketchCurves.sketchCircles.addByCenterRadius(
        adsk.core.Point3D.create(0, 0, 0), 0.5
    )
    profile_sketch.geometricConstraints.addCoincident(
        profile_circle.centerSketchPoint, profile_sketch.originPoint
    )

    path_sketch = component.sketches.add(component.xZConstructionPlane)
    path_sketch.name = "FCM_ADV_SK_Sweep_Path"
    path_lines = path_sketch.sketchCurves.sketchLines
    first = path_lines.addByTwoPoints(
        adsk.core.Point3D.create(0, 0, 0), adsk.core.Point3D.create(4, 0, 0)
    )
    arc = path_sketch.sketchCurves.sketchArcs.addByCenterStartSweep(
        adsk.core.Point3D.create(4, 2, 0),
        adsk.core.Point3D.create(4, 0, 0),
        math.pi / 2,
    )
    curves = adsk.core.ObjectCollection.create()
    curves.add(first)
    curves.add(arc)
    path = component.features.createPath(curves, False)
    feature_input = component.features.sweepFeatures.createInput(
        profile_sketch.profiles.item(0),
        path,
        adsk.fusion.FeatureOperations.NewBodyFeatureOperation,
    )
    feature = component.features.sweepFeatures.add(feature_input)
    if not feature or feature.bodies.count != 1:
        raise RuntimeError("Failed to create sweep body")
    feature.name = "FCM_ADV_SWEEP_Elbow"
    feature.bodies.item(0).name = "FCM_ADV_BD_Sweep"
    return feature, (profile_sketch, path_sketch)


def feature_summary(feature):
    body = feature.bodies.item(0)
    box = body.boundingBox
    return {
        "name": feature.name,
        "objectType": feature.objectType,
        "healthState": feature.healthState,
        "healthMessage": feature.errorOrWarningMessage,
        "body": body.name,
        "volumeCm3": body.volume,
        "faceCount": body.faces.count,
        "boundingBoxCm": {
            "min": [box.minPoint.x, box.minPoint.y, box.minPoint.z],
            "max": [box.maxPoint.x, box.maxPoint.y, box.maxPoint.z],
        },
    }


def run(_context: str):
    app = adsk.core.Application.get()
    if not app:
        raise RuntimeError("Fusion application is unavailable")
    existing_document, existing_design = find_open_lab(app)
    if existing_document:
        if not existing_document.activate():
            raise RuntimeError("Fusion refused to activate the advanced feature lab")
        root = existing_design.rootComponent
        expected_names = {"FCM_ADV_Revolve", "FCM_ADV_Loft", "FCM_ADV_Sweep"}
        actual_names = {
            root.occurrences.item(index).component.name
            for index in range(root.occurrences.count)
        }
        if actual_names == expected_names:
            print(
                json.dumps(
                    {
                        "alreadyBuilt": True,
                        "document": existing_document.name,
                        "occurrenceCount": root.occurrences.count,
                    },
                    sort_keys=True,
                )
            )
            return
        for index in range(root.occurrences.count - 1, -1, -1):
            if not root.occurrences.item(index).deleteMe():
                raise RuntimeError("Failed to remove a partial advanced-lab occurrence")
        document = existing_document
        design = existing_design
    else:
        document = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)
        if not design:
            raise RuntimeError("New document did not expose a Fusion design")
        root = design.rootComponent
        root.partNumber = "FCM-ADV-LAB"
        root.attributes.add(GROUP, KEY, "1")

    revolve_component = new_component(root, "FCM_ADV_Revolve", 0, 0)
    loft_component = new_component(root, "FCM_ADV_Loft", 8, 0)
    sweep_component = new_component(root, "FCM_ADV_Sweep", 0, 8)
    revolve_feature, revolve_sketch = build_revolve(revolve_component)
    loft_feature, loft_sketches = build_loft(loft_component)
    sweep_feature, sweep_sketches = build_sweep(sweep_component)

    if not design.computeAll():
        raise RuntimeError("Advanced feature lab failed to recompute")
    features = [revolve_feature, loft_feature, sweep_feature]
    unhealthy = [feature.name for feature in features if feature.healthState != 0]
    print(
        json.dumps(
            {
                "alreadyBuilt": False,
                "document": document.name,
                "rootPartNumber": root.partNumber,
                "occurrenceCount": root.occurrences.count,
                "features": [feature_summary(feature) for feature in features],
                "sketchConstraintState": {
                    revolve_sketch.name: revolve_sketch.isFullyConstrained,
                    loft_sketches[0].name: loft_sketches[0].isFullyConstrained,
                    loft_sketches[1].name: loft_sketches[1].isFullyConstrained,
                    sweep_sketches[0].name: sweep_sketches[0].isFullyConstrained,
                    sweep_sketches[1].name: sweep_sketches[1].isFullyConstrained,
                },
                "unhealthy": unhealthy,
            },
            sort_keys=True,
        )
    )
