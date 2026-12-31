#!/usr/bin/env python3
"""Stage exact empty NPTC diagnostic and first original ParticleResourceHolder constructor."""
from pathlib import Path
import argparse

def one(s,a,b):
    if s.count(a)!=1: raise ValueError("Original particle prefix anchor mismatch: "+repr(a[:100]))
    return s.replace(a,b,1)

def stage_particle(s):
    mark='#include "ParticleEmpty360.hpp"'
    if mark in s:
        if s.count(mark)!=1:raise ValueError("Duplicate empty particle stage")
        return s
    s=one(s,'#include <nebula_module.h>','#include <nebula_module.h>\n#if defined(GALAXY_NATIVE_GAME_SYSTEM_PARTICLE_TEST)\n#include "ParticleEmpty360.hpp"\n#include "../System/X360CookedData.hpp"\n#endif')
    s=one(s,'''    mResourceMgr = new ParticleResources(pArchive->getResource("Particles.jpc"), NebulaArena::current());
    mParticleNames->attach(pArchive->getResource("ParticleNames.bcsv"));
    mAutoEffectList->attach(pArchive->getResource("AutoEffectList.bcsv"));''','''#if defined(GALAXY_NATIVE_GAME_SYSTEM_PARTICLE_TEST)
    namespace pe=galaxy::x360::particle_empty;
    namespace cd=galaxy::x360::cooked;
    if(!pArchive)NEBULA_PANIC("Missing diagnostic particle archive");
    auto* owner=MR::getArchiveArena(pArchiveName);
    const auto* raw=pArchive->getResource("Particles.jpc");
    if(!owner||owner!=NebulaArena::current()||!raw||!pe::valid(raw,pArchive->getResSize(raw),pe::Order::Little))
        NEBULA_PANIC("Invalid diagnostic empty NPTC");
    auto* copied=owner->alloc(32,4);
    if(!pe::convert(raw,32,copied,32,pe::Order::Little,pe::native_order))NEBULA_PANIC("Empty NPTC clone failed");
    auto readTable=[&](const char* path){
        const auto* src=pArchive->getResource(path);
        const auto size=src?pArchive->getResSize(src):0;
        cd::TableShape shape{};
        if(!src||!cd::table_shape(src,size,shape)||shape.rows!=0||shape.cols!=1)
            NEBULA_PANIC("Invalid diagnostic empty particle table");
        auto* native=owner->alloc(size,4);
        if(!cd::convert_table(src,size,native,size))NEBULA_PANIC("Diagnostic table clone failed");
        return native;
    };
    mResourceMgr = new ParticleResources(copied,NebulaArena::current());
    if(!mParticleNames->attach(readTable("ParticleNames.bcsv"))||
       !mAutoEffectList->attach(readTable("AutoEffectList.bcsv")))NEBULA_PANIC("Particle table attach failed");
#else
    mResourceMgr = new ParticleResources(pArchive->getResource("Particles.jpc"), NebulaArena::current());
    mParticleNames->attach(pArchive->getResource("ParticleNames.bcsv"));
    mAutoEffectList->attach(pArchive->getResource("AutoEffectList.bcsv"));
#endif''')
    return s

def stage_holder(s):
    mark='extern "C" int GalaxyGameSystemParticleCheckpoint'
    if mark in s:return s
    s=one(s,'void GameSystemObjHolder::initAfterSystemArchiveLoaded() {','#if defined(GALAXY_NATIVE_GAME_SYSTEM_PARTICLE_TEST)\n'+mark+'(int,const void*) __attribute__((weak));\n#endif\nvoid GameSystemObjHolder::initAfterSystemArchiveLoaded() {')
    s=one(s,'    mParticleResHolder = new ParticleResourceHolder("/ParticleData/Effect");','''    mParticleResHolder = new ParticleResourceHolder("/ParticleData/Effect");
#if defined(GALAXY_NATIVE_GAME_SYSTEM_PARTICLE_TEST)
    decltype(&GalaxyGameSystemParticleCheckpoint) volatile stop=&GalaxyGameSystemParticleCheckpoint;
    if(stop)return; // actual first original instruction only; no message/pointer init
#endif''')
    return s

