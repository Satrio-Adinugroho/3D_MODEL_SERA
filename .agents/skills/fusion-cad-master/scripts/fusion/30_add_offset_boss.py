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
        raise RuntimeError("Build FCM_EX_Base before adding the boss")

    existing = root.features.extrudeFeatures.itemByName("FCM_EX_Boss")
    if existing:
        print(json.dumps({"alreadyBuilt": True, "feature": existing.name}, sort_keys=True))
        return

    plane_input = root.constructionPlanes.createInput()
    if not plane_input.setByOffset(
        root.xYConstructionPlane, adsk.core.ValueInput.createByString("FCM_thickness")
    ):
        raise RuntimeError("Failed to define the boss offset plane")
    plane = root.constructionPlanes.add(plane_input)
    if not plane:
        raise RuntimeError("Failed to create the boss offset plane")
    plane.name = "FCM_PL_Base_Top"

    sketch = root.sketches.add(plane)
    sketch.name = "FCM_SK_Boss_Ring"
    outer = sketch.sketchCurves.sketchCircles.addByCenterRadius(
        adsk.core.Point3D.create(0, 0, 0), 1.2
    )
    inner = sketch.sketchCurves.sketchCircles.addByCenterRadius(
        adsk.core.Point3D.create(0, 0, 0), 0.5
    )
    sketch.geometricConstraints.addCoincident(outer.centerSketchPoint, sketch.originPoint)
    sketch.geometricConstraints.addCoincident(inner.centerSketchPoint, sketch.originPoint)
    outer_dimension = sketch.sketchDimensions.addDiameterDimension(
        outer, adsk.core.Point3D.create(1.5, 0, 0)
    )
    inner_dimension = sketch.sketchDimensions.addDiameterDimension(
        inner, adsk.core.Point3D.create(0.8, 0, 0)
    )
    outer_dimension.parameter.expression = "FCM_boss_diameter"
    inner_dimension.parameter.expression = "FCM_center_hole_diameter"

    ring_profile = None
    profile_loop_counts = []
    for index in range(sketch.profiles.count):
        profile = sketch.profiles.item(index)
        loop_count = profile.profileLoops.count
        profile_loop_counts.append(loop_count)
        if loop_count == 2:
            ring_profile = profile
    if not ring_profile:
        raise RuntimeError(
            f"Could not identify the annular boss profile; loop counts={profile_loop_counts}"
        )

    feature = root.features.extrudeFeatures.addSimple(
        ring_profile,
        adsk.core.ValueInput.createByString("FCM_boss_height"),
        adsk.fusion.FeatureOperations.JoinFeatureOperation,
    )
    if not feature:
        raise RuntimeError("Failed to join the boss ring to the base")
    feature.name = "FCM_EX_Boss"

    body = root.bRepBodies.itemByName("FCM_BD_Coupon")
    if not body:
        raise RuntimeError("The named coupon body disappeared after the boss join")
    box = body.boundingBox
    print(
        json.dumps(
            {
                "alreadyBuilt": False,
                "plane": plane.name,
                "sketch": sketch.name,
                "fullyConstrained": sketch.isFullyConstrained,
                "profileLoopCounts": profile_loop_counts,
                "feature": feature.name,
                "bodyCount": root.bRepBodies.count,
                "volumeCm3": body.volume,
                "maxZCm": box.maxPoint.z,
            },
            sort_keys=True,
        )
    )
