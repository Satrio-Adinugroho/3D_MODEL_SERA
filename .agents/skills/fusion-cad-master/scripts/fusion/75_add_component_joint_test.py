import json

import adsk.core
import adsk.fusion


def find_occurrence(root, component_name):
    for occurrence in root.occurrences:
        if occurrence.component.name == component_name:
            return occurrence
    return None


def add_cylinder_component(root, component_name, x_cm, diameter_cm, height_cm):
    transform = adsk.core.Matrix3D.create()
    transform.translation = adsk.core.Vector3D.create(x_cm, 0, 0)
    occurrence = root.occurrences.addNewComponent(transform)
    if not occurrence:
        raise RuntimeError(f"Failed to create occurrence for {component_name}")
    component = occurrence.component
    component.name = component_name
    component.partNumber = component_name.replace("FCM_COMP_", "FCM-").upper()

    sketch = component.sketches.add(component.xYConstructionPlane)
    sketch.name = f"FCM_SK_{component_name.removeprefix('FCM_COMP_')}_Profile"
    circle = sketch.sketchCurves.sketchCircles.addByCenterRadius(
        adsk.core.Point3D.create(0, 0, 0), diameter_cm / 2
    )
    sketch.geometricConstraints.addCoincident(circle.centerSketchPoint, sketch.originPoint)
    diameter = sketch.sketchDimensions.addDiameterDimension(
        circle, adsk.core.Point3D.create(diameter_cm, 0, 0)
    )
    diameter.parameter.expression = f"{diameter_cm * 10:g} mm"
    feature = component.features.extrudeFeatures.addSimple(
        sketch.profiles.item(0),
        adsk.core.ValueInput.createByString(f"{height_cm * 10:g} mm"),
        adsk.fusion.FeatureOperations.NewBodyFeatureOperation,
    )
    if not feature:
        raise RuntimeError(f"Failed to create body for {component_name}")
    feature.name = f"FCM_EX_{component_name.removeprefix('FCM_COMP_')}"
    feature.bodies.item(0).name = f"FCM_BD_{component_name.removeprefix('FCM_COMP_')}"
    return occurrence, sketch, feature


def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct) if app else None
    if not design:
        raise RuntimeError("The active product is not a Fusion design")
    root = design.rootComponent
    if not root.attributes.itemByName("fusion-cad-master", "lab-version"):
        raise RuntimeError("Refusing to build outside the marked lab document")

    pin = find_occurrence(root, "FCM_COMP_Pin")
    sleeve = find_occurrence(root, "FCM_COMP_Sleeve")
    if pin or sleeve:
        if pin and sleeve:
            print(
                json.dumps(
                    {
                        "alreadyBuilt": True,
                        "occurrences": [pin.name, sleeve.name],
                        "asBuiltJointCount": root.asBuiltJoints.count,
                    },
                    sort_keys=True,
                )
            )
            return
        raise RuntimeError("Only one lab component exists; inspect partial state before retrying")

    pin, pin_sketch, pin_feature = add_cylinder_component(
        root, "FCM_COMP_Pin", 8.0, 1.0, 2.0
    )
    sleeve, sleeve_sketch, sleeve_feature = add_cylinder_component(
        root, "FCM_COMP_Sleeve", 10.0, 1.6, 1.2
    )
    pin.isGrounded = True

    joint_input = root.asBuiltJoints.createInput(pin, sleeve, None)
    if not joint_input:
        raise RuntimeError("Failed to create rigid as-built joint input")
    if not joint_input.setAsRigidJointMotion():
        raise RuntimeError("Failed to set rigid as-built joint motion")
    joint = root.asBuiltJoints.add(joint_input)
    if not joint:
        raise RuntimeError("Failed to create the rigid as-built joint")
    joint.name = "FCM_JNT_Pin_To_Sleeve"

    print(
        json.dumps(
            {
                "alreadyBuilt": False,
                "occurrences": [pin.name, sleeve.name],
                "components": [pin.component.name, sleeve.component.name],
                "fullyConstrainedSketches": [
                    pin_sketch.isFullyConstrained,
                    sleeve_sketch.isFullyConstrained,
                ],
                "features": [pin_feature.name, sleeve_feature.name],
                "pinGrounded": pin.isGrounded,
                "joint": joint.name,
                "jointType": joint.jointMotion.jointType,
                "allOccurrenceCount": root.allOccurrences.count,
            },
            sort_keys=True,
        )
    )
