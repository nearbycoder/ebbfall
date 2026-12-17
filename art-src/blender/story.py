"""The EBBFALL story stills and key art: staged, lit and shot in Blender, printed by story_film.py.

    blender -b --python-exit-code 1 --python art-src/blender/story_lib.py -- all          once: the model store (about 2 GB in .work/film/lib)
    blender -b --python-exit-code 1 --python art-src/blender/story_sets.py -- all         once: the bays of the Gates and the harbour houses (--force after a change)
    blender -b --python-exit-code 1 --python art-src/blender/story_people.py -- all       once: the dressed cast
    .work/film/venv/bin/python art-src/blender/story_paint.py chart | seaglass            painted sheets (made on demand)
    blender -b --python-exit-code 1 --python art-src/blender/story.py -- <panel>... | all [--draft] [--scale 0.5] [--spp 96] [--detail 1]
    .work/film/venv/bin/python art-src/blender/story_film.py finish <panel>...            print again from the same plates, seconds

Plates are shot at 3840 x 2160 into .work/film/raw, stills land in .work/film/out; story_film.py ship <panel>... copies the approved ones into the game.
The shipped set was shot with --spp 64, about a minute a panel. Try a light with SUN=azimuth,elevation TAG=_x in the environment. The venv needs numpy, numba, scipy, pillow and OpenEXR."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import story_kit as S
for m in ('story_act1', 'story_act2', 'story_act3'):
    if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), m + '.py')): __import__(m)
a = S.K.args(); v = lambda n, d: type(d)(a[a.index(n) + 1]) if n in a else d
if '--draft' in a: S.OPT.update(scale=.25, samples=24, detail=.5)
S.OPT['scale'] = v('--scale', S.OPT['scale']); S.OPT['samples'] = v('--spp', S.OPT['samples']); S.OPT['detail'] = v('--detail', S.OPT['detail'])
for i in [x for x in a if x in S.PANELS] or (list(S.PANELS) if 'all' in a else []): S.PANELS[i](); S.shoot()
