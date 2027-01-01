#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import argparse
p=argparse.ArgumentParser();p.add_argument('--tree',type=Path,required=True);a=p.parse_args();base=a.tree/'native/petari/src/Game';f=base/'Screen/NebulaPrepare.cpp';s=f.read_text()
def replace(old,new):
 global s
 if s.count(old)!=1:raise ValueError('Prepare diagnostic anchor mismatch '+old[:100])
 s=s.replace(old,new,1)
if 'GalaxyPrepareScreenProbe' not in s:
 replace('#include \"Game/Util/LayoutUtil.hpp\"','#include \"Game/Util/LayoutUtil.hpp\"\n#if defined(GALAXY_NATIVE_GAME_SYSTEM_PREPARE_TEST)\n#include \"Game/Util/SystemUtil.hpp\"\n#endif')
 replace('    bool isGoing() const { return mFrame > 0 && !mGone; }','''    bool isGoing() const { return mFrame > 0 && !mGone; }
#if defined(GALAXY_NATIVE_GAME_SYSTEM_PREPARE_TEST)
    bool inspectDiagnostic(u32* count) const;
#endif''')
 s+='''
#if defined(GALAXY_NATIVE_GAME_SYSTEM_PREPARE_TEST)
bool NebulaPrepareScreen::inspectDiagnostic(u32* count) const {
    if(!count)return false;
    auto* owner=NebulaArena::findFromRoot(const_cast<NebulaPrepareScreen*>(this));auto* lm=getLayoutManager();auto* l=lm?lm->mLayout:nullptr;
    auto own=[&](const void* at){return at&&owner&&NebulaArena::findFromRoot(const_cast<void*>(at))==owner;};
    const auto* font=MR::getFontOnCurrentLanguage();
    auto text=[&](const TextBox* t){return own(t)&&t->mpFont==font&&!t->mBits.bAllocFont&&t->mTextBuf&&own(t->mTextBuf);};
    auto win=[&](const Window* w){return own(w)&&w->mFrameNum==1&&w->mFrames&&w->GetContentMaterial()&&w->GetFrameMaterial(0)&&
        w->GetContentMaterial()!=w->GetFrameMaterial(0)&&w->GetContentMaterial()->GetTextureNum()==1&&w->GetFrameMaterial(0)->GetTextureNum()==1&&
        w->GetContentMaterial()->GetTexture(0).mImage==w->GetFrameMaterial(0)->GetTexture(0).mImage;};
    *count=l?l->GetOrder().mNum:0;
    return owner==Arenas::permanent()&&own(lm)&&own(l)&&lm->mLayoutName&&!strcmp(lm->mLayoutName,"NebulaPrepare")&&mBuilt&&mFlag.mIsDead&&!isGoing()&&
        !mGone&&mFrame==0&&mWaited==0&&mDoneFrame==-1&&mShown==0&&mPercentShown==-1&&own(mRoot)&&mRoot->IsInfluencedAlpha()&&own(mWindow)&&
        win(mShadow)&&win(mPanel)&&win(mTrack)&&win(mFill)&&text(mTitle)&&text(mPercent)&&mShadow!=mPanel&&mTrack!=mFill&&mTitle!=mPercent&&
        mTrack->GetContentMaterial()!=mFill->GetContentMaterial()&&mTrack->GetContentMaterial()->mpFile==mFill->GetContentMaterial()->mpFile&&
        l->FindPane("RpRoot")==mRoot&&l->FindPane("RpWindow")==mWindow&&l->FindPane("RpShadow")==mShadow&&l->FindPane("RpPanel")==mPanel&&
        l->FindPane("RpTrack")==mTrack&&l->FindPane("RpFill")==mFill&&l->FindPane("RpTitle")==mTitle&&l->FindPane("RpPercent")==mPercent&&*count==21;
}
extern "C" LayoutActor* GalaxyPrepareScreenProbe(u32* count,bool* valid){
    if(!valid)return nullptr;
    *valid=sScreen&&sScreen->inspectDiagnostic(count)&&sPhase==PhaseNone;return sScreen;
}
extern "C" bool GalaxyClearPrepareScreen(LayoutActor* actor){
    if(!actor||sScreen!=actor)return false;
    const bool idle=sPhase==PhaseNone&&!sScreen->isGoing()&&sScreen->mFlag.mIsDead;sScreen=nullptr;return idle;
}
#endif
'''
 f.write_text(s)
f=base/'System/GameSystem.cpp';s=f.read_text()
if 'GalaxyGameSystemPrepareCheckpoint' not in s:
 replace('extern "C" int GalaxyGameSystemSettingsCheckpoint','''extern "C" int GalaxyGameSystemPrepareCheckpoint(int,const void*,u32) __attribute__((weak));
#if defined(GALAXY_NATIVE_GAME_SYSTEM_PREPARE_TEST)
extern "C" LayoutActor* GalaxyPrepareScreenProbe(u32*,bool*);
extern "C" bool GalaxyClearPrepareScreen(LayoutActor*);
#endif
extern "C" int GalaxyGameSystemSettingsCheckpoint''')
 replace('    const auto probeSystemSettings=settingsSlot;','    const auto probeSystemSettings=settingsSlot;\n    decltype(&GalaxyGameSystemPrepareCheckpoint) volatile prepareSlot=&GalaxyGameSystemPrepareCheckpoint;\n    const auto probeSystemPrepare=prepareSlot;')
 replace('    if(settingsStop)return; // original full hidden SettingsScreen; no prepare/title\n#endif\n    NebulaPrepare::init();\n    mSceneController->initAfterSystemArchiveLoaded();','''    decltype(&GalaxyGameSystemPrepareCheckpoint) volatile prepareStop=&GalaxyGameSystemPrepareCheckpoint;
    if(settingsStop&&!prepareStop)return; // original full hidden SettingsScreen
#endif
    NebulaPrepare::init();
#if defined(GALAXY_NATIVE_GAME_AUDIO_INIT_TEST)
    if(prepareStop)return; // stock hidden preparation screen; no progress/title
#endif
    mSceneController->initAfterSystemArchiveLoaded();''')
 replace('                                                                partOK=partOK&&settingsOK&&!settingsStatus;\n                                                            }\n#endif','''                                                                partOK=partOK&&settingsOK&&!settingsStatus;
                                                            }
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_PREPARE_TEST)
                                                            if(probeSystemPrepare&&partOK){
                                                                u32 count=0;bool prepareOK=false;auto* prepare=GalaxyPrepareScreenProbe(&count,&prepareOK);
                                                                prepareOK=prepareOK&&validActor(prepare,"NebulaPrepare")&&!NebulaPrepare::isHolding()&&!isDoneLoadSystemArchive();
                                                                if(prepare){const bool cleared=GalaxyClearPrepareScreen(prepare);releaseLayout(prepare);delete prepare;prepareOK=prepareOK&&cleared;}
                                                                bool still=false;u32 nothing=0;prepareOK=prepareOK&&!GalaxyPrepareScreenProbe(&nothing,&still)&&!still;
                                                                const int prepareStatus=probeSystemPrepare(prepareOK?0:1,this,count);
                                                                partOK=partOK&&prepareOK&&!prepareStatus;
                                                            }
#endif''')
 f.write_text(s)
print('GALAXY_PREPARE_STAGE PASS')
