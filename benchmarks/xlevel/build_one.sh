#!/bin/bash
# Compile + build one xlevel program in the cu12.4 container: bash build_one.sh <name> [xl_compile args]
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"
C="CeriumBuild_cu12.4_$(whoami)_$(basename "$ROOT")"; N=$1; shift
EXE="docker exec -w $HERE -e CERIUM_HORIZONTAL_FUSION=0 -e CERIUM_KS_DNUM_LOC=${CERIUM_KS_DNUM_LOC:-} -e CERIUM_KS_DNUM_TABLE=${CERIUM_KS_DNUM_TABLE:-} -e PYTHONPATH=$ROOT/build/cerium/python -e LD_LIBRARY_PATH=$ROOT/build/cerium/runtime $C"
rm -rf "$HERE/outputs/$N" "$HERE/outputs/compiled/$N"
$EXE "$ROOT/venv_cerium/bin/python" ${COMPILER:-xl_compile.py} --name "$N" "$@"
$EXE make all -j 10 FNAME="$N" DIRNAME=outputs CUDA_ARCHITECTURES=${ARCH:-86} CXX=g++ > "$HERE/outputs/$N.make.log" 2>&1
mkdir -p "$HERE/outputs/compiled/$N"; cp -r "$HERE/outputs/$N/output/"* "$HERE/outputs/$N/xl.json" "$HERE/outputs/compiled/$N/"
