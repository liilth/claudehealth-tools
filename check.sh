#!/bin/bash
# Swap check. Usage, from anywhere:
#   check.sh [--cues-changed 26,71] [--archived 114,119]
# Compares every .md in new/ with current/: complete files, unchanged cues, no lost exercise.
cd "$(dirname "$0")" || exit 2
python3 regen_check.py --old current --new new "$@"
