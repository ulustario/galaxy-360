#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import argparse
p=argparse.ArgumentParser();p.add_argument('--tree',type=Path,required=True);a=p.parse_args();base=a.tree/'native/petari/src/Game';
def modify(file,mark,pairs):
 s=file.read_text()
 if mark in s:return
 for old,new in pairs:
  if s.count(old)!=1:raise ValueError('Scenario select anchor mismatch '+file.name+' '+old[:100])
  s=s.replace(old,new,1)
 file.write_text(s)
modify(base/'System/GameSystemSceneController.cpp','GalaxyGameSystemSelectPrefixCheckpoint',[
 ('extern "C" int GalaxyGameSystemScenarioCheckpoint','extern "C" int GalaxyGameSystemSelectPrefixCheckpoint(int,const void*,u32) __attribute__((weak));\nextern "C" int GalaxyGameSystemScenarioCheckpoint'),
 ('    if(stop)return; // actual parser loaded, selection scene still deferred','''    decltype(&GalaxyGameSystemSelectPrefixCheckpoint) volatile selectStop=&GalaxyGameSystemSelectPrefixCheckpoint;
    if(stop&&!selectStop)return; // actual parser loaded, selection scene still deferred''')])
modify(base/'Scene/ScenarioSelectScene.cpp','GalaxyGameSystemSelectPrefixCheckpoint',[
 ('void ScenarioSelectScene::init() {','''#if defined(GALAXY_NATIVE_GAME_SYSTEM_SELECT_PREFIX_TEST)
extern "C" int GalaxyGameSystemSelectPrefixCheckpoint(int,const void*,u32) __attribute__((weak));
#endif
void ScenarioSelectScene::init() {'''),
 ('    mCameraContext->setViewMtx(view);\n\n    mScenarioLayout = new ScenarioSelectLayout','''    mCameraContext->setViewMtx(view);
#if defined(GALAXY_NATIVE_GAME_SYSTEM_SELECT_PREFIX_TEST)
    decltype(&GalaxyGameSystemSelectPrefixCheckpoint) volatile stop=&GalaxyGameSystemSelectPrefixCheckpoint;
    if(stop)return; // original draw buffers, EffectSystem and camera only, no model/layout
#endif
    mScenarioLayout = new ScenarioSelectLayout''')])
