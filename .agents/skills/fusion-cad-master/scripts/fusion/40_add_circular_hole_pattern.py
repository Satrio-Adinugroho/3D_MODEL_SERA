import json

import adsk.core
import adsk.fusion


def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct) if app else None
    if not design:
        raise RuntimeError("The active product is not a Fusion design")
    root = design.rootComponent
    if not root.attributes.itemByName("fusion-cad-master", "lab-version"):
        raise RuntimeError("Refusing to build outside the marked lab document")
    if not root.features.extrudeFeatures.itemByName("FCM_EX_Base"):
        raise RuntimeError("Build FCM_EX_Base before adding mounting holes")

    patterns = root.features.circularPatternFeatures
    existing = patterns.itemByName("FCM_PAT_Mount_Holes")
    if existing:
        print(json.dumps({"alreadyBuilt": True, "feature": existing.name}, sort_keys=True))
        return

    sketch = root.sketches.add(root.xYConstructionPlane)
    sketch.name = "FCM_SK_Mount_Hole_Seed"
    circle = sketch.sketchCurves.sketchCircles.addByCenterRadius(
        adsk.core.Point3D.create(2.0, 0, 0), 0.25
    )
    sketch.geometricConstraints.addHorizontalPoints(
        circle.centerSketchPoint, sketch.originPoint
    )
    location_dimension = sketch.sketchDimensions.addDistanceDimension(
        sketch.originPoint,
        circle.centerSketchPoint,
        adsk.fusion.DimensionOrientations.HorizontalDimensionOrientation,
        adsk.core.Point3D.create(1.0, -0.5, 0),
    )
    location_dimension.parameter.expression = "FCM_mount_radius"
    diameter_dimension = sketch.sketchDimensions.addDiameterDimension(
        circle, adsk.core.Point3D.create(2.5, 0.5, 0)
    )
    diameter_dimension.parameter.expression = "FCM_mount_hole_diameter"
    if sketch.profiles.count != 1:
        raise RuntimeError(f"Expected one mounting-hole profile, found {sketch.profiles.count}")

    seed = root.features.extrudeFeatures.addSimple(
        sketch.profiles.item(0),
        adsk.core.ValueInput.createByString("FCM_thickness + 0.1 mm"),
        adsk.fusion.FeatureOperations.CutFeatureOperation,
    )
    if not seed:
        raise RuntimeError("Failed to cut the mounting-hole seed")
    seed.name = "FCM_CUT_Mount_Hole_Seed"

    entities = adsk.core.ObjectCollection.create()
    entities.add(seed)
    pattern_input = patterns.createInput(entities, root.zConstructionAxis)
    if not pattern_input:
        raise RuntimeError("Failed to create circular pattern input")
    pattern_input.quantity = adsk.core.ValueInput.createByString("FCM_mount_hole_count")
    pattern_input.totalAngle = adsk.core.ValueInput.createByString("360 deg")
    pattern_input.isSymmetric = False
    pattern_input.patternComputeOption = adsk.fusion.PatternComputeOptions.AdjustPatternCompute
    pattern = patterns.add(pattern_input)
    if not pattern:
        raise RuntimeError("Failed to create the circular mounting-hole pattern")
    pattern.name = "FCM_PAT_Mount_Holes"

    body = root.bRepBodies.itemByName("FCM_BD_Coupon")
    if not body:
        raise RuntimeError("The coupon body is missing after circular pattern creation")
    print(
        json.dumps(
            {
                "alreadyBuilt": False,
                "sketch": sketch.name,
                "fullyConstrained": sketch.isFullyConstrained,
                "seed": seed.name,
                "pattern": pattern.name,
                "patternQuantityExpression": pattern.quantity.expression,
                "patternAngleExpression": pattern.totalAngle.expression,
                "bodyVolumeCm3": body.volume,
                "bodyFaceCount": body.faces.count,
                "timelineCount": design.timeline.count,
            },
            sort_keys=True,
        )
    )
