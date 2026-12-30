import json

import adsk.core
import adsk.fusion
import adsk.sim


STUDY_NAME = "FCM Static Cantilever"

# CONTROLLED HYBRID PROBE: on the tested Fusion build, createStudy opens the
# New Study dialog and blocks the MCP request. Run only when a person can
# observe and cancel/complete that dialog. It is not a headless recipe.


def run(_context: str):
    app = adsk.core.Application.get()
    if not app or not app.activeDocument:
        raise RuntimeError("Fusion application or active document is unavailable")
    design = None
    simulations = None
    for index in range(app.activeDocument.products.count):
        product = app.activeDocument.products.item(index)
        candidate_design = adsk.fusion.Design.cast(product)
        candidate_simulations = adsk.sim.Simulations.cast(product)
        if candidate_design and product.productType == "DesignProductType":
            design = candidate_design
        if candidate_simulations:
            simulations = candidate_simulations
    if not simulations:
        raise RuntimeError("The active document has no initialized Simulation product")
    if not design or not design.rootComponent.attributes.itemByName(
        "fusion-cad-master", "simulation-lab-version"
    ):
        raise RuntimeError("The active document is not the marked simulation lab")

    study = simulations.studies.item(0) if simulations.studies.count else None
    already_built = study is not None
    if not study:
        study = simulations.createStudy(
            STUDY_NAME, adsk.sim.StudyTypes.LinearStaticStressStudyType
        )
    if not study:
        raise RuntimeError("Fusion returned null while creating the static stress study")

    messages = study.precheckMessages
    print(
        json.dumps(
            {
                "alreadyBuilt": already_built,
                "study": study.name,
                "requestedStudyName": STUDY_NAME,
                "studyType": study.type,
                "isActive": study.isActive,
                "loadCaseCount": study.loadCases.count,
                "contactCount": study.contacts.count,
                "materialCount": study.materials.count,
                "precheckState": study.precheckState,
                "precheckMessageCount": len(messages),
                "precheckMessageObjectTypes": [
                    message.objectType for message in messages
                ],
                "studyCount": simulations.studies.count,
                "simulationModelCount": simulations.simulationModels.count,
                "documentModified": app.activeDocument.isModified,
            },
            sort_keys=True,
        )
    )
