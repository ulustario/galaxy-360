#!/usr/bin/env bash
# Host-only staged original launch path and actual module C attach gate.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
if [[ $# != 0 ]]; then echo "uso: bash ci_static_launch_host.sh" >&2; exit 2; fi
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
pin=4f40d958b58e6d96e5063c68abd56e605c601869
mkdir -p "$work/nebula"
git init -q "$work/nebula"
git -C "$work/nebula" remote add origin https://github.com/keepvaibin/nebula.git
git -C "$work/nebula" config remote.origin.promisor true
git -C "$work/nebula" config remote.origin.partialclonefilter blob:none
git -C "$work/nebula" fetch --quiet --depth=1 --filter=blob:none origin "$pin"
git -C "$work/nebula" sparse-checkout init --no-cone
paths=(
    native/host/host_main.cpp
    runtime/src/mod_plugins.cpp
    native/petari/src/Game/System/NebulaModule.c
    native/petari/src/Game/System/NebulaFormat.c
    native/include/nebula_game_api.h
    native/include/nebula_module.h
    native/include/nebula_format.h
    native/include/nebula_types.h
    native/include/nebula_frame_list.h
    native/include/nebula_limits.h
    runtime/src/render/materials/nebula_limits.hlsli
    native/include/nebula_mod_api.h
    runtime/include/galaxy/mod_plugins.h
    runtime/include/galaxy/mods.h
    runtime/include/galaxy/luma.h
    runtime/include/galaxy/texture_categories.h
    runtime/include/galaxy/platform_paths.h
    runtime/include/galaxy/launch_args.h
)
printf '/%s\n' "${paths[@]}" | git -C "$work/nebula" sparse-checkout set --no-cone --stdin
git -C "$work/nebula" checkout --quiet --detach FETCH_HEAD
[[ "$(git -C "$work/nebula" rev-parse HEAD)" == "$pin" ]]
for path in "${paths[@]}"; do test -f "$work/nebula/$path" && test ! -L "$work/nebula/$path"; done
# Apply target launch paths first. The static attach test stages its own copy
# of this checkout; its actual C entry and link-negative checks remain intact.
python3 -B "$repo/scripts/stage_launch_paths_x360.py" --tree "$work/nebula"
flags=(-std=c++20 -Wall -Wextra -Werror -I"$work/nebula/runtime/include")
g++ "${flags[@]}" -DNEBULA_XBOX360=1 "$repo/tests/native_launch_paths_test.cpp" -o "$work/launch-target-mode"
"$work/launch-target-mode"
g++ "${flags[@]}" "$repo/tests/native_launch_paths_test.cpp" -o "$work/launch-desktop"
"$work/launch-desktop"
python3 -B "$repo/scripts/test_static_module_x360.py" --tree "$work/nebula"
echo "GALAXY_STATIC_LAUNCH_HOST_CI_PASS"
