#!/usr/bin/env python3
"""Installa arena VM PPC32 nel checkout Nebula fissato (4f40d958)."""
import argparse
from pathlib import Path
import shutil


def one(s, old, new):
    if s.count(old)!=1:
        raise ValueError(f"Sorgente Nebula inattesa: {old[:80]!r}")
    return s.replace(old,new,1)


def stage(tree, repo, arena_only=False, host_no_cmake=False):
    source=tree/'native/petari/src/Game/System/NebulaArena.cpp'
    s=source.read_text()
    original=s
    if 'GALAXY360_ARENA_SPAN' not in s:
        s=one(s,'    const u64 cSpan = 1ull << 32;', '''#if defined(NEBULA_XBOX360)
    // GALAXY360_ARENA_SPAN: riserva virtuale PPC32, congruente con arena_memory_x360.hpp.
#if defined(GALAXY_X360_BOOT_DIAGNOSTIC_ARENA)
    // Profilo esplicito solo per il collaudo Boot con sette span.
    const u64 cSpan = 64ull * 1024 * 1024;
#else
    const u64 cSpan = 128ull * 1024 * 1024;
#endif
#else
    const u64 cSpan = 1ull << 32;
#endif''')
        s=one(s,'    u8* const pBlock = mNext;\n    if (pBlock + rounded > mCommitted) {', '''    u8* const pBlock = mNext;
#if defined(NEBULA_XBOX360)
    // Controllo prima della somma di puntatori a 32 bit.
    if (static_cast<u64>(rounded) > static_cast<u64>(mEnd - pBlock)) {
        NEBULA_PANIC("arena PPC32: riserva virtuale esaurita");
    }
#endif
    if (pBlock + rounded > mCommitted) {''')
        s=one(s,'    u32 align = static_cast< u32 >(alignment);','''#if defined(NEBULA_XBOX360)
    if (alignment < 0 || (alignment > 16 && (static_cast<u32>(alignment) & (static_cast<u32>(alignment) - 1)) != 0) ||
        static_cast<u32>(alignment) > cSpan) {
        NEBULA_PANIC("arena PPC32: allineamento non valido");
    }
#endif
    u32 align = static_cast< u32 >(alignment);''')
        s=one(s,'            sArenas = static_cast< NebulaArena** >(realloc(sArenas, sizeof(NebulaArena*) * sArenaMax));','''#if defined(NEBULA_XBOX360)
            auto* next = static_cast<NebulaArena**>(realloc(sArenas, sizeof(NebulaArena*) * sArenaMax));
            if (!next) NEBULA_PANIC("arena PPC32: registry esaurita");
            sArenas = next;
#else
            sArenas = static_cast< NebulaArena** >(realloc(sArenas, sizeof(NebulaArena*) * sArenaMax));
#endif''')
        s=one(s,'    if (sCurrent == pArena) {\n        sCurrent = pNext != nullptr ? pNext : sRoot;\n    }','''#if defined(NEBULA_XBOX360)
    if (pArena == sRoot) { sRoot = sCurrent = nullptr; }
    else
#endif
    if (sCurrent == pArena) {
        sCurrent = pNext != nullptr ? pNext : sRoot;
    }''')
        s=one(s,'        if (pData >= static_cast< void* >(pArena->mStart) && pData < static_cast< void* >(pArena->mEnd)) {','''#if defined(NEBULA_XBOX360)
        const auto address = reinterpret_cast<uintptr_t>(pData);
        if (address >= reinterpret_cast<uintptr_t>(pArena->mStart) && address < reinterpret_cast<uintptr_t>(pArena->mEnd)) {
#else
        if (pData >= static_cast< void* >(pArena->mStart) && pData < static_cast< void* >(pArena->mEnd)) {
#endif''')
    else:
        # Migrazione del precedente stage gia' applicato; non serve un checkout nuovo.
        if 'GALAXY_X360_BOOT_DIAGNOSTIC_ARENA' not in s:
            s=one(s,'    const u64 cSpan = 128ull * 1024 * 1024;','''#if defined(GALAXY_X360_BOOT_DIAGNOSTIC_ARENA)
    // Profilo esplicito solo per il collaudo Boot con sette span.
    const u64 cSpan = 64ull * 1024 * 1024;
#else
    const u64 cSpan = 128ull * 1024 * 1024;
#endif''')
    if not arena_only:
        host=tree/'native/host/host_main.cpp';h=host.read_text()
        if 'GALAXY360_NATIVE_ARENA_HOST' not in h:
            h=one(h,'#include "galaxy/launch_args.h"','''#include "galaxy/launch_args.h"
#if defined(NEBULA_XBOX360)
#include "arena_memory_x360.hpp" // GALAXY360_NATIVE_ARENA_HOST
#endif''')
            for signature, body in [
                    ('void* svc_memory_reserve(void*, uint64_t size) {','    return size==galaxy360::arena::game_span_bytes ? galaxy360::arena::reserve_game_span() : galaxy360::arena::reserve(size);'),
                    ('int svc_memory_commit(void*, void* start, uint64_t size) {','    return galaxy360::arena::commit(start,size) ? 1 : 0;'),
                    ('void svc_memory_decommit(void*, void* start, uint64_t size) {','    if (!galaxy360::arena::decommit(start,size)) std::fprintf(stderr,"arena PPC32: decommit fallita\\n");'),
                    ('void svc_memory_release(void*, void* start, uint64_t size) {','    if (!galaxy360::arena::release(start,size)) std::fprintf(stderr,"arena PPC32: release fallita\\n");')]:
                h=one(h,signature+'\n#if defined(_WIN32)',signature+'\n#if defined(NEBULA_XBOX360)\n'+body+'\n#elif defined(_WIN32)')
        else:
            old='size==galaxy360::arena::span_bytes ? galaxy360::arena::reserve_game_span()'
            if old in h:h=one(h,old,'size==galaxy360::arena::game_span_bytes ? galaxy360::arena::reserve_game_span()')
        if not host_no_cmake:
            cmake=tree/'platform/xbox360/CMakeLists.txt';c=cmake.read_text()
            if '${x360}/arena_memory_x360.cpp' not in c:
                c=one(c,'    "${nebula_root}/native/host/host_main.cpp"','    "${nebula_root}/native/host/host_main.cpp"\n    "${x360}/arena_memory_x360.cpp"')
            for f in ('arena_memory_x360.hpp','arena_memory_x360.cpp'):
                shutil.copyfile(repo/'ports/xbox360'/f,tree/'platform/xbox360'/f)
            cmake.write_text(c)
        host.write_text(h)
    # A later host-only configure must not invalidate the verified game object.
    if s!=original:source.write_text(s)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--tree',type=Path,required=True)
    p.add_argument('--repo',type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument('--arena-only',action='store_true')
    p.add_argument('--host-no-cmake',action='store_true',help='Stage host memory callbacks; external gate links actual provider')
    a=p.parse_args();stage(a.tree,a.repo,a.arena_only,a.host_no_cmake);print('Galaxy PPC32 arena staging PASS')
