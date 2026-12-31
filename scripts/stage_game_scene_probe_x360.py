#!/usr/bin/env python3
"""Stage an opt-in checkpoint after real Frame defaults and scene-controller construction."""
from pathlib import Path
import argparse

def one(text,old,new):
    if text.count(old)!=1:
        raise ValueError("Game scene controller anchor changed: "+repr(old[:100]))
    return text.replace(old,new,1)

def stage(text):
    marker='extern "C" int GalaxyGameSceneCheckpoint'
    if marker in text:
        if text.count(marker)!=1:
            raise ValueError("Duplicate scene controller gate")
        return text
    text=one(text,'#include "Game/Util/SceneUtil.hpp"\nextern "C" int GalaxyGameSequenceCheckpoint',
        '#include "Game/Util/SceneUtil.hpp"\n#include "Game/Scene/IntermissionScene.hpp"\n#include "Game/Scene/ScenarioSelectScene.hpp"\n'
        'extern "C" int GalaxyGameSceneCheckpoint(int,const void*,const void*,u32) __attribute__((weak));\n'
        'extern "C" int GalaxyGameSequenceCheckpoint')
    text=one(text,'    const auto probeSequence=sequenceSlot;',
        '    const auto probeSequence=sequenceSlot;\n'
        '    decltype(&GalaxyGameSceneCheckpoint) volatile sceneSlot=&GalaxyGameSceneCheckpoint;\n'
        '    const auto probeScene=sceneSlot;')
    # Keep the actual original statements below untouched. Share only the
    # test-only release of the previously verified sequence graph when the
    # new scene controller gate continues through them.
    first='        if(graph){\n            // Nessun distruttore completo'
    last='        return;\n    }\n#endif\n    Frame::initDefaults();'
    if text.count(first)!=1 or text.count(last)!=1:
        raise ValueError("Sequence cleanup anchor changed")
    start=text.index(first)
    end=text.index(last,start)
    cleanup=text[start:end]
    if not cleanup.endswith('        GALAXY_ENTRY_TRACE("sequence owned graph released");\n'):
        raise ValueError("Sequence cleanup body changed")
    release='''    auto releaseSequenceGraph=[&](bool graph){
        auto* permanent=Arenas::permanent();
        auto* seq=mSequenceDirector;
        auto* save=graph?seq->mSaveDataHandleSequence:nullptr;
        auto* progress=graph?seq->mGameSequenceProgress:nullptr;
        auto* temp=graph?seq->mGameDataTemporaryInGalaxy:nullptr;
        auto* pointer=graph?progress->mStarPointerOnOffController:nullptr;
        auto* story=graph?progress->mStorySequenceExecutor:nullptr;
        auto* finding=graph?progress->mFindingLuigiEventScheduler:nullptr;
        auto* luigi=graph?progress->mLuigiLeftSupplier:nullptr;
        auto* list=mObjHolder->mObjHolder;
'''+cleanup+'''    };
'''
    text=text[:start]+'''        if(!probeScene||sGameInitProbeStatus){
            releaseSequenceGraph(graph);
            return;
        }
        GALAXY_ENTRY_TRACE("sequence validated/scene begin");
'''+text[end+len('        return;\n'):]
    text=one(text,'''    mSequenceDirector = new GameSequenceDirector();
#if defined(GALAXY_NATIVE_GAME_ENTRY_TEST)
    if(probeFont && probeSequence && probeComplete){''','''    mSequenceDirector = new GameSequenceDirector();
#if defined(GALAXY_NATIVE_GAME_ENTRY_TEST)
'''+release+'''    if(probeFont && probeSequence && probeComplete){''')
    text=one(text,'''    mSceneController = new GameSystemSceneController();
    mObjHolder->init();''','''    mSceneController = new GameSystemSceneController();
#if defined(GALAXY_NATIVE_GAME_ENTRY_TEST)
    if(probeFont && probeSequence && probeScene && probeComplete){
        // I due passi originali sopra sono stati eseguiti senza asset
        // nuovi; init() dell'holder e le risorse messaggi sono ancora fuori.
        auto* permanent=Arenas::permanent();
        auto* controller=mSceneController;
        const void* ownedPointers[7]{};
        u32 ownedCount=0;
        auto owned=[&](const void* at){
            if(!at||ownedCount>=7||NebulaArena::findFromRoot(const_cast<void*>(at))!=permanent)return false;
            for(u32 i=0;i<ownedCount;++i)if(ownedPointers[i]==at)return false;
            ownedPointers[ownedCount++]=at;
            return true;
        };
        bool graph=owned(controller)&&owned(controller->mCurrSceneControlInfo.mStartIdInfo)&&
            owned(controller->mNextSceneControlInfo.mStartIdInfo)&&owned(controller->mObjHolder)&&
            owned(controller->mSpine)&&owned(controller->mIntermissionScene)&&owned(controller->mScenarioSelectScene);
        auto* intermission=graph?controller->mIntermissionScene:nullptr;
        auto* scenario=graph?controller->mScenarioSelectScene:nullptr;
        f32 viewport[6],projection[7],scissor[4];
        Frame::getViewportv(viewport);Frame::getProjectionv(projection);
        Frame::getScissor(&scissor[0],&scissor[1],&scissor[2],&scissor[3]);
        const f32 expectedViewport[]={0,0,1,1,0,1},expectedProjection[]={1,0,1,0,-1,-2,0},expectedScissor[]={0,0,1,1};
        bool valid=graph&&ownedCount==7&&NebulaArena::current()==permanent&&
            !memcmp(viewport,expectedViewport,sizeof(viewport))&&
            !memcmp(projection,expectedProjection,sizeof(projection))&&
            !memcmp(scissor,expectedScissor,sizeof(scissor))&&mSequenceDirector&&mFontHolder&&
            !mObjHolder->mAudioSystem&&!mObjHolder->mMessageHolder&&!mErrorWatcher&&!mHomeButtonLayout&&!mSystemWipeHolder&&
            controller->mSpine->mExecutor==controller&&controller->mSpine->mCurrNerve&&
            !controller->mSpine->mNextNerve&&!controller->mSpine->mStateKeeper&&controller->mSpine->mStep==0&&
            !controller->mNextNerve&&!controller->mIsResetProcessing&&!controller->mScenarioParser&&!controller->mScene&&
            !controller->mSceneInitializeHeld&&!controller->mSceneInitializeDone&&
            controller->isSceneInitializeState(SceneInitializeState_NotInit)&&controller->isSameAtNextSceneAndStage()&&
            !controller->isExistRequest()&&!controller->isReadyToStartScene()&&!controller->isExistSceneObjHolder()&&
            controller->getCurrentSceneForExecute()==intermission&&
            controller->getCurrentScenarioNo()==1&&controller->getCurrentSelectedScenarioNo()==1&&
            controller->mCurrSceneControlInfo.mScene==SceneKind_None&&controller->mNextSceneControlInfo.mScene==SceneKind_None&&
            !strcmp(controller->mCurrSceneControlInfo.mStage,"")&&!strcmp(controller->mNextSceneControlInfo.mStage,"")&&
            *controller->mCurrSceneControlInfo.mStartIdInfo==MR::getInitializeStartIdInfo()&&
            *controller->mNextSceneControlInfo.mStartIdInfo==MR::getInitializeStartIdInfo()&&
            !intermission->mSpine&&!intermission->mListExecutor&&!intermission->mSceneObjHolder&&
            !scenario->mSpine&&!scenario->mListExecutor&&!scenario->mSceneObjHolder&&!scenario->isActive()&&
            !scenario->mIsInitialized&&!scenario->mIsBackground&&!scenario->mIsCanceled&&
            !scenario->mScenarioLayout&&!scenario->mCinemaFrame&&!scenario->mIsResetRequested&&
            !scenario->mEffectSystem&&!scenario->mCameraContext&&
            !controller->mObjHolder->find("StorySequenceExecutor")&&
            mObjHolder->mObjHolder->find("StorySequenceExecutor")&&mObjHolder->mObjHolder->find("Save");
        if(valid){
            // Primo tick NotInitialized: il vero spine invoca
            // IntermissionScene::setCurrentSceneControllerState.
            const auto* nerve=controller->mSpine->mCurrNerve;
            controller->checkRequestAndChangeScene();
            const PlacementId id(17,23);
            controller->mNextSceneControlInfo.setStartIdInfo(id);
            valid=controller->mSpine->mStep==1&&controller->mSpine->mCurrNerve==nerve&&
                !controller->mNextNerve&&!strcmp(intermission->mState.c_str(),"[system setup]")&&
                *controller->mNextSceneControlInfo.mStartIdInfo==id&&
                *controller->mCurrSceneControlInfo.mStartIdInfo==MR::getInitializeStartIdInfo();
            controller->mNextSceneControlInfo.setStartIdInfo(MR::getInitializeStartIdInfo());
            // Preparare una richiesta e ripeterla deve lasciare la
            // medesima coda. Non eseguire il tick che carica la scena.
            controller->requestChangeScene();
            const auto* requested=controller->mNextNerve;
            controller->requestChangeScene();
            valid=valid&&requested&&controller->mNextNerve==requested&&controller->isExistRequest()&&
                controller->mSpine->mCurrNerve==nerve&&controller->mSpine->mStep==1;
        }
        sGameInitProbeStatus=probeScene(valid?0:1,this,controller,ownedCount);
        if(graph){
            const auto address=reinterpret_cast<uintptr_t>(controller);
            // Sono oggetti permanenti senza distruttore aggregato;
            // questo terminatore libera prima i loro figli originali.
            delete scenario;delete intermission;delete controller->mSpine;
            delete controller->mObjHolder;
            delete controller->mNextSceneControlInfo.mStartIdInfo;
            delete controller->mCurrSceneControlInfo.mStartIdInfo;
            delete controller;mSceneController=nullptr;
            void* recycled=permanent->alloc(sizeof(GameSystemSceneController),4);
            if(reinterpret_cast<uintptr_t>(recycled)!=address)sGameInitProbeStatus=14;
            permanent->free(recycled);
        }
        releaseSequenceGraph(true);
        GALAXY_ENTRY_TRACE("scene controller graph released");
        return;
    }
#endif
    mObjHolder->init();''')
    return text

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tree",required=True,type=Path)
    a=parser.parse_args()
    file=a.tree/"native/petari/src/Game/System/GameSystem.cpp"
    text=file.read_text(encoding="utf-8")
    out=stage(text)
    if stage(out)!=out:raise ValueError("Non-idempotent scene controller stage")
    if out!=text:file.write_text(out,encoding="utf-8")
    print("GALAXY_NATIVE_GAME_SCENE_STAGE PASS")

if __name__=="__main__":main()
