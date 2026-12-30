import json

import adsk.core
import adsk.fusion


def find_occurrence(root, component_name):
    for occurrence in root.occurrences:
        if occurrence.component.name == component_name:
            return occurrence
    return None


def analyze(design, entities):
    interference_input = design.createInterferenceInput(entities)
    if not interference_input:
        raise RuntimeError("Failed to create interference input")
    results = design.analyzeInterference(interference_input)
    if results is None:
        raise RuntimeError("Fusion returned null interference results")
    volumes = []
    for index in range(results.count):
        result = results.item(index)
        volumes.append(result.interferenceBody.volume)
    return {"count": results.count, "volumesCm3": volumes}


def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct) if app else None
    if not design:
        raise RuntimeError("The active product is not a Fusion design")
    root = design.rootComponent
    if not root.attributes.itemByName("fusion-cad-master", "lab-version"):
        raise RuntimeError("Refusing to probe outside the marked lab document")
    pin = find_occurrence(root, "FCM_COMP_Pin")
    if not pin:
        raise RuntimeError("Create FCM_COMP_Pin before running interference probes")

    baseline_entities = adsk.core.ObjectCollection.create()
    body = root.bRepBodies.itemByName("FCM_BD_Coupon")
    if body:
        baseline_entities.add(body)
    for occurrence in root.occurrences:
        baseline_entities.add(occurrence)
    baseline = analyze(design, baseline_entities)

    original_count = root.occurrences.count
    duplicate = root.occurrences.addExistingComponent(pin.component, pin.transform)
    if not duplicate:
        raise RuntimeError("Failed to create overlapping pin occurrence")
    overlap_entities = adsk.core.ObjectCollection.create()
    overlap_entities.add(pin)
    overlap_entities.add(duplicate)
    overlap = analyze(design, overlap_entities)
    if overlap["count"] < 1:
        raise RuntimeError("Overlapping identical occurrences produced no interference result")
    if not duplicate.deleteMe():
        raise RuntimeError("Failed to remove the temporary overlapping occurrence")
    if root.occurrences.count != original_count:
        raise RuntimeError("Temporary interference occurrence cleanup did not restore the count")

    print(
        json.dumps(
            {
                "baseline": baseline,
                "intentionalOverlap": overlap,
                "temporaryOccurrenceRemoved": True,
                "occurrenceCount": root.occurrences.count,
            },
            sort_keys=True,
        )
    )
