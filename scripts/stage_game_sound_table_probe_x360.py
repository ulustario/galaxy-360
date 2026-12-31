#!/usr/bin/env python3
"""Stage original SoundSystem create + SoundArchive metadata before clock."""
from pathlib import Path
import argparse

def one(s,a,b):
    if s.count(a)!=1:raise ValueError('Sound table gate anchor mismatch: '+repr(a[:100]))
    return s.replace(a,b,1)

def stage_game(s):
    marker='extern "C" int GalaxyGameSoundTableCheckpoint'
    if marker in s:
        if s.count(marker)!=1:raise ValueError('Duplicate sound table gate')
        return s
    s=one(s,'extern "C" int GalaxyGameErrorWatcherCheckpoint', '''#if defined(GALAXY_NATIVE_GAME_SOUND_TABLE_TEST)
#include "Game/Sound/SoundSystem.hpp"
#include "Game/Sound/SoundEngine.hpp"
#include "Game/Sound/SoundMemory.hpp"
#include "Game/Sound/SoundArchive.hpp"
#include "Game/Sound/SoundTable.hpp"
#include "Game/AudioLib/AudSoundNameConverter.hpp"
#include "Game/AudioLib/AudParams.hpp"
extern "C" int GalaxyGameSoundTableCheckpoint(int,const void*,const void*,u32) __attribute__((weak));
#endif
extern "C" int GalaxyGameErrorWatcherCheckpoint''')
    s=one(s,'    const auto probeError=errorSlot;', '''    const auto probeError=errorSlot;
#if defined(GALAXY_NATIVE_GAME_SOUND_TABLE_TEST)
    decltype(&GalaxyGameSoundTableCheckpoint) volatile soundSlot=&GalaxyGameSoundTableCheckpoint;
    const auto probeSound=soundSlot;
#endif''')
    return one(s,'                    sGameInitProbeStatus=probeError(errorValid?0:1,this,rawLayout,layoutBytes);', '''                    sGameInitProbeStatus=probeError(errorValid?0:1,this,rawLayout,layoutBytes);
#if defined(GALAXY_NATIVE_GAME_SOUND_TABLE_TEST)
                    if(probeSound){
                        GameAssets::File file{};
                        const void* raw=nullptr;
                        if(GameAssets::open("/AudioRes/SMR",&file))raw=GameAssets::map(file.mEntry);
                        bool soundValid=!sGameInitProbeStatus&&raw&&file.mLength==312&&!SoundEngine::get()&&
                            !SoundTable::getInstance()&&!SoundNameTable::getInstance()&&!audio->isCreated();
                        u8 original[312]{};
                        if(soundValid){
                            memcpy(original,raw,file.mLength);
                            // Stessa sequenza originale iniziale di AudNewAudSystem.
                            // Nessun clock, banco, note, musica o frame audio avviato.
                            auto* soundArena=NebulaArena::create(permanent);
                            SoundSystem::create(soundArena,AudParams::outputGain);
                            auto* soundArchive=new (soundArena,0) SoundArchive(soundArena);
                            soundArena->makeCurrent();
                            soundArchive->load("/AudioRes/SMR");
                            auto* engine=SoundEngine::get();
                            auto* soundTable=soundArchive->getSoundTable();
                            auto* names=SoundNameTable::getInstance();
                            const SoundID a(0,0,0),b(0,0,1),hole(0,0,2),seq(1,0,0),onlyName(2,0,0),missing(0,1,0);
                            auto soundOwned=[&](const void* at){return at&&NebulaArena::findFromRoot(const_cast<void*>(at))==soundArena;};
                            const auto* first=soundTable?soundTable->getData(a):nullptr;
                            const auto* second=soundTable?soundTable->getData(b):nullptr;
                            const auto* third=soundTable?soundTable->getData(seq):nullptr;
                            soundValid=soundOwned(engine)&&soundOwned(soundArchive)&&soundOwned(soundTable)&&soundOwned(names)&&
                                soundOwned(first)&&soundOwned(second)&&soundOwned(third)&&soundTable==SoundTable::getInstance()&&
                                soundArchive->getArena()==soundArena&&SoundMemory::arena()==soundArena&&
                                soundOwned(engine->mHostVoices)&&soundOwned(engine->mEffects)&&soundOwned(engine->mWaveBanks)&&
                                engine->mWaveBankCount==0&&engine->mFramesAsked==0&&engine->ring().sent()==1&&engine->applied()==0&&
                                !soundArchive->getEffectSource()&&soundTable->getTypeID(a)==0x50&&first->mIn==3&&first->mPriority==17&&
                                first->mVolume==80&&first->mAudibleSw==0x1234&&first->mSoundSw==0x5678&&!soundTable->getStreamPath(first)&&
                                second->mIn==1&&second->mAudibleSw==0x1122&&second->mSoundSw==0x3344&&!soundTable->getData(hole)&&
                                soundTable->getTypeID(hole)==0x50&&soundTable->getTypeID(missing)==0xff&&!soundTable->getData(onlyName)&&
                                soundTable->getTypeID(seq)==0x60&&third->mResource==0x2345&&third->mChordResource==0x6789&&third->mSoundSw==0xff00&&
                                names->getNumGroups_inSection(0)==1&&names->getNumItems_inGroup(0,0)==2&&names->getNumGroups_inSection(2)==1&&
                                names->getNumGroups_inSection(3)==-1&&names->getNumItems_inGroup(0,1)==-1&&
                                soundOwned(names->getName(a))&&!strcmp(names->getName(a),"SE_SY_X360_DIAG_A")&&!names->getName(b)&&
                                !names->getName(hole)&&soundOwned(names->getName(seq))&&!strcmp(names->getName(seq),"BG_X360_DIAG_B")&&
                                soundOwned(names->getName(onlyName))&&!strcmp(names->getName(onlyName),"ST_X360_DIAG_C")&&
                                static_cast<const void*>(first)!=static_cast<const u8*>(raw)+144&&!memcmp(raw,original,file.mLength);
                            if(soundValid){
                                AudSoundNameConverter converter;
                                SeqData data{};
                                soundValid=u32(converter.getSoundID("SE_SY_X360_DIAG_A"))==u32(a)&&
                                    u32(converter.getSoundID("BG_X360_DIAG_B"))==u32(seq)&&
                                    u32(converter.getSoundID("ST_X360_DIAG_C"))==u32(onlyName)&&
                                    !soundArchive->getSeqData(a,&data)&&!data.mFile&&!memcmp(raw,original,file.mLength);
                            }
                            sGameInitProbeStatus=probeSound(soundValid?0:1,this,raw,file.mLength);
                            // Nessun thread audio è partito: singleton e arena
                            // diagnostici possono essere rilasciati in sicurezza.
                            delete names;delete soundTable;delete soundArchive;
                            SoundEngine::sEngine=nullptr;SoundMemory::setArena(nullptr);
                            permanent->makeCurrent();NebulaArena::destroy(soundArena);
                            if(SoundEngine::get()||SoundMemory::arena()||SoundTable::getInstance()||SoundNameTable::getInstance()||
                               NebulaArena::findFromRoot(engine))sGameInitProbeStatus=16;
                        }else sGameInitProbeStatus=probeSound(1,this,raw,file.mLength);
                        GALAXY_ENTRY_TRACE("sound table pre-clock arena released");
                    }
#endif''')

def stage_engine(s):
    tag='    friend class GameSystem;'
    if tag in s:return s
    return one(s,'private:\n    SoundEngine() = default;','private:\n'+tag+'\n    SoundEngine() = default;')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tree',required=True,type=Path);a=p.parse_args();root=a.tree/'native/petari'
    for path,fn in ((root/'src/Game/System/GameSystem.cpp',stage_game),(root/'include/Game/Sound/SoundEngine.hpp',stage_engine)):
        s=path.read_text();new=fn(s)
        if fn(new)!=new:raise ValueError('Non-idempotent sound table gate')
        if new!=s:path.write_text(new)
    print('GALAXY_GAME_SOUND_TABLE_STAGE PASS')
if __name__=='__main__':main()
