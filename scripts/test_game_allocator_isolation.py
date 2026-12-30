#!/usr/bin/env python3
"""Host demonstration con vero NebulaArena pin, archive non isolato e isolato.
Usa stubs solo per renderer/file cleanup esterni, non per l'allocatore.
"""
from pathlib import Path
import argparse
import tempfile
import shutil
import subprocess
import os
import stage_arena_memory_x360


def run(cmd, **kwargs):
    subprocess.run([str(x) for x in cmd],check=True,**kwargs)

if __name__=='__main__':
    arg=argparse.ArgumentParser();arg.add_argument('--tree',type=Path,required=True)
    arg.add_argument('--repo',type=Path,default=Path(__file__).resolve().parents[1]);a=arg.parse_args()
    root=a.repo.resolve();source=a.tree.resolve()
    with tempfile.TemporaryDirectory(prefix='galaxy-game-alloc-') as d:
        t=Path(d)
        files=['native/petari/src/Game/System/NebulaArena.cpp','native/petari/include/Game/System/NebulaArena.hpp',
               'native/petari/include/Game/System/NebulaList.hpp','native/include/nebula_game_api.h','native/include/nebula_types.h',
               'native/include/nebula_frame_list.h','native/include/nebula_limits.h','runtime/src/render/materials/nebula_limits.hlsli']
        for f in files:
            out=t/f;out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source/f,out)
        stage_arena_memory_x360.stage(t,root,arena_only=True)
        st=t/'stubs';(st/'Game/Render').mkdir(parents=True);(st/'Game/System').mkdir(parents=True)
        (st/'NebulaGpu.h').write_text('#pragma once\n#include <nebula_types.h>\n')
        (st/'nebula_math.h').write_text('#pragma once\n')
        (st/'Game/Render/RenderTexture.hpp').write_text('#pragma once\n#include <nebula_types.h>\n#include <cstdint>\nnamespace RenderTexture { void forget(uintptr_t,uintptr_t); }\n')
        (st/'Game/System/GameAssets.hpp').write_text('#pragma once\nclass NebulaArena; namespace GameAssets { void unloadArena(const NebulaArena*); }\n')
        (st/'panic.hpp').write_text('#include <cstdlib>\n#define NEBULA_PANIC(...) std::abort()\n')
        common=['g++','-std=c++17','-DNEBULA_XBOX360=1','-pthread','-I'+str(st),'-I'+str(t/'native/petari/include'),'-I'+str(t/'native/include')]
        # Actual compiler policy in pinned native/CMakeLists (GCC spelling for aligned-new).
        gameflags=common+['-fno-sized-deallocation','-fno-aligned-new','-fcheck-new','-fno-exceptions','-fno-rtti','-include',str(st/'panic.hpp')]
        run(gameflags+['-c',t/files[0],'-o',t/'arena.o'])
        run(gameflags+['-c',root/'tests/game_allocator_isolation_game.cpp','-o',t/'game.o'])
        run(['ar','rcs',t/'game.a',t/'arena.o',t/'game.o'])
        provider=root/'ports/xbox360/arena_memory_x360.cpp';host=root/'tests/game_allocator_isolation_host.cpp'
        # Demonstrate actual strong interposition without invoking a constructor on null.
        run(common+['-DGALAXY_UNISOLATED_DEMO=1',host,provider,t/'game.a','-o',t/'unisolated'])
        run([t/'unisolated'])
        tool=root/'scripts/isolate_game_allocator.py';args=['--nm','nm','--objcopy','objcopy','--ranlib','ranlib','--host-audit']
        run(['python3',tool,t/'game.a',t/'isolated.a',*args])
        run(common+['-fsanitize=undefined',host,provider,t/'isolated.a','-o',t/'isolated'])
        run([t/'isolated'])
        # Negative artifact: compiler inserts sized delete (unsupported) in a
        # separate game object; tool must reject instead of routing to host.
        bad=t/'bad.cpp';bad.write_text('#include <new>\nvoid bad(void* p){::operator delete(p,16);}\n')
        run(common+['-fsized-deallocation','-c',bad,'-o',t/'bad.o']);run(['cp',t/'game.a',t/'bad.a']);run(['ar','r',t/'bad.a',t/'bad.o'])
        rejected=subprocess.run(['python3',str(tool),str(t/'bad.a'),str(t/'badout.a'),*args],capture_output=True,text=True)
        assert rejected.returncode!=0 and 'operatori non supportati' in rejected.stderr and not (t/'badout.a').exists(),rejected.stderr
        # Reject desktop ELF in production mode, thin archive, and fat LTO ELF.
        cases=[(t/'game.a',[], 'ABI membro non compatibile')]
        run(['ar','crT',t/'thin.a',t/'arena.o',t/'game.o']);cases.append((t/'thin.a',['--host-audit'],'archive GNU/BSD normale'))
        run(common+['-flto','-ffat-lto-objects','-c',bad,'-o',t/'lto.o']);run(['ar','rcs',t/'lto.a',t/'lto.o'])
        cases.append((t/'lto.a',['--host-audit'],'LTO/bitcode non supportato'))
        for number,(bad_archive,mode,reason) in enumerate(cases):
            target=t/f'reject_{number}.a';target.write_bytes(b'old output survives')
            tool_args=['--nm','nm','--objcopy','objcopy','--ranlib','ranlib',*mode]
            result=subprocess.run(['python3',str(tool),str(bad_archive),str(target),*tool_args],capture_output=True,text=True)
            assert result.returncode!=0 and reason in result.stderr and target.read_bytes()==b'old output survives',result.stderr
        print('GALAXY_GAME_ALLOC_NEGATIVE PASS: sized delete, wrong target ABI, thin and LTO rejected, previous output preserved')
