#!/usr/bin/env python3
"""Compila il vero NebulaArena.cpp/registries del pin con servizi VM port reali.
Solo il cleanup renderer/assets e gli override globali CRT restano fuori dal gate.
"""
from pathlib import Path
import argparse
import tempfile
import shutil
import subprocess
import os
import stage_arena_memory_x360

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--tree',type=Path,required=True)
    p.add_argument('--repo',type=Path,default=Path(__file__).resolve().parents[1]);a=p.parse_args()
    root=a.repo.resolve();source=a.tree.resolve()
    with tempfile.TemporaryDirectory(prefix='galaxy-arena-class-') as d:
        t=Path(d)
        files=['native/petari/src/Game/System/NebulaArena.cpp','native/petari/include/Game/System/NebulaArena.hpp',
               'native/petari/include/Game/System/NebulaList.hpp','native/include/nebula_game_api.h','native/include/nebula_types.h',
               'native/include/nebula_frame_list.h','native/include/nebula_limits.h','runtime/src/render/materials/nebula_limits.hlsli']
        for f in files:
            out=t/f;out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source/f,out)
        stage_arena_memory_x360.stage(t,root,arena_only=True)
        arena=t/files[0]
        # Il modulo dinamico originale ridefinisce new/delete. Non interporli
        # sul CRT del test host: non e' una soluzione al link statico completo.
        text=arena.read_text();anchor='void* operator new(size_t size) {'
        assert text.count(anchor)==1;arena.write_text(text.split(anchor,1)[0])
        st=t/'stubs';(st/'Game/Render').mkdir(parents=True);(st/'Game/System').mkdir(parents=True)
        (st/'NebulaGpu.h').write_text('#pragma once\n#include <nebula_types.h>\n')
        (st/'nebula_math.h').write_text('#pragma once\n')
        (st/'Game/Render/RenderTexture.hpp').write_text('#pragma once\n#include <nebula_types.h>\n#include <cstdint>\nnamespace RenderTexture { void forget(uintptr_t,uintptr_t); }\n')
        (st/'Game/System/GameAssets.hpp').write_text('#pragma once\nclass NebulaArena; namespace GameAssets { void unloadArena(const NebulaArena*); }\n')
        (st/'panic.hpp').write_text('#include <cstdlib>\n#define NEBULA_PANIC(...) std::abort()\n')
        exe=t/'native-class-test'
        cmd=['g++','-std=c++17','-DNEBULA_XBOX360=1','-DGALAXY_X360_BOOT_DIAGNOSTIC_ARENA=1','-pthread','-fsanitize=address,undefined','-include',str(st/'panic.hpp'),
             '-I'+str(st),'-I'+str(t/'native/petari/include'),'-I'+str(t/'native/include'),str(arena),
             str(root/'ports/xbox360/arena_memory_x360.cpp'),str(root/'tests/arena_nebula_host_test.cpp'),'-o',str(exe)]
        subprocess.run(cmd,check=True);subprocess.run([str(exe)],check=True,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'})
