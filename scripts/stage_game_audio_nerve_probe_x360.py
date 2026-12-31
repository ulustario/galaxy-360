#!/usr/bin/env python3
"""Exercise the original InitializeAudio and InitializeBootScene nerves without loading a scene."""
from pathlib import Path
import argparse

def one(s,a,b):
    if s.count(a)!=1: raise ValueError("Original audio nerve anchor mismatch: "+repr(a[:100]))
    return s.replace(a,b,1)

def stage(s):
    mark='extern "C" int GalaxyGameAudioNerveCheckpoint'
    if mark in s:
        if s.count(mark)!=1: raise ValueError("Duplicate original audio nerve hook")
        return s
    s=one(s,'extern "C" int GalaxyGameAudioInitCheckpoint',mark+'(int,const void*) __attribute__((weak));\nextern "C" int GalaxyGameAudioInitCheckpoint')
    s=one(s,'    const auto probeAudioInit=audioInitSlot;', '''    const auto probeAudioInit=audioInitSlot;
    decltype(&GalaxyGameAudioNerveCheckpoint) volatile audioNerveSlot=&GalaxyGameAudioNerveCheckpoint;
    const auto probeAudioNerve=audioNerveSlot;''')
    s=one(s,'''            controller->requestChangeScene();
            const auto* requested=controller->mNextNerve;''','''            const auto* preRequest=controller->mNextNerve;
            const auto preInitState=controller->mSceneInitializeState;
            controller->requestChangeScene();
            const auto* requested=controller->mNextNerve;''')
    s=one(s,'''                controller->mSpine->mCurrNerve==nerve&&controller->mSpine->mStep==1;
        }
        sGameInitProbeStatus=probeScene''','''                controller->mSpine->mCurrNerve==nerve&&controller->mSpine->mStep==1;
#if defined(GALAXY_NATIVE_GAME_AUDIO_INIT_TEST)
            if(probeAudioNerve){
                // Solo la richiesta diagnostica sintetica None precedente:
                // ripristinare esattamente il valore salvato prima del test.
                // La successiva richiesta Boot deve invece nascere dalla
                // vera seconda esecuzione del GameSystem spine.
                controller->mNextNerve=preRequest;
                controller->mSceneInitializeState=preInitState;
                valid=valid&&!controller->isExistRequest()&&!controller->mNextNerve;
            }
#endif
        }
        sGameInitProbeStatus=probeScene''')
    s=one(s,'''                                audio->createAudioSystem();
                                auto* system=audio->mAudSystem;''','''                                bool originalNerve=true;
                                if(probeAudioNerve){
                                    auto* controller=mSceneController;
                                    auto* save=mSequenceDirector->mSaveDataHandleSequence;
                                    auto* progress=mSequenceDirector->mGameSequenceProgress;
                                    const auto saveBefore=save->getNerveStep(),progressBefore=progress->getNerveStep();
                                    const auto* sceneNerve=controller->mSpine->mCurrNerve;
                                    const auto sceneStep=controller->mSpine->mStep;
                                    originalNerve=isNerve(GET_NERVE(GameSystem,GameSystemInitializeAudio))&&getNerveStep()==-1&&
                                        mSpine->mNextNerve==GET_NERVE(GameSystem,GameSystemInitializeAudio)&&
                                        !controller->isExistRequest()&&!controller->mScene&&!controller->mNextNerve&&
                                        controller->mCurrSceneControlInfo.mScene==SceneKind_None&&
                                        controller->mNextSceneControlInfo.mScene==SceneKind_None&&
                                        !Arenas::scene()&&!Arenas::sceneFiles();
                                    if(originalNerve){
                                        updateNerve(); // actual exeInitializeAudio, not direct create
                                        originalNerve=isNerve(GET_NERVE(GameSystem,GameSystemInitializeBootScene))&&
                                            getNerveStep()==0&&!mSpine->mNextNerve&&audio->isCreated()&&
                                            save->getNerveStep()==saveBefore+1&&progress->getNerveStep()==progressBefore+1&&
                                            !controller->isExistRequest()&&!controller->mScene;
                                    }
                                    if(originalNerve){
                                        updateNerve(); // actual exeInitializeBootScene, requests Boot
                                        originalNerve=isNerve(GET_NERVE(GameSystem,GameSystemInitializeBootScene))&&
                                            getNerveStep()==1&&!mSpine->mNextNerve&&
                                            save->getNerveStep()==saveBefore+2&&progress->getNerveStep()==progressBefore+2&&
                                            controller->mSpine->mCurrNerve==sceneNerve&&controller->mSpine->mStep==sceneStep&&
                                            controller->isExistRequest()&&controller->mNextNerve&&!controller->mScene&&
                                            controller->mCurrSceneControlInfo.mScene==SceneKind_None&&
                                            controller->mNextSceneControlInfo.mScene==SceneKind_Boot&&
                                            controller->isSceneInitializeState(SceneInitializeState_NotInit)&&
                                            !Arenas::scene()&&!Arenas::sceneFiles();
                                    }
                                    sGameInitProbeStatus=probeAudioNerve(originalNerve?0:1,this);
                                    originalNerve=originalNerve&&!sGameInitProbeStatus;
                                }else audio->createAudioSystem();
                                auto* system=audio->mAudSystem;''')
    s=one(s,'bool graph=audio->isCreated()&&system&&system==AudSystem::get()','bool graph=originalNerve&&audio->isCreated()&&system&&system==AudSystem::get()')
    return s

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--tree",required=True,type=Path);a=p.parse_args()
    f=a.tree/"native/petari/src/Game/System/GameSystem.cpp";s=f.read_text();new=stage(s)
    if stage(new)!=new:raise ValueError("Non-idempotent original audio nerve stage")
    if s!=new:f.write_text(new)
    print("GALAXY_GAME_AUDIO_NERVE_STAGE PASS")
