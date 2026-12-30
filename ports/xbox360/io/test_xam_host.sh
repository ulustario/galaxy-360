#!/usr/bin/env bash
# Host Linux: sorgente Nebula autorizzato e header xsdk, niente SDK proprietario.
set -euo pipefail
if [[ $# != 2 ]]; then echo "uso: bash test_xam_host.sh /path/nebula /path/xsdk" >&2; exit 2; fi
repo="$(realpath "$1")"
sdk="$(realpath "$2")"
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[[ "$(git -C "$repo" rev-parse HEAD)" == 4f40d958b58e6d96e5063c68abd56e605c601869 ]]
[[ "$(git -C "$sdk" rev-parse HEAD)" == 6fc921789543ca47eb869419dfef9fac35912999 ]]
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
"${CXX:-c++}" -std=c++20 -O2 -Wall -Wextra -ffunction-sections -fdata-sections -pthread \
  -I"$repo/runtime/include" -I"$repo/native/include" -I"$sdk/include" \
  "$root/xam_provider_gate.cpp" "$root/xam_provider.cpp" "$repo/runtime/src/native_input.cpp" \
  "$repo/runtime/src/input_bindings.cpp" "$repo/runtime/src/pointer_control.cpp" \
  "$repo/runtime/src/tilt.cpp" "$repo/runtime/src/rumble.cpp" \
  "$repo/runtime/src/input/controls_engine.cpp" "$repo/runtime/src/input/live_controls_engine.cpp" \
  -Wl,--gc-sections -o "$tmp/gate"
"$tmp/gate"
