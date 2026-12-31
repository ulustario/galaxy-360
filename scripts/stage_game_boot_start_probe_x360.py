#!/usr/bin/env python3
"""Stage actual Boot scene start and system archive request, without loading the archive."""
from pathlib import Path
import argparse

def one(s,a,b):
    if s.count(a)!=1: raise ValueError("Original Boot start anchor mismatch: "+repr(a[:100]))
    return s.replace(a,b,1)

def stage(s):
    mark='extern "C" int GalaxyGameBootStartCheckpoint'
    if mark in s:
        if s.count(mark)!=1: raise ValueError("Duplicate Boot start hook")
        return s
    s=one(s,'extern "C" int GalaxyGameBootSceneCheckpoint',mark+'(int,const void*) __attribute__((weak));\nextern "C" int GalaxyGameBootSceneCheckpoint')
    s=one(s,'    const auto probeBootScene=bootSceneSlot;', '''    const auto probeBootScene=bootSceneSlot;
    decltype(&GalaxyGameBootStartCheckpoint) volatile bootStartSlot=&GalaxyGameBootStartCheckpoint;
    const auto probeBootStart=bootStartSlot;''')
    s=one(s,'                                        const int loadStatus=probeBootScene(loaded?0:1,this,0,count);','''                                        const int loadStatus=probeBootScene(loaded?0:1,this,0,count);
                                        if(probeBootStart&&loaded&&!loadStatus){
                                            const auto* progressNerve=progress->mSpine->mCurrNerve;
                                            const auto* waitNerve=scene->mSpine->mCurrNerve;
                                            updateNerve(); // progress Booting -> Boot (actual code)
                                            bool started=progress->mSpine->mCurrNerve!=progressNerve&&progress->getNerveStep()==0&&
                                                isNerve(GET_NERVE(GameSystem,GameSystemInitializeBootScene))&&!mIsExecuteLoadSystemArchive;
                                            if(started){
                                                // Actual exeBoot starts the original scene and requests the system archive.
                                                updateNerve();
                                                started=isNerve(GET_NERVE(GameSystem,GameSystemLoadSystemArchive))&&getNerveStep()==0&&
                                                    mIsExecuteLoadSystemArchive&&!isDoneLoadSystemArchive()&&
                                                    controller->mNextNerve&&!mSystemWipeHolder&&scene->getNerveStep()==0&&
                                                    NebulaArena::current()==permanent&&
                                                    SingletonHolder<NameObjRegister>::get()->mHolder==mObjHolder->mObjHolder;
                                            }
                                            if(started){
                                                // Only controller: another GameSystem spine tick would load system archive.
                                                controller->checkRequestAndChangeScene();
                                                controller->updateScene();
                                                started=!controller->mNextNerve&&controller->getCurrentSceneForExecute()==scene&&
                                                    scene->mSpine->mCurrNerve==waitNerve&&scene->getNerveStep()==1&&scene->isBeforeTitle()&&
                                                    !isDoneLoadSystemArchive()&&!mSystemWipeHolder&&!mObjHolder->mParticleResHolder;
                                            }
                                            const int startStatus=probeBootStart(started?0:1,this);
                                            loaded=loaded&&started&&!startStatus;
                                        }''')
    return s

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--tree",required=True,type=Path);a=p.parse_args()
    f=a.tree/"native/petari/src/Game/System/GameSystem.cpp";s=f.read_text();new=stage(s)
    if stage(new)!=new:raise ValueError("Non-idempotent original Boot start stage")
    if s!=new:f.write_text(new)
    print("GALAXY_GAME_BOOT_START_STAGE PASS")
