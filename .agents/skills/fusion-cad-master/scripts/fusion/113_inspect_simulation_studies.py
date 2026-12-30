import json

import adsk.core
import adsk.sim


def run(_context: str):
    app = adsk.core.Application.get()
    if not app or not app.activeDocument:
        raise RuntimeError("Fusion application or active document is unavailable")
    simulations = None
    for index in range(app.activeDocument.products.count):
        candidate = adsk.sim.Simulations.cast(app.activeDocument.products.item(index))
        if candidate:
            simulations = candidate
            break
    if not simulations:
        raise RuntimeError("The active document has no initialized Simulation product")

    studies = []
    for study_index in range(simulations.studies.count):
        study = simulations.studies.item(study_index)
        load_cases = []
        for case_index in range(study.loadCases.count):
            load_case = study.loadCases.item(case_index)
            load_cases.append(
                {
                    "name": load_case.name,
                    "isActive": load_case.isActive,
                    "constraintCount": load_case.constraints.count,
                    "loadCount": load_case.loads.count,
                    "constraintMethods": [
                        name for name in dir(load_case.constraints) if not name.startswith("_")
                    ],
                    "loadMethods": [
                        name for name in dir(load_case.loads) if not name.startswith("_")
                    ],
                }
            )
        messages = study.precheckMessages
        studies.append(
            {
                "name": study.name,
                "type": study.type,
                "isActive": study.isActive,
                "precheckState": study.precheckState,
                "precheckMessagesPythonType": type(messages).__name__,
                "precheckMessageCount": len(messages),
                "loadCases": load_cases,
            }
        )

    print(
        json.dumps(
            {
                "studyCount": simulations.studies.count,
                "simulationModelCount": simulations.simulationModels.count,
                "studies": studies,
            },
            sort_keys=True,
        )
    )
