#!/usr/bin/env python3
"""Stage a terminal test of the actual GameSystem sequence constructor after NFNT."""
from pathlib import Path
import argparse

def one(text,old,new):
    if text.count(old)!=1:
        raise ValueError("Game sequence anchor changed: "+repr(old[:100]))
    return text.replace(old,new,1)

def stage(text):
    marker='extern "C" int GalaxyGameSequenceCheckpoint'
    if marker in text:
        if text.count(marker)!=1: raise ValueError("Duplicate sequence gate")
        return text
    text=one(text,'#include "Game/Ui/ResFont.hpp"','''#include "Game/Ui/ResFont.hpp"
#include "Game/System/SaveDataHandleSequence.hpp"
#include "Game/System/GameSequenceProgress.hpp"
#include "Game/System/GameDataTemporaryInGalaxy.hpp"
#include "Game/System/StarPointerOnOffController.hpp"
#include "Game/System/StorySequenceExecutor.hpp"
#include "Game/System/FindingLuigiEventScheduler.hpp"
#include "Game/System/LuigiLeftSupplier.hpp"
#include "Game/System/AlreadyDoneFlagInGalaxy.hpp"
#include "Game/Util/PlacementId.hpp"
#include "Game/Util/SceneUtil.hpp"
extern "C" int GalaxyGameSequenceCheckpoint(int,const void*,const void*,u32) __attribute__((weak));''')
    text=one(text,'''    mFontHolder->createFontFromEmbeddedData();
#if defined(GALAXY_NATIVE_GAME_ENTRY_TEST)
    if(probeFont && probeComplete){''','''    mFontHolder->createFontFromEmbeddedData();
#if defined(GALAXY_NATIVE_GAME_ENTRY_TEST)
    decltype(&GalaxyGameSequenceCheckpoint) volatile sequenceSlot=&GalaxyGameSequenceCheckpoint;
    const auto probeSequence=sequenceSlot;
    u32 probeFontSize=0;
    auto releaseBootFont=[&](Ui::ResFont* f){
        if(!f)return;
        auto* permanent=Arenas::permanent();
        const auto at=reinterpret_cast<uintptr_t>(f->GetFile());
        f->RemoveResource();
        if(f->GetFile()||f->GetTables().pSheets||f->GetTables().pGlyphs||
           f->GetTables().pPages||f->GetTables().pPageBlocks)sGameInitProbeStatus=8;
        if(at){
            void* reused=permanent->alloc(probeFontSize,32);
            if(reinterpret_cast<uintptr_t>(reused)!=at)sGameInitProbeStatus=9;
            permanent->free(reused);
        }
        delete f;
    };
    auto releaseBootFontAndArchive=[&](){
        auto* permanent=Arenas::permanent();
        releaseBootFont(mFontHolder->mEmbeddedMessageFont);
        mFontHolder->mEmbeddedMessageFont=nullptr;
        delete mFontHolder->mEmbeddedFontFolder;mFontHolder->mEmbeddedFontFolder=nullptr;
        delete mFontHolder;mFontHolder=nullptr;
        auto* reg=SingletonHolder<NameObjRegister>::get();
        auto* list=mObjHolder->mObjHolder;
        if(reg)reg->setCurrentHolder(nullptr);
        delete list;mObjHolder->mObjHolder=nullptr;
        delete reg;delete mObjHolder;mObjHolder=nullptr;
        GameAssets::unloadArena(permanent);
        if(GameAssets::findArchive("ErrorMessageArchive",nullptr))sGameInitProbeStatus=6;
    };
    if(probeFont && probeComplete){''')
    text=one(text,'''        const u32 size=raw?folder->getResSize(raw):0;''','''        const u32 size=raw?folder->getResSize(raw):0;
        probeFontSize=size;''')
    start=text.index('        // Il buffer della seconda copia e quello del font originale devono')
    end=text.index('\n    }\n#endif\n    initNerve(GET_NERVE(GameSystem, GameSystemInitializeAudio));',start)
    text=text[:start]+'''        // Solo la nuova variante prosegue quando tutte le prove font
        // sono riuscite: la prima copia resta viva come nell'avvio vero.
        releaseBootFont(second);
        if(!probeSequence||sGameInitProbeStatus){
            releaseBootFontAndArchive();
            return;
        }
        GALAXY_ENTRY_TRACE("font validated/sequence begin");'''+text[end:]
    text=one(text,'''    mSequenceDirector = new GameSequenceDirector();
    Frame::initDefaults();''','''    mSequenceDirector = new GameSequenceDirector();
#if defined(GALAXY_NATIVE_GAME_ENTRY_TEST)
    if(probeFont && probeSequence && probeComplete){
        // Si entra qui soltanto dopo le due istruzioni originali sopra:
        // nessun Frame, scene, audio o file utente e' ancora inizializzato.
        auto* permanent=Arenas::permanent();
        auto* seq=mSequenceDirector;
        const void* ownedPointers[40]{};
        u32 ownedCount=0;
        auto owned=[&](const void* at){
            if(!at||ownedCount>=40||NebulaArena::findFromRoot(const_cast<void*>(at))!=permanent)return false;
            for(u32 i=0;i<ownedCount;++i)if(ownedPointers[i]==at)return false;
            ownedPointers[ownedCount++]=at;
            return true;
        };
        auto spine=[&](NerveExecutor* exec){
            return exec&&owned(exec->mSpine)&&exec->mSpine->mExecutor==exec&&
                exec->mSpine->mCurrNerve&&!exec->mSpine->mNextNerve&&
                exec->mSpine->mStep==0&&!exec->mSpine->mStateKeeper;
        };
        bool graph=owned(seq)&&spine(this);
        auto* save=graph?seq->mSaveDataHandleSequence:nullptr;
        auto* progress=graph?seq->mGameSequenceProgress:nullptr;
        auto* temp=graph?seq->mGameDataTemporaryInGalaxy:nullptr;
        graph=graph&&owned(save)&&spine(save)&&owned(progress)&&spine(progress)&&owned(temp);
        auto* pointer=graph?progress->mStarPointerOnOffController:nullptr;
        auto* story=graph?progress->mStorySequenceExecutor:nullptr;
        auto* finding=graph?progress->mFindingLuigiEventScheduler:nullptr;
        auto* luigi=graph?progress->mLuigiLeftSupplier:nullptr;
        graph=graph&&owned(pointer)&&owned(story)&&spine(story)&&owned(finding)&&owned(luigi);
        graph=graph&&owned(story->mDemoObj)&&owned(story->mSaveObj)&&
            owned(temp->mPlayerRestartIdInfo)&&owned(temp->mAlreadyDoneFlag)&&
            owned(temp->mAlreadyDoneFlag->mDoneInfos.mArray.mArr);
        for(int i=0;graph&&i<16;++i)graph=owned(pointer->mRequests[i]);
        auto* list=mObjHolder->mObjHolder;
        bool valid=graph&&ownedCount==33&&isNerve(GET_NERVE(GameSystem, GameSystemInitializeAudio))&&
            NebulaArena::current()==permanent&&mFontHolder&&mFontHolder->getMessageFont()&&
            !mSceneController&&!mErrorWatcher&&!mHomeButtonLayout&&!mSystemWipeHolder&&
            !mObjHolder->mAudioSystem&&!mObjHolder->mMessageHolder&&
            !seq->isInitializedGameDataHolder()&&!save->mCurrentUserFile&&!save->mBackupUserFile&&
            !save->mSaveDataHandler&&!save->mTempBuffer&&!save->mSaveIcon&&
            !progress->mGalaxyCometScheduler&&!progress->mPlayerMissLeft&&progress->mIsForceWipe&&
            pointer->mMode==-1&&!pointer->mSpine&&story->mScenarioNo==-1&&!story->mIsSaveStarted&&
            story->mDemoSequences.size()==0&&story->mDynamicDemoInfos.size()==0&&
            list->find("StorySequenceExecutor")==story->mDemoObj&&list->find("Save")==story->mSaveObj&&
            story->mDemoObj->mNameHolder==list&&story->mSaveObj->mNameHolder==list&&
            !finding->mLuigiLostStageName&&finding->mLuigiLostStarID==-1&&!luigi->mIsLuigiLeft&&
            *temp->mPlayerRestartIdInfo==MR::getInitializeStartIdInfo()&&!temp->mIsRetry&&
            !temp->isStageCleared()&&temp->mPowerStarId==1&&!temp->mCoinNum&&
            temp->getStarPieceNum()==0&&temp->mAlreadyDoneFlag->mDoneInfos.capacity()==64&&
            temp->mAlreadyDoneFlag->mDoneInfos.size()==0;
        for(int i=0;valid&&i<16;++i)valid=!pointer->mRequests[i]->mRequester&&pointer->mRequests[i]->mMode==-1;
        for(int i=0;valid&&i<StarPointerMode_Count;++i)valid=!pointer->mModeCounter[i]&&!pointer->mRequested[i];
        if(valid){
            // Stati senza dipendenze esterne: verificare vera esecuzione
            // virtuale dello spine e vera logica del contatore temporaneo.
            const auto* saveNerve=save->mSpine->getCurrentNerve();
            const auto* storyNerve=story->mSpine->getCurrentNerve();
            save->updateNerve();story->updateNerve();
            temp->addStarPiece(3);
            valid=save->getNerveStep()==1&&story->getNerveStep()==1&&
                save->mSpine->getCurrentNerve()==saveNerve&&story->mSpine->getCurrentNerve()==storyNerve&&
                !save->mIsConfirmRemind&&!save->mIsSaveAndQuitMsg&&!save->mIsNoSaveMode&&
                temp->getStarPieceNum()==3;
            temp->resetStageResultParam();
            valid=valid&&temp->getStarPieceNum()==0;
        }
        sGameInitProbeStatus=probeSequence(valid?0:1,this,seq,ownedCount);
        if(graph){
            // Nessun distruttore completo per i componenti permanenti
            // (vivono per tutta la partita). Solo questo terminale di test
            // rilascia figli noti in ordine inverso e prima del registro.
            list->clearArray();
            if(list->find("StorySequenceExecutor")||list->find("Save"))sGameInitProbeStatus=11;
            delete temp->mAlreadyDoneFlag;delete temp->mPlayerRestartIdInfo;delete temp;
            delete luigi;delete finding;
            delete story->mSaveObj;delete story->mDemoObj;delete story;
            for(int i=15;i>=0;--i)delete pointer->mRequests[i];
            delete pointer;delete progress;delete save;
            const auto seqAddress=reinterpret_cast<uintptr_t>(seq);
            delete seq;mSequenceDirector=nullptr;
            void* recycled=permanent->alloc(sizeof(GameSequenceDirector),4);
            if(reinterpret_cast<uintptr_t>(recycled)!=seqAddress)sGameInitProbeStatus=12;
            permanent->free(recycled);
            const auto spineAddress=reinterpret_cast<uintptr_t>(mSpine);
            delete mSpine;mSpine=nullptr;
            recycled=permanent->alloc(sizeof(Spine),4);
            if(reinterpret_cast<uintptr_t>(recycled)!=spineAddress)sGameInitProbeStatus=13;
            permanent->free(recycled);
        }
        releaseBootFontAndArchive();
        GALAXY_ENTRY_TRACE("sequence owned graph released");
        return;
    }
#endif
    Frame::initDefaults();''')
    return text

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tree",required=True,type=Path)
    a=p.parse_args()
    file=a.tree/"native/petari/src/Game/System/GameSystem.cpp"
    text=file.read_text(encoding="utf-8")
    out=stage(text)
    if stage(out)!=out:raise ValueError("Non-idempotent sequence stage")
    if out!=text:file.write_text(out,encoding="utf-8")
    print("GALAXY_NATIVE_GAME_SEQUENCE_STAGE PASS")

if __name__=="__main__":main()
