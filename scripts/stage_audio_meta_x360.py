#!/usr/bin/env python3
"""Stage strict diagnostic sized conversions at actual SpkData archive boundary."""
from pathlib import Path
import argparse,hashlib
PATH='native/petari/src/Game/Speaker/SpkData.cpp'
SHA='ab61bf945cff821a1bfc4d8ed6991b24c4e45beb569800ef2a38fda5f01ba293'
INC='#include "Game/Speaker/SpkData.hpp"'
INCNEW=INC+'''
#if defined(GALAXY_NATIVE_GAME_AUDIO_META_TEST)
#include "Game/System/NebulaArena.hpp"
#include "Game/AudioLib/AudioMetadata360.hpp"
#include <nebula_module.h>
#endif'''
TABLE='''    void* resource = mArchive->getResource(table);
    mTable.setResource(resource);'''
TABLE_NEW='''    void* resource = mArchive->getResource(table);
#if defined(GALAXY_NATIVE_GAME_AUDIO_META_TEST)
    namespace m=galaxy::x360::audio_meta;
    const auto* raw=static_cast<const u8*>(resource);
    const auto* waves=static_cast<const u8*>(mArchive->getResource(1));
    const u32 size=raw?mArchive->getResSize(raw):0,waveSize=waves?mArchive->getResSize(waves):0;
    auto* owner=NebulaArena::findFromRoot(resource);
    m::WaveView wave;
    if(table!=0||!owner||NebulaArena::findFromRoot(const_cast<u8*>(waves))!=owner||
       !m::silent_csw(waves,waveSize,m::Order::Little,&wave)||!m::named(raw,size,m::Order::Little,m::Kind::Speaker,nullptr,wave.count))
        NEBULA_PANIC("Invalid diagnostic speaker table/CSW");
    auto* native=static_cast<u8*>(NebulaArena::alloc(size,4,owner));
    if(!native||!m::copy_named(raw,size,native,size,m::Order::Little,galaxy::x360::nsnd::native_order(),m::Kind::Speaker,wave.count))
        NEBULA_PANIC("Cannot copy diagnostic speaker table");
    resource=native;
#endif
    mTable.setResource(resource);'''
WAVE='''    void* resource = mArchive->getResource(wave);
    mWave.setResource(resource);'''
WAVE_NEW='''    void* resource = mArchive->getResource(wave);
#if defined(GALAXY_NATIVE_GAME_AUDIO_META_TEST)
    namespace m=galaxy::x360::audio_meta;
    const auto* raw=static_cast<const u8*>(resource);
    const u32 size=raw?mArchive->getResSize(raw):0;
    auto* owner=NebulaArena::findFromRoot(resource);
    if(wave!=1||!owner||!m::silent_csw(raw,size,m::Order::Little))
        NEBULA_PANIC("Invalid diagnostic silent CSW");
    auto* native=static_cast<u8*>(NebulaArena::alloc(size,4,owner));
    if(!native||!m::copy_silent_csw(raw,size,native,size,m::Order::Little,galaxy::x360::nsnd::native_order()))
        NEBULA_PANIC("Cannot copy diagnostic speaker waves");
    resource=native;
#endif
    mWave.setResource(resource);'''
def one(s,a,b):
    if s.count(a)!=1:raise ValueError('Audio metadata anchor mismatch')
    return s.replace(a,b,1)
def stage(root,header,nsnd):
    f=root/PATH;s=f.read_text()
    for a,b in ((INC,INCNEW),(TABLE,TABLE_NEW),(WAVE,WAVE_NEW)):
        if b in s:s=one(s,b,a)
    if hashlib.sha256(s.encode()).hexdigest()!=SHA:raise ValueError('Original SpkData source mismatch')
    for a,b in ((INC,INCNEW),(TABLE,TABLE_NEW),(WAVE,WAVE_NEW)):s=one(s,a,b)
    f.write_text(s)
    inc=root/'native/petari/include/Game/AudioLib'
    (inc/'AudioMetadata360.hpp').write_bytes(header.read_bytes())
    (inc/'nsnd_table.hpp').write_bytes(nsnd.read_bytes())
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--tree',type=Path,required=True);p.add_argument('--header',type=Path,required=True);p.add_argument('--nsnd',type=Path,required=True);a=p.parse_args();stage(a.tree,a.header,a.nsnd)
    print('GALAXY_AUDIO_META_STAGE PASS')
