#!/usr/bin/env python3
"""Stage actual AudSystem creation/reset with a joined real diagnostic host clock."""
from pathlib import Path
import argparse

def one(s,a,b):
    if s.count(a)!=1:raise ValueError('Audio init checkpoint anchor mismatch: '+repr(a[:100]))
    return s.replace(a,b,1)

def stage_game(s):
    mark='extern "C" int GalaxyGameAudioInitCheckpoint'
    if mark in s:
        if s.count(mark)!=1:raise ValueError('Duplicate audio init hook')
        return s
    s=one(s,'extern "C" int GalaxyGameAudioMetaCheckpoint', '''#if defined(GALAXY_NATIVE_GAME_AUDIO_INIT_TEST)
#include "Game/AudioLib/AudSystem.hpp"
#include "Game/AudioLib/AudSoundInfo.hpp"
#include "Game/AudioLib/AudMeNameConverter.hpp"
#include "Game/AudioLib/CSSoundNameConverter.hpp"
#include "Game/Speaker/SpkSystem.hpp"
#include "Game/RhythmLib/AudRhythmMeSystem.hpp"
extern "C" int GalaxyGameAudioInitCheckpoint(int,const void*,u32) __attribute__((weak));
extern "C" int GalaxyHostStartAudioClockProbe() __attribute__((weak));
extern "C" int GalaxyHostWaitAudioClockProgress(u32,u32*) __attribute__((weak));
extern "C" int GalaxyHostJoinAudioClockProbe(int,u32*) __attribute__((weak));
#endif
extern "C" int GalaxyGameAudioMetaCheckpoint''')
    s=one(s,'    const auto probeMeta=metaSlot;', '''    const auto probeMeta=metaSlot;
#if defined(GALAXY_NATIVE_GAME_AUDIO_INIT_TEST)
    decltype(&GalaxyGameAudioInitCheckpoint) volatile audioInitSlot=&GalaxyGameAudioInitCheckpoint;
    decltype(&GalaxyHostStartAudioClockProbe) volatile clockStartSlot=&GalaxyHostStartAudioClockProbe;
    decltype(&GalaxyHostWaitAudioClockProgress) volatile clockWaitSlot=&GalaxyHostWaitAudioClockProgress;
    decltype(&GalaxyHostJoinAudioClockProbe) volatile clockJoinSlot=&GalaxyHostJoinAudioClockProbe;
    const auto probeAudioInit=audioInitSlot;
    const auto startAudioClock=clockStartSlot;
    const auto waitAudioClock=clockWaitSlot;
    const auto joinAudioClock=clockJoinSlot;
#endif''')
    return one(s,'''                            GALAXY_ENTRY_TRACE("audio metadata archives checked before any sound clock");
                        }
#endif''','''                            GALAXY_ENTRY_TRACE("audio metadata archives checked before any sound clock");
                        }
#endif
#if defined(GALAXY_NATIVE_GAME_AUDIO_INIT_TEST)
                        if(probeAudioInit){
                            u32 ticks=0;
                            bool started=false;
                            bool audioValid=!sGameInitProbeStatus&&startAudioClock&&waitAudioClock&&joinAudioClock&&
                                !SoundEngine::get()&&!SoundMemory::arena()&&!AudSystem::get()&&!audio->isCreated()&&!probeMeta;
                            if(audioValid){started=startAudioClock()==0;audioValid=started;}
                            if(audioValid){
                                // Intera chiamata originale: monta risorse vuote/silenziose,
                                // crea il vero AudSystem e avvia il clock host.
                                audio->createAudioSystem();
                                auto* system=audio->mAudSystem;
                                auto* soundArena=SoundMemory::arena();
                                auto* engine=SoundEngine::get();
                                const auto ownedSound=[&](const void* at){return at&&soundArena&&NebulaArena::findFromRoot(const_cast<void*>(at))==soundArena;};
                                const auto* rootArena=NebulaArena::root();
                                const auto rooted=[&](const void* at){return at&&NebulaArena::findFromRoot(const_cast<void*>(at))==rootArena;};
                                auto* names=AudSingletonHolder<AudSoundNameConverter>::get();
                                auto* meNames=AudSingletonHolder<AudMeNameConverter>::get();
                                auto* csNames=AudSingletonHolder<CSSoundNameConverter>::get();
                                bool graph=audio->isCreated()&&system&&system==AudSystem::get()&&engine&&soundArena&&soundArena!=permanent&&
                                    ownedSound(system)&&ownedSound(system->mSoundArchive)&&ownedSound(engine)&&ownedSound(system->mSoundObjHolder)&&
                                    ownedSound(system->mSystemSeObject)&&ownedSound(system->mAtmosphereSeObject)&&ownedSound(system->mSystemMeObject)&&
                                    ownedSound(system->mSceneMgr)&&ownedSound(system->mRhythmMeSystem)&&ownedSound(system->mRhythmMeSystem->mMeMgr)&&
                                    ownedSound(system->mRemixMgr)&&ownedSound(system->mAudEffector)&&ownedSound(system->mVolumeController)&&
                                    ownedSound(system->mLimitedSoundInfo)&&ownedSound(system->mSpkSystem)&&ownedSound(system->mSpkSystem->mData)&&
                                    ownedSound(system->mSpkSystem->mSoundHolder)&&rooted(names)&&rooted(meNames)&&rooted(csNames)&&
                                    audio->mChordArchive&&audio->mMeArchive&&audio->mSpkRes&&!audio->mSeqArchive&&!audio->mRemixArchive&&
                                    owned(audio->mChordArchive)&&owned(audio->mMeArchive)&&
                                    NebulaArena::findFromRoot(audio->mSpkRes)==audio->mSpeakerArena;
                                if(graph){
                                    auto* me=system->mRhythmMeSystem->mMeMgr;
                                    auto* spk=system->mSpkSystem->mData;
                                    auto* table=spk->getSpkTable();
                                    auto* waves=static_cast<const u8*>(spk->getWave()->mResource);
                                    namespace m=galaxy::x360::audio_meta;
                                    const auto* rawBct=static_cast<const u8*>(audio->mSpkRes->getResource(u32(0)));
                                    const auto* rawCsw=static_cast<const u8*>(audio->mSpkRes->getResource(u32(1)));
                                    const auto* rawBmt=static_cast<const u8*>(audio->mMeArchive->getResource(u32(1)));
                                    const auto* rawNmes=static_cast<const u8*>(audio->mMeArchive->getResource(u32(0)));
                                    const auto* rawCit=static_cast<const u8*>(audio->mChordArchive->getResource(u32(0)));
                                    m::Named bctView{},bmtView{};m::WaveView cswView{};
                                    graph=rawBct&&rawCsw&&rawBmt&&rawNmes&&rawCit&&table->mBase!=rawBct&&waves!=rawCsw&&
                                        me->mParams.mBase!=rawBmt&&static_cast<const void*>(me->mMeSeq)!=rawNmes&&
                                        m::named(rawBct,audio->mSpkRes->getResSize(rawBct),m::Order::Little,m::Kind::Speaker,&bctView,0)&&!bctView.count&&
                                        m::silent_csw(rawCsw,audio->mSpkRes->getResSize(rawCsw),m::Order::Little,&cswView)&&!cswView.count&&
                                        m::named(rawBmt,audio->mMeArchive->getResSize(rawBmt),m::Order::Little,m::Kind::Me,&bmtView)&&!bmtView.count&&
                                        m::empty_nmes(rawNmes,audio->mMeArchive->getResSize(rawNmes),m::Order::Little)&&
                                        m::empty_cit(rawCit,audio->mChordArchive->getResSize(rawCit),m::Order::Little)&&
                                        system->mSoundArchive->getArena()==soundArena&&system->getNumActiveSounds()==0&&
                                        engine->voices().used()==0&&engine->mWaveBankCount==0&&me->mParams.mNumEntries==0&&
                                        me->mMeSeq&&!me->getEntry(0)&&spk->isValid()&&table->mResourceCount==0&&waves&&
                                        !galaxy::x360::nsnd::u32(waves+4,galaxy::x360::nsnd::native_order())&&
                                        u32(names->getSoundID("SE_SY_X360_DIAG_A"))==0&&!system->mIsReset;
                                }
                                const auto waitUntil=[&](auto pred){
                                    const u64 begin=pHost->clock_ns(pHost->user);
                                    while(!pred()){
                                        if(waitAudioClock(ticks,&ticks)!=0||pHost->clock_ns(pHost->user)-begin>5000000000ull)return false;
                                    }
                                    return true;
                                };
                                // Aspettare l'applicazione dei comandi realmente
                                // inviati prima di richiedere il reset stock.
                                audioValid=graph&&waitUntil([&]{return ticks>0&&engine->applied()>=engine->ring().sent();});
                                if(audioValid){
                                    audio->movement();
                                    audioValid=engine->voices().used()==0&&system->getNumActiveSounds()==0;
                                }
                                if(audioValid){
                                    audio->prepareReset();
                                    audio->requestReset(true);
                                    audioValid=system->mIsResetReady&&system->mIsReset&&system->mStopClock&&
                                        waitUntil([&]{return audio->isResetDone();});
                                }
                                // In ogni caso il worker viene terminato e joinato
                                // prima di accedere alla proprietà del sound arena.
                                const int joined=joinAudioClock(audioValid?1:0,&ticks);
                                audioValid=audioValid&&!joined&&ticks>=70&&engine->applied()==engine->ring().sent()&&
                                    !engine->voices().used()&&audio->isResetDone();
                                sGameInitProbeStatus=probeAudioInit(audioValid?0:1,this,ticks);
                                // Le strutture originali vivono per l'intera
                                // partita: questa prova terminale azzera i
                                // singleton e libera le vere arene solo DOPO join.
                                // ArenaOwned del suono (AudSoundObject) usa ancora
                                // AudSystem/holder nel distruttore originale. Quindi
                                // distruggere il sound arena con i singleton validi,
                                // dopo STOP/join; azzerare subito dopo i puntatori.
                                if(soundArena){SoundMemory::collect();permanent->makeCurrent();NebulaArena::destroy(soundArena);}
                                delete names;delete meNames;delete csNames;
                                AudSingletonHolder<AudSoundNameConverter>::sInstance=nullptr;
                                AudSingletonHolder<AudMeNameConverter>::sInstance=nullptr;
                                AudSingletonHolder<CSSoundNameConverter>::sInstance=nullptr;
                                SoundGlobal<SoundTable>::sInstance=nullptr;
                                SoundGlobal<SoundNameTable>::sInstance=nullptr;
                                SoundGlobal<StdSoundInfo>::sInstance=nullptr;
                                SoundGlobal<SoundStarter>::sInstance=nullptr;
                                SoundGlobal<EffectManager>::sInstance=nullptr;
                                SoundGlobal<SequenceManager>::sInstance=nullptr;
                                SoundGlobal<StreamManager>::sInstance=nullptr;
                                SoundGlobal<AudRhythmMeSystem>::sInstance=nullptr;
                                SoundGlobal<AudChordInfo>::sInstance=nullptr;
                                SoundGlobal<AudMeMgr>::sInstance=nullptr;
                                SoundGlobal<SpkSystem>::sInstance=nullptr;
                                SoundGlobal<SpkSoundHolder>::sInstance=nullptr;
                                AudSystem::msBasic=nullptr;audio->mAudSystem=nullptr;
                                SoundEngine::sEngine=nullptr;SoundMemory::setArena(nullptr);
                                if(SoundEngine::get()||SoundMemory::arena()||audio->isCreated()||AudSystem::get()||NebulaArena::findFromRoot(engine))
                                    sGameInitProbeStatus=17;
                            }else{
                                if(started)joinAudioClock(0,&ticks);
                                sGameInitProbeStatus=probeAudioInit(1,this,ticks);
                            }
                            GALAXY_ENTRY_TRACE("joined original audio reset and released sound arena");
                        }
#endif''')

def stage_singleton(s):
    old='''class AudSingletonHolder {'''
    i=s.index(old);head=s[:i];tail=s[i:]
    tag='    friend class GameSystem;'
    if tag in tail:return s
    return head+one(tail,'private:\n    static T* sInstance;','private:\n'+tag+'\n    static T* sInstance;')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tree',required=True,type=Path);a=p.parse_args();root=a.tree/'native/petari'
    for f,fn in ((root/'src/Game/System/GameSystem.cpp',stage_game),(root/'include/Game/Util/SingletonHolder.hpp',stage_singleton)):
        s=f.read_text();new=fn(s)
        if fn(new)!=new:raise ValueError('Non-idempotent full audio init stage')
        if new!=s:f.write_text(new)
    print('GALAXY_GAME_AUDIO_INIT_STAGE PASS')
if __name__=='__main__':main()
