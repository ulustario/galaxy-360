#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Only inspect and retire the original hidden permanent SettingsScreen graph."""
from pathlib import Path
import argparse
p=argparse.ArgumentParser();p.add_argument('--tree',type=Path,required=True);a=p.parse_args();f=a.tree/'native/petari/src/Game/Screen/NebulaSettingsMenu.cpp';s=f.read_text()
def replace(old,new):
 global s
 if s.count(old)!=1:raise ValueError('Settings diagnostic anchor mismatch '+old[:100])
 s=s.replace(old,new,1)
if 'GalaxySettingsScreenProbe' not in s:
 replace('    bool isHome() const { return mHome; }','''    bool isHome() const { return mHome; }
#if defined(GALAXY_NATIVE_GAME_SYSTEM_SETTINGS_TEST)
    bool inspectDiagnostic(u32* counts) const;
    bool disposeDiagnostic();
#endif''')
 s+='''
#if defined(GALAXY_NATIVE_GAME_SYSTEM_SETTINGS_TEST)
// Only the hidden stock constructor. The game has not shown or driven the menu.
bool NebulaSettingsScreen::inspectDiagnostic(u32* counts) const {
    if(!counts)return false;
    auto* owner=NebulaArena::findFromRoot(const_cast<NebulaSettingsScreen*>(this));auto* lm=getLayoutManager();auto* l=lm?lm->mLayout:nullptr;
    auto own=[&](const void* at){return at&&owner&&NebulaArena::findFromRoot(const_cast<void*>(at))==owner;};
    const auto* font=MR::getFontOnCurrentLanguage();
    auto text=[&](const TextBox* t){return own(t)&&t->mpFont==font&&!t->mBits.bAllocFont&&t->mTextBuf&&own(t->mTextBuf);};
    auto win=[&](const Window* w){return own(w)&&w->mFrameNum==1&&w->mFrames&&w->GetContentMaterial()&&w->GetFrameMaterial(0)&&
        w->GetContentMaterial()!=w->GetFrameMaterial(0)&&w->GetContentMaterial()->GetTextureNum()==1&&w->GetFrameMaterial(0)->GetTextureNum()==1&&
        w->GetContentMaterial()->GetTexture(0).mImage==w->GetFrameMaterial(0)->GetTexture(0).mImage;};
    auto chip=[&](const Chip& c){
        if(!own(c.mRoot)||!own(c.mArt)||!text(c.mText))return false;
        for(int layer=0;layer<LayerNum;++layer){
            if(!own(c.mLayers[layer])||!own(c.mMiddle[layer])||!own(c.mLeft[layer])||!own(c.mRight[layer])||
               !Ui::PaneCast<Picture>(c.mMiddle[layer])||!Ui::PaneCast<Picture>(c.mLeft[layer])||!Ui::PaneCast<Picture>(c.mRight[layer]))return false;
        }
        return true;
    };
    counts[0]=l?l->GetOrder().mNum:0;counts[1]=mRowsMade;counts[2]=mTabsMade;counts[3]=mRowChipCount;counts[4]=mModButtonsMade;
    bool ok=owner==Arenas::permanent()&&own(lm)&&own(l)&&lm->mLayoutName&&!strcmp(lm->mLayoutName,"NebulaSettingsMenu")&&mBuilt&&mFlag.mIsDead&&!isShown()&&mOpen==0&&!mClosing&&!mHome&&
        own(mRoot)&&mRoot->IsInfluencedAlpha()&&own(mDim)&&own(mMenu)&&own(mPage)&&own(mList)&&win(mPanel)&&win(mShadow)&&win(mHighlight)&&text(mTitle)&&text(mStatus)&&
        own(mQuestion)&&!mQuestion->IsVisible()&&own(mJoyCon)&&!mJoyCon->IsVisible()&&win(mQuestionPanel)&&win(mQuestionShadow)&&text(mQuestionText)&&
        mRowsMade==cRowsFirst&&mRowsMade==96&&mTabsMade==cTabsFirst&&mTabsMade==8&&mRowChipCount==cRowChipsFirst&&mRowChipCount==48&&mModButtonsMade==cRowButtonsFirst&&mModButtonsMade==6&&
        own(mRows.mItems)&&own(mTabs.mItems)&&own(mRowChips.mItems)&&own(mModButtons.mItems)&&own(mTabWordWidths.mItems)&&counts[0]==2126;
    if(!ok)nebula_log("GALAXY_SETTINGS_DIAG base failed built=%d panes=%u rows=%d tabs=%d chips=%d buttons=%d hidden=%d owner=%d rootAlpha=%d\\n",mBuilt,counts[0],mRowsMade,mTabsMade,mRowChipCount,mModButtonsMade,mFlag.mIsDead,owner==Arenas::permanent(),mRoot?mRoot->IsInfluencedAlpha():false);
    for(int i=0;i<mRowsMade&&ok;++i){const auto& r=mRows[i];char name[16];nebula_snprintf(name,sizeof(name),"NsRow%d",i);
        ok=own(r.mRoot)&&l->FindPane(name)==r.mRoot&&r.mRoot->IsInfluencedAlpha()&&win(r.mFrame)&&win(r.mRule)&&win(r.mSliderTrack)&&win(r.mSliderFill)&&
            text(r.mLabel)&&text(r.mValue)&&r.mLabel!=r.mValue&&r.mFrame!=r.mRule&&r.mFrame->GetContentMaterial()!=r.mRule->GetContentMaterial()&&
            r.mFrame->GetContentMaterial()->mpFile==r.mRule->GetContentMaterial()->mpFile&&r.mButtonCount==0&&!r.mButtons.mItems;if(!ok)nebula_log("GALAXY_SETTINGS_DIAG row %d failed\\n",i); }
    for(int i=0;i<mTabsMade&&ok;++i){ok=chip(mTabs[i])&&mTabs[i].mRoot->IsInfluencedAlpha()&&mTabWordWidths[i]==0;if(!ok)nebula_log("GALAXY_SETTINGS_DIAG tab %d failed\\n",i); }
    for(int i=0;i<mRowChipCount&&ok;++i)ok=chip(mRowChips[i].mChip)&&!mRowChips[i].mChip.mRoot->IsVisible()&&mRowChips[i].mRow==-1&&win(mRowChips[i].mEdge)&&win(mRowChips[i].mFace);
    for(int i=0;i<mModButtonsMade&&ok;++i)ok=chip(mModButtons[i]);
    for(int i=0;i<FooterNum&&ok;++i)ok=chip(mFooter[i].mChip);
    for(int i=0;i<ChoiceNum&&ok;++i)ok=chip(mChoices[i].mChip);
    return ok;
}
bool NebulaSettingsScreen::disposeDiagnostic(){
    // Diagnostic only: ordinary screen lives for the process. Layout owns all panes/materials.
    const bool idle=mFlag.mIsDead&&!isShown()&&!mClosing;
    for(int i=0;i<mRowsMade;++i){auto& row=mRows[i];for(int j=0;j<row.mButtonCount;++j){delete[] row.mButtons[j].mWord.mItems;row.mButtons[j].mWord={};}delete[] row.mButtons.mItems;row.mButtons={};}
    delete[] mTabs.mItems;mTabs={};delete[] mTabWordWidths.mItems;mTabWordWidths={};delete[] mRows.mItems;mRows={};
    delete[] mRowChips.mItems;mRowChips={};delete[] mModButtons.mItems;mModButtons={};delete[] mItemList.mItems;mItemList={};delete[] mItemPlace.mItems;mItemPlace={};
    delete[] mSettleLabel.mItems;mSettleLabel={};delete[] mShown.mTextStore.mItems;mShown.mTextStore={};delete[] mShown.mRowStore.mItems;mShown.mRowStore={};delete[] mShown.mPageStore.mItems;mShown.mPageStore={};
    return idle;
}
extern "C" LayoutActor* GalaxySettingsScreenProbe(u32* counts,bool* valid){
    if(!valid)return nullptr;
    *valid=sScreen&&sScreen->inspectDiagnostic(counts)&&!sFreezing&&!sMusicPaused;
    return sScreen;
}
extern "C" bool GalaxyClearSettingsScreen(LayoutActor* actor){
    if(!actor||sScreen!=actor)return false;
    const bool done=sScreen->disposeDiagnostic();sScreen=nullptr;return done;
}
#endif
'''
 f.write_text(s)
print('GALAXY_SETTINGS_SCREEN_STAGE PASS')
