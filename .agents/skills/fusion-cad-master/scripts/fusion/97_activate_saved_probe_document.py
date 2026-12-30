import json

import adsk.core


def run(_context: str):
    app = adsk.core.Application.get()
    if not app:
        raise RuntimeError("Fusion application is unavailable")
    candidates = []
    for index in range(app.documents.count):
        document = app.documents.item(index)
        data_file = document.dataFile
        if data_file and not document.isModified and document != app.activeDocument:
            candidates.append(document)
    if len(candidates) != 1:
        raise RuntimeError(
            f"Expected exactly one inactive, saved, unmodified cleanup candidate; found {len(candidates)}"
        )
    document = candidates[0]
    if not document.activate():
        raise RuntimeError("Fusion refused to activate the saved probe document")
    print(json.dumps({"activated": True, "document": document.name}))
