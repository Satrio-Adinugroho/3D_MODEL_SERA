import json

import adsk.core
import adsk.fusion


def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct) if app else None
    if not design:
        raise RuntimeError("The active product is not a Fusion design")
    marker = design.userParameters.itemByName("FCM_undo_marker")
    print(
        json.dumps(
            {
                "exists": bool(marker),
                "expression": marker.expression if marker else None,
                "parameterCount": design.userParameters.count,
            },
            sort_keys=True,
        )
    )
