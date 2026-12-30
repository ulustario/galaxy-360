#!/usr/bin/env bash
# Host-only actual arena/allocator archive audit, no Xbox SDK or game data.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo="$(cd "$here/../../.." && pwd)"
if [[ $# != 0 ]]; then echo "uso: bash ci_game_allocator_host.sh" >&2; exit 2; fi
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
    native/petari/src/Game/System/NebulaArena.cpp
    native/petari/include/Game/System/NebulaArena.hpp
    native/petari/include/Game/System/NebulaList.hpp
    native/include/nebula_game_api.h
    native/include/nebula_types.h
    native/include/nebula_frame_list.h
    native/include/nebula_limits.h
    runtime/src/render/materials/nebula_limits.hlsli
)
printf '/%s\n' "${paths[@]}" | git -C "$work/nebula" sparse-checkout set --no-cone --stdin
git -C "$work/nebula" checkout --quiet --detach FETCH_HEAD
[[ "$(git -C "$work/nebula" rev-parse HEAD)" == "$pin" ]]
for path in "${paths[@]}"; do test -f "$work/nebula/$path" && test ! -L "$work/nebula/$path"; done
python3 -B "$repo/scripts/test_game_allocator_isolation.py" --tree "$work/nebula" --repo "$repo"
echo "GALAXY_GAME_ALLOC_HOST_CI_PASS"
