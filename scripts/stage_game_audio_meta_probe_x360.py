#!/usr/bin/env python3
"""Stage terminal source-first speaker/ME/chord archive metadata gate (no clock)."""
from pathlib import Path
import argparse

def one(s,a,b):
    if s.count(a)!=1:raise ValueError('Audio metadata checkpoint anchor mismatch: '+repr(a[:100]))
    return s.replace(a,b,1)

def stage_game(s):
    mark='extern "C" int GalaxyGameAudioMetaCheckpoint'
    if mark in s:
        if s.count(mark)!=1:raise ValueError('Duplicate audio metadata hook')
        return s
    s=one(s,'extern "C" int GalaxyGameSoundTableCheckpoint', '''#if defined(GALAXY_NATIVE_GAME_AUDIO_META_TEST)
#include "Game/AudioLib/AudioMetadata360.hpp"
#include "Game/Speaker/SpkData.hpp"
#include "Game/RhythmLib/AudChordInfo.hpp"
#include "Game/RhythmLib/AudMePlayer.hpp"
extern "C" int GalaxyGameAudioMetaCheckpoint(int,const void*,const void* const*,const u32*) __attribute__((weak));
#endif
extern "C" int GalaxyGameSoundTableCheckpoint''')
    s=one(s,'    const auto probeSound=soundSlot;', '''    const auto probeSound=soundSlot;
#if defined(GALAXY_NATIVE_GAME_AUDIO_META_TEST)
    decltype(&GalaxyGameAudioMetaCheckpoint) volatile metaSlot=&GalaxyGameAudioMetaCheckpoint;
    const auto probeMeta=metaSlot;
#endif''')
    return one(s,'                        GALAXY_ENTRY_TRACE("sound table pre-clock arena released");', '''                        GALAXY_ENTRY_TRACE("sound table pre-clock arena released");
#if defined(GALAXY_NATIVE_GAME_AUDIO_META_TEST)
                        if(probeMeta){
                            namespace m=galaxy::x360::audio_meta;
                            // Il wrapper originale carica i veri archivi. Non
                            // crea AudSystem e non avvia il clock audio.
                            audio->receiveResourceForInitialize();
                            auto* speaker=audio->mSpkRes;
                            auto* me=audio->mMeArchive;
                            auto* chord=audio->mChordArchive;
                            bool metaValid=!sGameInitProbeStatus&&!audio->isCreated()&&!audio->mSeqArchive&&!audio->mRemixArchive&&
                                speaker&&me&&chord&&NebulaArena::findFromRoot(speaker)==audio->mSpeakerArena&&owned(me)&&owned(chord)&&
                                MR::getArchiveArena("/AudioRes/SpkRes/SpkRes")==audio->mSpeakerArena&&
                                MR::getArchiveArena("/AudioRes/Info/JaiMe")==permanent&&MR::getArchiveArena("/AudioRes/Info/JaiChord")==permanent&&
                                !SoundEngine::get()&&!SoundMemory::arena()&&!SoundTable::getInstance()&&!SoundNameTable::getInstance();
                            const void* raws[5]{};u32 sizes[5]{};
                            if(metaValid){
                                raws[0]=speaker->getResource(u32(0));raws[1]=speaker->getResource(u32(1));
                                raws[2]=me->getResource(u32(1));raws[3]=me->getResource(u32(0));raws[4]=chord->getResource(u32(0));
                                for(unsigned i=0;i<5;++i){
                                    const auto* archive=i<2?speaker:i<4?me:chord;
                                    if(raws[i])sizes[i]=archive->getResSize(raws[i]);
                                }
                                const auto* bct=static_cast<const u8*>(raws[0]);
                                const auto* csw=static_cast<const u8*>(raws[1]);
                                const auto* bmt=static_cast<const u8*>(raws[2]);
                                const auto* nmes=static_cast<const u8*>(raws[3]);
                                const auto* cit=static_cast<const u8*>(raws[4]);
                                m::WaveView view{};m::Named speakerView{},meView{};
                                metaValid=raws[0]&&raws[1]&&raws[2]&&raws[3]&&raws[4]&&
                                    NebulaArena::findFromRoot(const_cast<void*>(raws[0]))==audio->mSpeakerArena&&
                                    NebulaArena::findFromRoot(const_cast<void*>(raws[1]))==audio->mSpeakerArena&&
                                    owned(raws[2])&&owned(raws[3])&&owned(raws[4])&&
                                    m::silent_csw(csw,sizes[1],m::Order::Little,&view)&&view.count==2&&
                                    m::named(bct,sizes[0],m::Order::Little,m::Kind::Speaker,&speakerView,view.count)&&speakerView.count==2&&
                                    m::named(bmt,sizes[2],m::Order::Little,m::Kind::Me,&meView)&&meView.count==2&&
                                    m::empty_nmes(nmes,sizes[3],m::Order::Little)&&m::empty_cit(cit,sizes[4],m::Order::Little);
                                if(metaValid){
                                    // Copie native nell'arena del vero archivio.
                                    // I metodi originali leggono il record in posto;
                                    // non viene eseguito alcun programma ME.
                                    auto* bmtNative=static_cast<u8*>(NebulaArena::alloc(sizes[2],4,permanent));
                                    auto* nmesNative=static_cast<u8*>(NebulaArena::alloc(sizes[3],4,permanent));
                                    auto* citNative=static_cast<u8*>(NebulaArena::alloc(sizes[4],4,permanent));
                                    const auto order=galaxy::x360::nsnd::native_order();
                                    metaValid=bmtNative&&nmesNative&&citNative&&
                                        m::copy_named(bmt,sizes[2],bmtNative,sizes[2],m::Order::Little,order,m::Kind::Me)&&
                                        m::copy_empty_nmes(nmes,sizes[3],nmesNative,sizes[3],m::Order::Little,order)&&
                                        m::copy_empty_cit(cit,sizes[4],citNative,sizes[4],m::Order::Little,order);
                                    if(metaValid){
                                        SpkData spk(speaker);
                                        spk.loadTable(0);spk.loadWave(1);
                                        auto* t=spk.getSpkTable();
                                        const auto* p0=t->getParameters(0);const auto* p1=t->getParameters(1);
                                        const auto* w0=spk.getWave()->getWaveData(0);const auto* w1=spk.getWave()->getWaveData(1);
                                        AudMeMgr mgr(permanent);
                                        mgr.setMeTable(bmtNative);mgr.setMeSeq(nmesNative);
                                        AudChordInfo chordInfo;chordInfo.init(chord);
                                        metaValid=spk.isValid()&&t->mResourceCount==2&&t->mBase!=bct&&spk.getWave()->mResource!=csw&&
                                            NebulaArena::findFromRoot(const_cast<u8*>(t->mBase))==audio->mSpeakerArena&&
                                            NebulaArena::findFromRoot(spk.getWave()->mResource)==audio->mSpeakerArena&&
                                            p0->mWaveID==0&&p0->mReleaseTime==0x1234&&p0->mVolume==40&&
                                            p1->mWaveID==1&&p1->mReleaseTime==0x5678&&p1->mVolume==60&&
                                            !strcmp(t->getName(0),"X360_DIAG_SPK_A")&&!strcmp(t->getName(1),"X360_DIAG_SPK_B")&&
                                            w0!=w1&&w0->mSize==8&&w0->mLoopStartPos==0&&w0->mLoopEndPos==4&&
                                            w1->mSize==8&&w1->mLoopStartPos==0&&w1->mLoopEndPos==0&&
                                            mgr.mParams.mNumEntries==2&&mgr.mParams.mBase==bmtNative&&mgr.mMeSeq&&
                                            mgr.getPriority(0)==80&&mgr.getPriority(1)==82&&mgr.mParams.mParams[0].mFadeTime==0x2345&&
                                            mgr.mParams.mParams[1].mFadeTime==0x6789&&!strcmp(mgr.mParams.getName(0),"X360_DIAG_ME_A")&&
                                            !strcmp(mgr.mParams.getName(1),"X360_DIAG_ME_B")&&!mgr.getEntry(0)&&!mgr.getEntry(1)&&
                                            !mgr.isRequestedMe(0)&&AudMeMgr::getInstance()==&mgr&&AudChordInfo::getInstance()==&chordInfo&&
                                            owned(bmtNative)&&owned(nmesNative)&&owned(citNative)&&!SoundEngine::get();
                                        for(unsigned i=0;metaValid&&i<4;++i)metaValid=w0->mWave[i]==0&&w1->mWave[i]==0;
                                        NebulaArena::free(const_cast<u8*>(t->mBase),audio->mSpeakerArena);
                                        NebulaArena::free(spk.getWave()->mResource,audio->mSpeakerArena);
                                    }
                                    NebulaArena::free(bmtNative,permanent);NebulaArena::free(nmesNative,permanent);NebulaArena::free(citNative,permanent);
                                    metaValid=metaValid&&!AudMeMgr::getInstance()&&!AudChordInfo::getInstance();
                                }
                            }
                            sGameInitProbeStatus=probeMeta(metaValid?0:1,this,raws,sizes);
                            // Gli archivi originali rimangono registrati finché
                            // la distruzione delle rispettive arene li rilascia.
                            GALAXY_ENTRY_TRACE("audio metadata archives checked before any sound clock");
                        }
#endif''')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tree',required=True,type=Path);a=p.parse_args()
    f=a.tree/'native/petari/src/Game/System/GameSystem.cpp';s=f.read_text();new=stage_game(s)
    if stage_game(new)!=new:raise ValueError('Non-idempotent audio metadata stage')
    if new!=s:f.write_text(new)
    print('GALAXY_GAME_AUDIO_META_STAGE PASS')
if __name__=='__main__':main()
