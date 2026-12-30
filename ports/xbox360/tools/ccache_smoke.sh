#!/usr/bin/env bash
# Gate ccache isolato: due TU C/C++, header generato, nuova precedenza include,
# cambio flag, PPC ELF32BE se --target. Nessun asset/oggetto gioco o cache reale.
set -euo pipefail
mode=${1:-}
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
command -v ccache >/dev/null || { echo "CCACHE_SMOKE_UNAVAILABLE ccache";exit 2; }
command -v cmake >/dev/null || { echo "CCACHE_SMOKE_UNAVAILABLE cmake";exit 2; }
command -v ninja >/dev/null || { echo "CCACHE_SMOKE_UNAVAILABLE ninja";exit 2; }
tmp="$(mktemp -d)"
trap 'rm -rf -- "$tmp"' EXIT
mkdir -p "$tmp"/{cache,controls/tmp,src/fallback,src/override}
launcher="$(command -v ccache)"
args=()
case "$mode" in
  --target)
    [[ $# == 3 ]] || { echo "uso: $0 --target XSDK XSDK_GCC";exit 2; }
    sdk="$(realpath "$2")";tc="$(realpath "$3")"
    python3 -B "$here/ccache_identity.py" --toolchain "$tc" --sdk "$sdk" --ccache "$launcher" \
      --cache-dir "$tmp/cache" --controls-dir "$tmp/controls" >/dev/null
    args+=("-DCMAKE_TOOLCHAIN_FILE=$sdk/cmake/xsdk.cmake" "-DXSDK_TOOLCHAIN=$tc")
    ;;
  --host)
    [[ $# == 1 ]] || exit 2
    printf '%s\n' 'synthetic-host-smoke' > "$tmp/controls/identity.json"
    cat > "$tmp/controls/ccache.conf" <<CONF
cache_dir = $tmp/cache
temporary_dir = $tmp/controls/tmp
max_size = 64Mi
compiler_check = content
direct_mode = false
compression = true
compression_level = 1
hard_link = false
file_clone = false
hash_dir = true
sloppiness =
remote_storage =
remote_only = false
stats = true
extra_files_to_hash = $tmp/controls/identity.json
CONF
    ;;
  *) echo "uso: $0 --host | --target XSDK XSDK_GCC";exit 2;;
esac
# Non ereditare config/sloppiness/remote/launcher di una cache utente.
while IFS= read -r name; do unset "$name"; done < <(compgen -A variable CCACHE_ || true)
export CCACHE_CONFIGPATH="$tmp/controls/ccache.conf"
export CCACHE_DIR="$tmp/cache"
export CCACHE_MAXSIZE=64Mi
cat > "$tmp/src/CMakeLists.txt" <<'CMAKE'
cmake_minimum_required(VERSION 3.16)
project(ccache_probe C CXX)
add_library(cache_probe STATIC probe_c.c probe_cpp.cpp)
target_include_directories(cache_probe PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}/override" "${CMAKE_CURRENT_SOURCE_DIR}/fallback")
target_compile_definitions(cache_probe PRIVATE PROBE_FLAG=${PROBE_FLAG})
CMAKE
printf '#define PROBE_VALUE 17\n' > "$tmp/src/fallback/probe_value.h"
cat > "$tmp/src/probe_c.c" <<'C'
#include "probe_value.h"
int probe_c(void) { return PROBE_VALUE+PROBE_FLAG; }
C
# Funzione C++ minuscola, nessun dato esterno.
cat > "$tmp/src/probe_cpp.cpp" <<'CPP'
#include "probe_value.h"
extern "C" int probe_cpp(void) { return PROBE_VALUE*3+PROBE_FLAG; }
CPP
configure() {
  cmake -S "$tmp/src" -B "$tmp/build" -G Ninja -DCMAKE_BUILD_TYPE=Release \
     "-DCMAKE_C_COMPILER_LAUNCHER=$launcher" "-DCMAKE_CXX_COMPILER_LAUNCHER=$launcher" \
     "-DPROBE_FLAG=$1" "${args[@]}"
}
objects() {
  python3 -B - "$tmp/build/CMakeFiles/cache_probe.dir" "$mode" <<'PY'
from pathlib import Path
import hashlib,sys
paths=sorted(p for p in Path(sys.argv[1]).rglob("*") if p.suffix in (".o",".obj"))
assert len(paths)==2,paths
for p in paths:
    b=p.read_bytes()
    if sys.argv[2]=="--target":
        assert b[:6]==b"\x7fELF\x01\x02" and int.from_bytes(b[18:20],"big")==20,"not ELF32BE PowerPC"
    print(p.name,hashlib.sha256(b).hexdigest())
PY
}
stats() { ccache --print-stats | awk -v key="$1" '$1==key {print $2;found=1} END{if(!found)exit 1}'; }
build() {
  local name=$1 start end
  ccache --zero-stats
  start="$(date +%s%N)"
  cmake --build "$tmp/build" --target cache_probe
  end="$(date +%s%N)"
  printf 'CCACHE_SMOKE phase=%s ms=%s hits=%s direct=%s misses=%s\n' "$name" "$(( (end-start)/1000000 ))" \
       "$(stats preprocessed_cache_hit)" "$(stats direct_cache_hit)" "$(stats cache_miss)"
}
configure 1
build cold
[[ "$(stats cache_miss)" -ge 2 ]]
objects > "$tmp/cold.sha"
# Ricompila stessi file nella stessa directory: ccache deve colpire, Ninja non
# deve poter saltare la compilazione. Clean solo della fixture temporanea.
cmake --build "$tmp/build" --target clean
build warm
[[ "$(stats preprocessed_cache_hit)" -ge 2 && "$(stats direct_cache_hit)" == 0 ]]
objects > "$tmp/warm.sha"
cmp "$tmp/cold.sha" "$tmp/warm.sha"
# Nuovo header con precedenza piu' alta: stesso argv, diverso preprocessing.
printf '#define PROBE_VALUE 31\n' > "$tmp/src/override/probe_value.h"
cmake --build "$tmp/build" --target clean
build new_header
[[ "$(stats cache_miss)" -ge 2 ]]
objects > "$tmp/header.sha"
if cmp -s "$tmp/warm.sha" "$tmp/header.sha"; then echo "stale header cache";exit 1;fi
configure 7
cmake --build "$tmp/build" --target clean
build new_flag
[[ "$(stats cache_miss)" -ge 2 ]]
objects > "$tmp/flag.sha"
if cmp -s "$tmp/header.sha" "$tmp/flag.sha"; then echo "stale flag cache";exit 1;fi
echo "CCACHE_SMOKE_PASS mode=$mode"
