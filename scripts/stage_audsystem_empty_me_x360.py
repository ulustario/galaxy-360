#!/usr/bin/env python3
"""Stage strict diagnostic sized BMT/NMES conversion at original AudSystem boundary."""
from pathlib import Path
import argparse,hashlib
PATH='native/petari/src/Game/AudioLib/AudSystem.cpp'
SHA='60dad51cf8fc3c8920153e2e8d5e8889bb6944e2342667c9981eb0d5041e7354'
INC='#include "Game/AudioLib/AudSystem.hpp"'
INCNEW=INC+'''
#if defined(GALAXY_NATIVE_GAME_AUDIO_INIT_TEST)
#include "Game/AudioLib/AudioMetadata360.hpp"
#include <nebula_module.h>
#endif'''
OLD='''    void* meTable = pArchive->getResource(tableIndex);
    const void* meSeq = pArchive->getResource(seqIndex);
    mRhythmMeSystem->mMeMgr->setMeTable(meTable);'''
NEW='''    void* meTable = pArchive->getResource(tableIndex);
    const void* meSeq = pArchive->getResource(seqIndex);
#if defined(GALAXY_NATIVE_GAME_AUDIO_INIT_TEST)
    namespace m=galaxy::x360::audio_meta;
    const auto* rawTable=static_cast<const u8*>(meTable);
    const auto* rawSeq=static_cast<const u8*>(meSeq);
    const u32 tableBytes=rawTable?pArchive->getResSize(rawTable):0,seqBytes=rawSeq?pArchive->getResSize(rawSeq):0;
    auto* owner=NebulaArena::findFromRoot(meTable);
    m::Named view{};
    if(!owner||NebulaArena::findFromRoot(const_cast<void*>(meSeq))!=owner||
       !m::named(rawTable,tableBytes,m::Order::Little,m::Kind::Me,&view)||view.count!=0||
       !m::empty_nmes(rawSeq,seqBytes,m::Order::Little))
        NEBULA_PANIC("Invalid diagnostic empty ME table/program");
    auto* nativeTable=static_cast<u8*>(NebulaArena::alloc(tableBytes,4,owner));
    auto* nativeSeq=static_cast<u8*>(NebulaArena::alloc(seqBytes,4,owner));
    const auto order=galaxy::x360::nsnd::native_order();
    if(!nativeTable||!nativeSeq||!m::copy_named(rawTable,tableBytes,nativeTable,tableBytes,m::Order::Little,order,m::Kind::Me)||
       !m::copy_empty_nmes(rawSeq,seqBytes,nativeSeq,seqBytes,m::Order::Little,order))
        NEBULA_PANIC("Cannot copy diagnostic empty ME metadata");
    meTable=nativeTable;meSeq=nativeSeq;
#endif
    mRhythmMeSystem->mMeMgr->setMeTable(meTable);'''
def one(s,a,b):
    if s.count(a)!=1:raise ValueError('AudSystem empty ME anchor mismatch')
    return s.replace(a,b,1)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--tree',type=Path,required=True);a=p.parse_args()
    f=a.tree/PATH;s=f.read_text()
    for x,y in ((INC,INCNEW),(OLD,NEW)):
        if y in s:s=one(s,y,x)
    if hashlib.sha256(s.encode()).hexdigest()!=SHA:raise ValueError('Original AudSystem source mismatch')
    for x,y in ((INC,INCNEW),(OLD,NEW)):s=one(s,x,y)
    f.write_text(s)
    print('GALAXY_AUDSYSTEM_EMPTY_ME_STAGE PASS')
