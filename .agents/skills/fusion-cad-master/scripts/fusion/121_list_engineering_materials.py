import json

import adsk.core


def run(_context: str):
    app = adsk.core.Application.get()
    if not app:
        raise RuntimeError("Fusion application is unavailable")

    needles = ("aluminum", "steel", "abs", "pla", "titanium")
    libraries = []
    matches = []
    for library_index in range(app.materialLibraries.count):
        library = app.materialLibraries.item(library_index)
        libraries.append(
            {
                "name": library.name,
                "id": library.id,
                "isNative": library.isNative,
                "materialCount": library.materials.count,
            }
        )
        for material_index in range(library.materials.count):
            material = library.materials.item(material_index)
            if any(needle in material.name.lower() for needle in needles):
                matches.append(
                    {
                        "library": library.name,
                        "name": material.name,
                        "id": material.id,
                    }
                )

    print(
        json.dumps(
            {
                "libraries": libraries,
                "matchCount": len(matches),
                "matches": matches[:50],
                "truncated": len(matches) > 50,
            },
            sort_keys=True,
        )
    )
