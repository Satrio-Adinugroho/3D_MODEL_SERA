import json

import adsk.core
import adsk.fusion


LAB_GROUP = "fusion-cad-master"


def ensure_parameter(design, name, expression, units, comment):
    existing = design.userParameters.itemByName(name)
    if existing:
        if existing.expression != expression:
            raise RuntimeError(
                f"Lab parameter {name} exists with {existing.expression!r}, expected {expression!r}"
            )
        return existing, False
    parameter = design.userParameters.add(
        name, adsk.core.ValueInput.createByString(expression), units, comment
    )
    if not parameter:
        raise RuntimeError(f"Failed to create parameter {name}")
    return parameter, True


def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct) if app else None
    if not design:
        raise RuntimeError("The active product is not a Fusion design")
    root = design.rootComponent
    marker = root.attributes.itemByName(LAB_GROUP, "lab-version")
    if not marker:
        raise RuntimeError("Refusing to build outside a marked fusion-cad-master lab document")

    extrudes = root.features.extrudeFeatures
    existing = extrudes.itemByName("FCM_EX_Base")
    if existing:
        print(json.dumps({"alreadyBuilt": True, "feature": existing.name}, sort_keys=True))
        return

    specs = (
        ("FCM_outer_diameter", "60 mm", "mm", "Overall coupon diameter"),
        ("FCM_thickness", "8 mm", "mm", "Base thickness"),
        ("FCM_center_hole_diameter", "10 mm", "mm", "Center through-hole diameter"),
        ("FCM_boss_diameter", "24 mm", "mm", "Boss outer diameter"),
        ("FCM_boss_height", "8 mm", "mm", "Boss height above base"),
        ("FCM_mount_radius", "20 mm", "mm", "Mount-hole pitch radius"),
        ("FCM_mount_hole_diameter", "5 mm", "mm", "Mount-hole diameter"),
        ("FCM_mount_hole_count", "4", "", "Mount-hole circular pattern quantity"),
        ("FCM_edge_radius", "1.5 mm", "mm", "Base edge fillet radius"),
    )
    created_parameters = []
    for spec in specs:
        parameter, created = ensure_parameter(design, *spec)
        if created:
            created_parameters.append(parameter.name)

    base_sketch = root.sketches.add(root.xYConstructionPlane)
    base_sketch.name = "FCM_SK_Base_Profile"
    outer_circle = base_sketch.sketchCurves.sketchCircles.addByCenterRadius(
        adsk.core.Point3D.create(0, 0, 0), 3.0
    )
    base_sketch.geometricConstraints.addCoincident(
        outer_circle.centerSketchPoint, base_sketch.originPoint
    )
    diameter_dimension = base_sketch.sketchDimensions.addDiameterDimension(
        outer_circle, adsk.core.Point3D.create(3.5, 0, 0)
    )
    diameter_dimension.parameter.expression = "FCM_outer_diameter"
    if base_sketch.profiles.count != 1:
        raise RuntimeError(f"Expected one base profile, found {base_sketch.profiles.count}")

    base_feature = extrudes.addSimple(
        base_sketch.profiles.item(0),
        adsk.core.ValueInput.createByString("FCM_thickness"),
        adsk.fusion.FeatureOperations.NewBodyFeatureOperation,
    )
    if not base_feature:
        raise RuntimeError("Failed to extrude the coupon base")
    base_feature.name = "FCM_EX_Base"
    if base_feature.bodies.count != 1:
        raise RuntimeError(f"Expected one base body, found {base_feature.bodies.count}")
    body = base_feature.bodies.item(0)
    body.name = "FCM_BD_Coupon"

    hole_sketch = root.sketches.add(root.xYConstructionPlane)
    hole_sketch.name = "FCM_SK_Center_Hole"
    hole_circle = hole_sketch.sketchCurves.sketchCircles.addByCenterRadius(
        adsk.core.Point3D.create(0, 0, 0), 0.5
    )
    hole_sketch.geometricConstraints.addCoincident(
        hole_circle.centerSketchPoint, hole_sketch.originPoint
    )
    hole_dimension = hole_sketch.sketchDimensions.addDiameterDimension(
        hole_circle, adsk.core.Point3D.create(0.8, 0, 0)
    )
    hole_dimension.parameter.expression = "FCM_center_hole_diameter"
    if hole_sketch.profiles.count != 1:
        raise RuntimeError(f"Expected one hole profile, found {hole_sketch.profiles.count}")

    hole_feature = extrudes.addSimple(
        hole_sketch.profiles.item(0),
        adsk.core.ValueInput.createByString("FCM_thickness + 0.1 mm"),
        adsk.fusion.FeatureOperations.CutFeatureOperation,
    )
    if not hole_feature:
        raise RuntimeError("Failed to cut the center hole")
    hole_feature.name = "FCM_CUT_Center_Hole"

    box = body.boundingBox
    print(
        json.dumps(
            {
                "alreadyBuilt": False,
                "createdParameters": created_parameters,
                "features": [base_feature.name, hole_feature.name],
                "sketches": [base_sketch.name, hole_sketch.name],
                "sketchFullyConstrained": {
                    base_sketch.name: base_sketch.isFullyConstrained,
                    hole_sketch.name: hole_sketch.isFullyConstrained,
                },
                "body": body.name,
                "volumeCm3": body.volume,
                "boundingBoxCm": {
                    "min": [box.minPoint.x, box.minPoint.y, box.minPoint.z],
                    "max": [box.maxPoint.x, box.maxPoint.y, box.maxPoint.z],
                },
                "timelineCount": design.timeline.count,
            },
            sort_keys=True,
        )
    )
