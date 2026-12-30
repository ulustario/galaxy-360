#!/usr/bin/env bash
# Gate CI host senza SDK proprietario né asset del gioco.
# Checkout sparsi e versioni immutabili; i test usano mock solo ai confini HW.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ $# != 0 ]]; then echo "uso: bash ci_host.sh (oppure test_*_host.sh con checkout esistenti)" >&2; exit 2; fi
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
pin_sparse() {
    local dir=$1 repo=$2 pin=$3
    shift 3
    git init -q "$dir"
    git -C "$dir" remote add origin "https://github.com/$repo.git"
    git -C "$dir" config remote.origin.promisor true
    git -C "$dir" config remote.origin.partialclonefilter blob:none
    git -C "$dir" fetch --quiet --depth=1 --filter=blob:none origin "$pin"
    git -C "$dir" sparse-checkout init --no-cone
    printf '%s\n' "$@" | git -C "$dir" sparse-checkout set --no-cone --stdin
    git -C "$dir" checkout --quiet --detach FETCH_HEAD
    [[ "$(git -C "$dir" rev-parse HEAD)" == "$pin" ]]
}
pin_sparse "$work/nebula" keepvaibin/nebula 4f40d958b58e6d96e5063c68abd56e605c601869 \
    '/native/include/*.h' '/runtime/include/galaxy/' \
    '/runtime/src/native_input.cpp' '/runtime/src/input_bindings.cpp' \
    '/runtime/src/pointer_control.cpp' '/runtime/src/tilt.cpp' \
    '/runtime/src/rumble.cpp' '/runtime/src/input/controls_engine.cpp' \
    '/runtime/src/input/live_controls_engine.cpp' '/runtime/src/native_audio.cpp' \
    '/runtime/src/render/materials/nebula_limits.hlsli' '/tools/test_driver/test_actions.h' \
    '/native/host/host_main.cpp'
pin_sparse "$work/xsdk" xenosworks/xsdk 6fc921789543ca47eb869419dfef9fac35912999 '/include/'
pin_sparse "$work/sdl" xenosworks/SDL-xenon adb87a744ae056f1849718770cf198fa6c4899f9 '/include/'
python3 -B "$here/stage_host_io.py" "$work/nebula" --check
bash "$here/test_xam_host.sh" "$work/nebula" "$work/xsdk"
bash "$here/test_audio_host.sh" "$work/nebula" "$work/xsdk" "$work/sdl"
echo "GALAXY360_NATIVE_IO_HOST_CI_PASS"
