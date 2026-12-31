#!/usr/bin/env python3
"""Stage original BootScene construction, ready graph and stock teardown checkpoint."""
from pathlib import Path
import argparse

def one(s,a,b):
    if s.count(a)!=1: raise ValueError("Original BootScene anchor mismatch: "+repr(a[:100]))
    return s.replace(a,b,1)

def stage(s):
    mark='extern "C" int GalaxyGameBootSceneCheckpoint'
    if mark in s:
        if s.count(mark)!=1: raise ValueError("Duplicate BootScene hook")
        return s
    s=one(s,'#include "Game/AudioLib/AudSystem.hpp"','#include "Game/Scene/BootScene.hpp"\n#include "Game/AudioLib/AudSystem.hpp"')
    s=one(s,'extern "C" int GalaxyGameAudioNerveCheckpoint',mark+'(int,const void*,u32,u32) __attribute__((weak));\nextern "C" int GalaxyGameAudioNerveCheckpoint')
    s=one(s,'    const auto probeAudioNerve=audioNerveSlot;', '''    const auto probeAudioNerve=audioNerveSlot;
    decltype(&GalaxyGameBootSceneCheckpoint) volatile bootSceneSlot=&GalaxyGameBootSceneCheckpoint;
    const auto probeBootScene=bootSceneSlot;''')
    s=one(s,'                                    originalNerve=originalNerve&&!sGameInitProbeStatus;', '''                                    originalNerve=originalNerve&&!sGameInitProbeStatus;
                                    if(probeBootScene&&originalNerve){
                                        // Richiesta Boot dal vero spine appena sopra:
                                        // controller stock esegue WaitDrawDone, ChoosePlayerVoices,
                                        // initializeScene, InvalidateSystemWipe, Ready.
                                        controller->checkRequestAndChangeScene();
                                        auto* scene=static_cast<BootScene*>(controller->mScene);
                                        auto* sceneArena=Arenas::scene();
                                        auto* filesArena=Arenas::sceneFiles();
                                        auto belongs=[&](const void* at){return at&&sceneArena&&NebulaArena::findFromRoot(const_cast<void*>(at))==sceneArena;};
                                        bool loaded=scene&&sceneArena&&filesArena&&sceneArena!=filesArena&&
                                            controller->mCurrSceneControlInfo.mScene==SceneKind_Boot&&
                                            controller->mNextSceneControlInfo.mScene==SceneKind_None&&
                                            !controller->isExistRequest()&&!controller->mNextNerve&&controller->isReadyToStartScene()&&
                                            controller->isSceneInitializeState(SceneInitializeState_End)&&controller->mSceneInitializeDone&&
                                            belongs(scene)&&belongs(scene->mSpine)&&belongs(scene->mListExecutor)&&belongs(scene->mSceneObjHolder)&&
                                            scene->isBeforeTitle()&&scene->getNerveStep()==0&&!mIsExecuteLoadSystemArchive&&!mSystemWipeHolder;
                                        const int ids[]={SceneObj_NameObjExecuteHolder,SceneObj_StopSceneController,
                                            SceneObj_SceneNameObjMovementController,SceneObj_CameraContext,SceneObj_NameObjGroup};
                                        u32 count=0;
                                        for(int id:ids)if(loaded&&scene->mSceneObjHolder->isExist(id)&&belongs(scene->mSceneObjHolder->getObj(id)))++count;
                                        loaded=loaded&&count==5;
                                        const int loadStatus=probeBootScene(loaded?0:1,this,0,count);
                                        const auto releasedAddress=reinterpret_cast<uintptr_t>(scene);
                                        if(scene)controller->destroyScene(); // stock scene/resource holder/arena ownership
                                        const bool released=scene&&!controller->mScene&&!Arenas::scene()&&!Arenas::sceneFiles()&&
                                            Arenas::game()&&!NebulaArena::findFromRoot(reinterpret_cast<void*>(releasedAddress));
                                        const int releaseStatus=probeBootScene(released?0:1,this,1,count);
                                        originalNerve=originalNerve&&loaded&&!loadStatus&&released&&!releaseStatus;
                                    }''')
    return s

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--tree",required=True,type=Path);a=p.parse_args()
    f=a.tree/"native/petari/src/Game/System/GameSystem.cpp";s=f.read_text();new=stage(s)
    if stage(new)!=new:raise ValueError("Non-idempotent original BootScene stage")
    if s!=new:f.write_text(new)
    print("GALAXY_GAME_BOOT_SCENE_STAGE PASS")
