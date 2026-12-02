#!/usr/bin/env bash
# uso: ./make.sh specs/<id>.json   -> gera voz, quadros, áudio e os 2 vídeos finais em out/<id>/
set -e
SPEC="$1"
python3 engine/voice.py "$SPEC"
python3 engine/render.py "$SPEC" preview
python3 engine/render.py "$SPEC" render
python3 engine/audio.py "$SPEC"
