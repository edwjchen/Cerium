#!/bin/bash
# Build the runtime + py3.10 bindings for the A100 pods (cu13.3 image, sm_80) into build-sm80/.
set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NAME="CeriumBuild_cu13.3_$(whoami)_$(basename "$REPO_ROOT")"
if ! docker inspect -f '{{.State.Running}}' "$NAME" 2>/dev/null | grep -q true; then
  docker rm "$NAME" >/dev/null 2>&1 || true
  docker run --user "$(id -u):$(id -g)" -v "$REPO_ROOT:$REPO_ROOT" --name "$NAME" --rm -d cerium/build-cu13.3:v1 tail -f /dev/null >/dev/null
fi
docker exec "$NAME" cmake -S "$REPO_ROOT" -B "$REPO_ROOT/build-sm80" -DCMAKE_BUILD_TYPE=Release \
  -DPython3_EXECUTABLE=/usr/bin/python3.10 -DPython3_LIBRARY=/usr/lib/python3.10 -DCMAKE_CUDA_ARCHITECTURES=80
docker exec "$NAME" cmake --build "$REPO_ROOT/build-sm80" --target all -j 12