modify(base/'System/GameSystem.cpp','GalaxyGameSystemSelectPrefixCheckpoint',[
 ('#include "scenario_fixture.hpp"','#include "scenario_fixture.hpp"\n#if defined(GALAXY_NATIVE_GAME_SYSTEM_SELECT_PREFIX_TEST)\n#include "Game/Camera/CameraContext.hpp"\n#include "Game/Render/Model.hpp"\n#include "Game/Effect/EffectSystem.hpp"\n#include "Game/Effect/ParticleEmitterHolder.hpp"\n#include "Game/Effect/ParticleDrawExecutor.hpp"\n#include "Game/Effect/ParticleCalcExecutor.hpp"\n#include "Game/Effect/AutoEffectGroupHolder.hpp"\n#include "Game/Particle/EmitterManager.hpp"\n#include "Game/Particle/EmitterCore.hpp"\n#endif'),
 ('extern "C" int GalaxyGameSystemScenarioCheckpoint','extern "C" int GalaxyGameSystemSelectPrefixCheckpoint(int,const void*,u32) __attribute__((weak));\nextern "C" int GalaxyGameSystemScenarioCheckpoint'),
 ('static Ui::ResFont::Tables sOldIconTables{};','static Ui::ResFont::Tables sOldIconTables{};\n#if defined(GALAXY_NATIVE_GAME_SYSTEM_SELECT_PREFIX_TEST)\nstatic bool sSelectFontRetired=false;\n#endif'),
 ('void GameSystem::initAfterSystemArchiveLoaded() {\n    mFontHolder->createFontFromFile();','''void GameSystem::initAfterSystemArchiveLoaded() {
#if defined(GALAXY_NATIVE_GAME_SYSTEM_SELECT_PREFIX_TEST)
    decltype(&GalaxyGameSystemSelectPrefixCheckpoint) volatile selectFontStop=&GalaxyGameSystemSelectPrefixCheckpoint;
    const auto* oldEmbedded=mFontHolder->mEmbeddedMessageFont;const auto* old=oldEmbedded?oldEmbedded->GetFile():nullptr;
    const uintptr_t retired= reinterpret_cast<uintptr_t>(old);const u32 size=old?old->fileSize:0;
#endif
    mFontHolder->createFontFromFile();
#if defined(GALAXY_NATIVE_GAME_SYSTEM_SELECT_PREFIX_TEST)
    if(selectFontStop){
        // Observe retirement at its actual source boundary, before later emitter allocations may reuse the block.
        auto* permanent=Arenas::permanent();void* reused=size?permanent->alloc(size,32):nullptr;
        sSelectFontRetired=retired&&size==2208&&reinterpret_cast<uintptr_t>(reused)==retired&&!mFontHolder->mEmbeddedMessageFont;
        if(reused)permanent->free(reused);
    }
#endif'''),
 ('                                                    void* reused=permanent->alloc(probeFontSize,32);\n                                                    fontOK=reinterpret_cast<uintptr_t>(reused)==oldFile;\n                                                    permanent->free(reused);','''#if defined(GALAXY_NATIVE_GAME_SYSTEM_SELECT_PREFIX_TEST)
                                                    if(probeSystemSelectPrefix)fontOK=sSelectFontRetired;
                                                    else
#endif
                                                    {
                                                        void* reused=permanent->alloc(probeFontSize,32);
                                                        fontOK=reinterpret_cast<uintptr_t>(reused)==oldFile;
                                                        permanent->free(reused);
                                                    }'''),
 ('    const auto probeSystemScenario=scenarioSlot;','    const auto probeSystemScenario=scenarioSlot;\n    decltype(&GalaxyGameSystemSelectPrefixCheckpoint) volatile selectSlot=&GalaxyGameSystemSelectPrefixCheckpoint;\n    const auto probeSystemSelectPrefix=selectSlot;'),
 ('                                                                    select&&!select->mIsInitialized&&!select->mScenarioLayout&&!select->mCinemaFrame&&!select->mEffectSystem&&!select->mCameraContext&&','''                                                                    select&&!select->mIsInitialized&&!select->mScenarioLayout&&!select->mCinemaFrame&&
                                                                    (probeSystemSelectPrefix?select->mEffectSystem&&select->mCameraContext:!select->mEffectSystem&&!select->mCameraContext)&&'''),
 ('                                                                partOK=partOK&&scenarioOK&&!scenarioStatus;\n                                                            }\n#endif','''                                                                partOK=partOK&&scenarioOK&&!scenarioStatus;
                                                            }
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_SELECT_PREFIX_TEST)
                                                            if(probeSystemSelectPrefix&&partOK){
                                                                auto* sel=controller->mScenarioSelectScene;
                                                                auto* opa=sel?sel->mDrawBufferOpa:nullptr;auto* xlu=sel?sel->mDrawBufferXlu:nullptr;
                                                                auto* camera=sel?sel->mCameraContext:nullptr;auto* eff=sel?sel->mEffectSystem:nullptr;
                                                                auto* mgr=eff?eff->mEmitterManager:nullptr;auto* holder=eff?eff->mEmitterHolder:nullptr;
                                                                auto* dr=eff?eff->mDrawExec:nullptr;auto* calc=eff?eff->mCalcExec:nullptr;auto* groups=eff?eff->mGroupHolder:nullptr;
                                                                bool selectOK=ownedBy(sel)&&!sel->mIsInitialized&&!sel->mScenarioLayout&&!sel->mCinemaFrame&&
                                                                    ownedBy(opa)&&ownedBy(xlu)&&opa!=xlu&&opa->mSortMode==ItemBuffer::SortMode_Non&&xlu->mSortMode==ItemBuffer::SortMode_Non&&
                                                                    ownedBy(camera)&&ownedBy(eff)&&ownedBy(mgr)&&ownedBy(holder)&&ownedBy(dr)&&ownedBy(calc)&&ownedBy(groups)&&
                                                                    mgr->emtrNum==32&&mgr->gidMax==9&&mgr->ridMax==1&&mgr->mHeap==permanent&&ownedBy(mgr->pEmtrUseList)&&ownedBy(mgr->pResMgrAry)&&ownedBy(mgr->mpMadeCounts)&&ownedBy(mgr->pWd)&&
                                                                    mgr->getResourceManager(u8(0))==mObjHolder->mParticleResHolder->mResourceMgr&&!mgr->mpFreeChunks&&
                                                                    holder->mEffectSystem==eff&&holder->mFirst.mEmitters.size()==32&&!holder->mFirst.mNext&&holder->mFreeFrom==0&&
                                                                    dr->mHost==eff&&calc->mEffectSystem==eff&&!calc->mNormalAdaptor&&!calc->mIgnorePause3DAdaptor&&!calc->mIgnorePause2DAdaptor&&!calc->mCheckUpdateAdaptor&&
                                                                    calc->mMovementEnabled&&!calc->mUpdateRequested&&groups->mCount==0&&!isDoneLoadSystemArchive();
                                                                EmitterCore* base=nullptr;u32 freeCount=0;
                                                                if(mgr){for(auto* p=mgr->mpFreeEmtrs;p&&freeCount<33;p=p->mpNextEmtr){if(!ownedBy(p)||(base&&reinterpret_cast<uintptr_t>(base)!=reinterpret_cast<uintptr_t>(p)+sizeof(EmitterCore))){selectOK=false;break;}base=p;++freeCount;}}
                                                                selectOK=selectOK&&freeCount==32&&base&&ownedBy(base);
                                                                for(u32 i=0;i<9&&selectOK;++i)selectOK=!mgr->pEmtrUseList[i].mpFirst&&!mgr->pEmtrUseList[i].mpLast;
                                                                for(u32 i=0;i<32&&selectOK;++i){const auto& e=holder->mFirst.mEmitters[i];selectOK=e.mHolder==holder&&e.mPlace==i&&!e.mEmitter;}
                                                                if(camera&&selectOK){const auto& view=camera->getViewMtx();const auto& inv=camera->getInvViewMtx();Vec3f v,t;view.getTrans(v);inv.getTrans(t);
                                                                    selectOK=v.x==0&&v.y==0&&v.z==-1000&&t.x==0&&t.y==0&&t.z==1000&&camera->getNearZ()==100&&camera->getFarZ()==800000&&camera->getFovy()==45;}
                                                                if(sel){delete opa;delete xlu;sel->mDrawBufferOpa=sel->mDrawBufferXlu=nullptr;delete camera;sel->mCameraContext=nullptr;
                                                                    if(eff){delete dr;delete calc;delete groups;delete holder;
                                                                        if(mgr){if(freeCount==32&&base)delete[] base;delete[] mgr->pEmtrUseList;delete[] mgr->pResMgrAry;for(u32 i=0;i<mgr->ridMax;++i)delete[] mgr->mpMadeCounts[i];delete[] mgr->mpMadeCounts;delete mgr->pWd;delete mgr;}
                                                                        delete eff;sel->mEffectSystem=nullptr;}}
                                                                selectOK=selectOK&&sel&&!sel->mDrawBufferOpa&&!sel->mDrawBufferXlu&&!sel->mCameraContext&&!sel->mEffectSystem;
                                                                const int selectStatus=probeSystemSelectPrefix(selectOK?0:1,this,freeCount);
                                                                partOK=partOK&&selectOK&&!selectStatus;
                                                            }
#endif''')])
print('GALAXY_SELECT_PREFIX_STAGE PASS')
