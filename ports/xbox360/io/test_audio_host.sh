#!/usr/bin/env bash
# Test callback reale con soli confini SDL/xsdk simulati; nessun asset.
set -euo pipefail
if [[ $# != 3 ]]; then echo "uso: bash test_audio_host.sh /path/nebula /path/xsdk /path/SDL-xenon" >&2; exit 2; fi
repo="$(realpath "$1")"
sdk="$(realpath "$2")"
sdl="$(realpath "$3")"
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[[ "$(git -C "$repo" rev-parse HEAD)" == 4f40d958b58e6d96e5063c68abd56e605c601869 ]]
[[ "$(git -C "$sdk" rev-parse HEAD)" == 6fc921789543ca47eb869419dfef9fac35912999 ]]
[[ "$(git -C "$sdl" rev-parse HEAD)" == adb87a744ae056f1849718770cf198fa6c4899f9 ]]
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
python3 -B "$root/stage_audio_lifecycle.py" "$repo" --check
mkdir -p "$tmp/include/galaxy"
python3 -B - "$root/stage_audio_lifecycle.py" "$repo/runtime/include/galaxy/audio_device.h" "$tmp/include/galaxy/audio_device.h" <<'PY'
import sys,runpy
from pathlib import Path
transform=runpy.run_path(sys.argv[1])["transform"]
Path(sys.argv[3]).write_text(transform("runtime/include/galaxy/audio_device.h",Path(sys.argv[2]).read_text()))
PY
"${CXX:-c++}" -std=c++20 -DNEBULA_XBOX360=1 -pthread -O2 -Wall -Wextra \
  -I"$tmp/include" -I"$repo/runtime/include" -I"$repo/native/include" \
  -I"$sdk/include" -I"$sdl/include" \
  "$root/audio_callback_gate.cpp" "$root/audio_device_xsdk.cpp" -o "$tmp/gate"
"$tmp/gate"
