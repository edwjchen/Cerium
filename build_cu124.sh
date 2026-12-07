#!/bin/bash
# Build Cerium in the cu12.4 image (toast's driver 550 supports CUDA <= 12.4), sm_86 only.
set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
IMAGE=cerium/build-cu12.4:v1
NAME="CeriumBuild_cu12.4_$(whoami)_$(basename "$REPO_ROOT")"
ARCH="${1:-86}"
if ! docker inspect -f '{{.State.Running}}' "$NAME" 2>/dev/null | grep -q true; then
  docker rm "$NAME" >/dev/null 2>&1 || true
  docker run --user "$(id -u):$(id -g)" -v "$REPO_ROOT:$REPO_ROOT" --gpus all \
    --name "$NAME" --rm -d "$IMAGE" tail -f /dev/null >/dev/null
fi
docker exec "$NAME" cmake -S "$REPO_ROOT" -B "$REPO_ROOT/build" -DCMAKE_BUILD_TYPE=Release \
  -DPython3_EXECUTABLE=/usr/bin/python3.10 -DPython3_LIBRARY=/usr/lib/python3.10 \
  -DCMAKE_CUDA_ARCHITECTURES="$ARCH"
docker exec "$NAME" cmake --build "$REPO_ROOT/build" --target all -j 10
