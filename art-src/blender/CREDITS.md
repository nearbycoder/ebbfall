# Third-party source material

Everything in this folder was made for EBBFALL unless it is listed here.

## Human base meshes (CC0)

- Package: Human Base Meshes bundle, version 1.4.1, Blender Studio
- Page: https://www.blender.org/download/demo-files/ (Asset Bundles, Human Base Meshes)
- Licence: CC0 1.0 (public domain dedication), no attribution required; credited here out of courtesy
- Authors named in the bundle: Dan Ulrich (realistic heads and bodies), Julien Kaspar, Paul Kotelevets
- What we keep: `portraits_src.blend`, cut from the bundle by `portraits_source.py`: one head topology with the male and
  female shapes, one torso, one hand, the eye shell and iris
- Used by: `portraits.py` and its helpers `portraits_*.py`, for the nine crew portraits, and by the `story*.py` scenes for the people in them

The faces are sculpted from that mean head by code (`portraits_people.py`). They are invented people: no photograph
or likeness of a real person was used as a reference. Skin, hair, cloth, props and insignia are procedural and original.

## Fonts on the hanging forms

The forms in the dispatch portrait are typeset by `portraits_forms.py` with the game's own fonts (see
`game/Assets/Ebbfall/Resources/UI/Fonts`), under the licences that ship with them.