def stage_game(s):
    mark='extern "C" int GalaxyGameSystemParticleCheckpoint'
    if mark in s:return s
    s=one(s,'#include "Game/Scene/BootScene.hpp"','#include "Game/Scene/BootScene.hpp"\n#include "Game/Effect/ParticleResourceHolder.hpp"\n#include "Game/Particle/ParticleResources.hpp"\n#include "../Effect/ParticleEmpty360.hpp"\n#include "X360CookedData.hpp"')
    s=one(s,'extern "C" int GalaxyGameSystemFontsCheckpoint',mark+'(int,const void*) __attribute__((weak));\nextern "C" int GalaxyGameSystemFontsCheckpoint')
    s=one(s,'    const auto probeSystemFonts=systemFontsSlot;', '''    const auto probeSystemFonts=systemFontsSlot;
    decltype(&GalaxyGameSystemParticleCheckpoint) volatile systemParticleSlot=&GalaxyGameSystemParticleCheckpoint;
    const auto probeSystemParticle=systemParticleSlot;''')
    s=one(s,'isNerve(GET_NERVE(GameSystem,GameSystemLoadSystemArchive))&&!isDoneLoadSystemArchive()&&!mObjHolder->mParticleResHolder;',
            'isNerve(GET_NERVE(GameSystem,GameSystemLoadSystemArchive))&&!isDoneLoadSystemArchive()&&\n                                                    (probeSystemParticle?mObjHolder->mParticleResHolder!=nullptr:mObjHolder->mParticleResHolder==nullptr);')
    s=one(s,'                                                const int fontsStatus=probeSystemFonts(fontOK&&count==5?0:1,this,count);','''                                                const int fontsStatus=probeSystemFonts(fontOK&&count==5?0:1,this,count);
                                                bool partOK=true;
                                                if(probeSystemParticle&&fontOK&&!fontsStatus){
                                                    auto* part=mObjHolder->mParticleResHolder;auto* mgr=part?part->mResourceMgr:nullptr;
                                                    auto* archive=MR::getArchive("/ParticleData/Effect");
                                                    auto ownedBy=[&](const void* at){return at&&NebulaArena::findFromRoot(const_cast<void*>(at))==permanent;};
                                                    namespace pe=galaxy::x360::particle_empty;namespace cd=galaxy::x360::cooked;
                                                    const auto* raw=archive?archive->getResource("Particles.jpc"):nullptr;
                                                    const auto* rawNames=archive?archive->getResource("ParticleNames.bcsv"):nullptr;
                                                    const auto* rawEffects=archive?archive->getResource("AutoEffectList.bcsv"):nullptr;
                                                    cd::TableShape names{},effects{};
                                                    partOK=part&&mgr&&ownedBy(part)&&ownedBy(mgr)&&mgr->mpHeap==permanent&&
                                                        mgr->mResNum==0&&mgr->mTexNum==0&&mgr->mUserIndexCount==0&&!mgr->getResource(0)&&
                                                        ownedBy(part->mParticleNames)&&ownedBy(part->mAutoEffectList)&&
                                                        ownedBy(part->mParticleNames->mData)&&ownedBy(part->mAutoEffectList->mData)&&
                                                        part->mParticleNames->mData!=rawNames&&part->mAutoEffectList->mData!=rawEffects&&
                                                        part->mParticleNames->getNumEntries()==0&&part->mAutoEffectList->getNumEntries()==0&&
                                                        part->mParticleNames->searchItemInfo("name")==0&&part->mAutoEffectList->searchItemInfo("GroupName")==0&&
                                                        !part->getParticleName(0)&&part->getUserIndex("SyntheticMissing")==0xffff&&
                                                        !part->getAutoEffectNum("SyntheticMissing")&&part->getAutoEffectFirstRow("SyntheticMissing")==-1&&
                                                        part->mNumEffectNums==0&&part->mGroupIndex.count()==0&&part->mUserIndices.count()==0&&
                                                        raw&&rawNames&&rawEffects&&pe::valid(raw,archive->getResSize(raw),pe::Order::Little)&&
                                                        cd::table_shape(rawNames,archive->getResSize(rawNames),names)&&
                                                        cd::table_shape(rawEffects,archive->getResSize(rawEffects),effects)&&names.rows==0&&effects.rows==0&&
                                                        !mObjHolder->mMessageHolder->mGameMessageData&&!mObjHolder->mStarPointerDirector->mStarPointerLayouts&&
                                                        !mSystemWipeHolder&&!isDoneLoadSystemArchive();
                                                    const int partStatus=probeSystemParticle(partOK?0:1,this);
                                                    partOK=partOK&&!partStatus;
                                                    if(part&&mgr){
                                                        delete[] mgr->mpResArr;delete[] mgr->mpTexArr;delete[] mgr->mpByUserIndex;delete mgr;
                                                        const auto* namesData=part->mParticleNames->mData;const auto* effectsData=part->mAutoEffectList->mData;
                                                        delete part->mParticleNames;delete part->mAutoEffectList;
                                                        permanent->free(const_cast<TableData*>(namesData));permanent->free(const_cast<TableData*>(effectsData));
                                                        delete[] part->mEffectNums;delete[] part->mNextRows;delete part;mObjHolder->mParticleResHolder=nullptr;
                                                    }
                                                }''')
    s=one(s,'                                                loaded=loaded&&fontOK&&!fontsStatus;','                                                loaded=loaded&&fontOK&&!fontsStatus&&partOK;')
    s=one(s,'    if(sysFontStop)return; // explicitly partial diagnostic, no stock completion','''    decltype(&GalaxyGameSystemParticleCheckpoint) volatile sysParticleStop=&GalaxyGameSystemParticleCheckpoint;
    if(sysFontStop&&!sysParticleStop)return; // explicitly partial diagnostic, no stock completion''')
    s=one(s,'    mObjHolder->initAfterSystemArchiveLoaded();\n    mHomeButtonLayout->initWithoutIter();','''    mObjHolder->initAfterSystemArchiveLoaded();
#if defined(GALAXY_NATIVE_GAME_AUDIO_INIT_TEST)
    if(sysParticleStop)return; // partial particle boundary; no remaining archive work
#endif
    mHomeButtonLayout->initWithoutIter();''')
    return s

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--tree",required=True,type=Path);p.add_argument("--header",required=True,type=Path);a=p.parse_args()
    base=a.tree/"native/petari/src/Game";(base/"Effect/ParticleEmpty360.hpp").write_bytes(a.header.read_bytes())
    for name,fn in [("Effect/ParticleResourceHolder.cpp",stage_particle),("System/GameSystemObjHolder.cpp",stage_holder),("System/GameSystem.cpp",stage_game)]:
        f=base/name;s=f.read_text();new=fn(s)
        if fn(new)!=new:raise ValueError("Non-idempotent original particle prefix stage")
        if s!=new:f.write_text(new)
    print("GALAXY_GAME_SYSTEM_PARTICLE_STAGE PASS")
