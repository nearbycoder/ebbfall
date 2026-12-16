#!/bin/zsh
# Build the story panels from source: stage and render in Blender, then print through press.py.
#   art-src/print/story/make.sh                  all twenty panels at full size into the game
#   art-src/print/story/make.sh gates tide       some of them
#   SCALE=33 OUT=/tmp/proofs art-src/print/story/make.sh gates      quick proofs somewhere else
# Needs Blender 5.x on the PATH (or $BLENDER) and Python 3.10+ with numpy, scipy, pillow and OpenEXR
# ($STORY_PY; otherwise a private environment is created in .work/story/venv).
set -e
ROOT=${0:A:h:h:h:h}; cd $ROOT
BLENDER=${BLENDER:-blender}; SCALE=${SCALE:-100}; OUT=${OUT:-game/Assets/Ebbfall/Resources/Art/Story}; PY=${STORY_PY:-.work/story/venv/bin/python}
if [[ ! -x $PY ]]; then
  python3 -m venv .work/story/venv; .work/story/venv/bin/pip -q install numpy scipy pillow OpenEXR; PY=.work/story/venv/bin/python
fi
ids=($@); [[ ${#ids} -eq 0 ]] && ids=(all)
$BLENDER -b --python-exit-code 1 --python art-src/blender/story.py -- $ids --scale $SCALE
$PY art-src/print/story/press.py $ids --out $OUT
