#!/usr/bin/env python3
"""Staging del gate allocatore, solo gli otto file sorgente pinned Nebula."""
from pathlib import Path
import argparse
import shutil
import stage_arena_memory_x360

FILES=(
    'native/petari/src/Game/System/NebulaArena.cpp',
    'native/petari/include/Game/System/NebulaArena.hpp',
    'native/petari/include/Game/System/NebulaList.hpp',
    'native/include/nebula_game_api.h',
    'native/include/nebula_types.h',
    'native/include/nebula_frame_list.h',
    'native/include/nebula_limits.h',
    'runtime/src/render/materials/nebula_limits.hlsli',
)
def stage(source,target,repo):
    for f in FILES:
        out=target/f;out.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source/f,out)
    stage_arena_memory_x360.stage(target,repo,arena_only=True)
    st=target/'stubs'
    (st/'Game/Render').mkdir(parents=True,exist_ok=True)
    (st/'Game/System').mkdir(parents=True,exist_ok=True)
    # Solo dipendenze esterne alla classe allocatore: il gate non esegue GPU
    # e file cleanup. I callback sentinella sono verificati nel game fixture.
    (st/'NebulaGpu.h').write_text('#pragma once\n#include <nebula_types.h>\n')
    (st/'nebula_math.h').write_text('#pragma once\n')
    (st/'Game/Render/RenderTexture.hpp').write_text('#pragma once\n#include <nebula_types.h>\n#include <cstdint>\nnamespace RenderTexture { void forget(uintptr_t,uintptr_t); }\n')
    (st/'Game/System/GameAssets.hpp').write_text('#pragma once\nclass NebulaArena; namespace GameAssets { void unloadArena(const NebulaArena*); }\n')
    (st/'panic.hpp').write_text('#include <cstdlib>\n#define NEBULA_PANIC(...) std::abort()\n')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--tree',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--repo',type=Path,default=Path(__file__).resolve().parents[1])
    a=p.parse_args()
    if a.tree.resolve()==a.out.resolve():p.error('source e staging devono essere distinti')
    stage(a.tree.resolve(),a.out.resolve(),a.repo.resolve())
    print('GALAXY_GAME_ALLOC_PPC_STAGE PASS: eight pinned code files, isolated staging')
