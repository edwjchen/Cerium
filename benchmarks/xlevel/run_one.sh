#!/bin/bash
# Run one compiled xlevel program with cross-level keys off (0) or on (1): bash run_one.sh <name> <0|1>
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"
C="CeriumBuild_cu12.4_$(whoami)_$(basename "$ROOT")"
docker exec -w $HERE -e CERIUM_RUNTIME_NUM_ITERS=${CERIUM_RUNTIME_NUM_ITERS:-5} -e CERIUM_CROSS_LEVEL_KEYS=$2 -e PYTHONPATH=$ROOT/build/cerium/python -e LD_LIBRARY_PATH=$ROOT/build/cerium/runtime $C \
  "$ROOT/venv_cerium/bin/python" ${RUNNER:-xl_run.py} --name "$1" --json "$HERE/results.jsonl" --label "$1"
