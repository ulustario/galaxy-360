#!/usr/bin/env python3
"""Prepare restricted NSND table-only view at the original asset_map boundary."""
from pathlib import Path
import argparse,hashlib
PATH='native/petari/src/Game/Sound/SoundArchive.cpp'
SHA='ffbfce5fc73d93b07e79073a3c45fbf2555b31bc14854985d2efda1e2d1f86bd'
INC='#include "Game/System/NebulaArena.hpp"'
OLD='    const SoundArchiveFile* pFile = static_cast< const SoundArchiveFile* >(GameAssets::map(file.mEntry));'
NEW='''#if defined(GALAXY_NATIVE_GAME_SOUND_TABLE_TEST)
    // Gate diagnostico limitato alle tabelle, prima del clock. Nessun
    // cast del buffer LE mappato e nessuna modifica o fallback in-place.
    const auto* raw = static_cast<const u8*>(GameAssets::map(file.mEntry));
    namespace nsnd = galaxy::x360::nsnd;
    if (!raw || strcmp(pPath, "/AudioRes/SMR") || !nsnd::inspect(raw, file.mLength, nsnd::Order::Little))
        NEBULA_PANIC("Invalid table-only NSND diagnostic file");
    auto* native = static_cast<u8*>(NebulaArena::alloc(file.mLength,16,mArena));
    if (!native || !nsnd::copy(raw,file.mLength,native,file.mLength,nsnd::Order::Little,nsnd::native_order()))
        NEBULA_PANIC("Cannot allocate native NSND diagnostic table");
    const SoundArchiveFile* pFile = reinterpret_cast<const SoundArchiveFile*>(native);
#else
'''+OLD+'''\n#endif'''
INCNEW=INC+'\n#if defined(GALAXY_NATIVE_GAME_SOUND_TABLE_TEST)\n#include "nsnd_table_x360.hpp"\n#endif'
def one(s,a,b):
    if s.count(a)!=1:raise ValueError('NSND stage anchor mismatch')
    return s.replace(a,b,1)
def stage(root,header):
    f=root/PATH;s=f.read_text()
    if NEW in s:s=one(s,NEW,OLD)
    if INCNEW in s:s=one(s,INCNEW,INC)
    if hashlib.sha256(s.encode()).hexdigest()!=SHA:raise ValueError('Original SoundArchive source mismatch')
    f.write_text(one(one(s,INC,INCNEW),OLD,NEW))
    target=f.with_name('nsnd_table_x360.hpp');target.write_bytes(header.read_bytes())
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--tree',type=Path,required=True);p.add_argument('--header',type=Path,required=True);a=p.parse_args();stage(a.tree,a.header);print('GALAXY_NSND_STAGE PASS')
