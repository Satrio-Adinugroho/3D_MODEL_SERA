import json

import adsk.core
import adsk.sim


def public_names(value):
    return [name for name in dir(value) if not name.startswith("_")]


def selected_values(value, names):
    available = public_names(value)
    return {
        name: str(getattr(value, name))
        for name in names
        if name in available
    }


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
    if not simulations or simulations.studies.count == 0:
        raise RuntimeError("No simulation study is available")

    study = simulations.studies.item(0)
    load_case = study.loadCases.item(0)
    messages = []
    for message in study.precheckMessages:
        messages.append(
            {
                "pythonType": type(message).__name__,
                "publicNames": public_names(message),
                "values": selected_values(
                    message,
                    (
                        "objectType",
                        "code",
                        "id",
                        "message",
                        "description",
                        "severity",
                        "resolutions",
                    ),
                ),
            }
        )

    print(
        json.dumps(
            {
                "study": study.name,
                "loadCase": load_case.name,
                "loadCount": load_case.loads.count,
                "loadCollectionMethods": public_names(load_case.loads),
                "loadItemReadKnownBroken": True,
                "messages": messages,
            },
            sort_keys=True,
        )
    )
