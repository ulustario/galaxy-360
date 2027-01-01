#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Private source stage for original cutscene-skip constructor (no prompt/update)."""
from pathlib import Path
import argparse
p=argparse.ArgumentParser();p.add_argument('--tree',type=Path,required=True);p.add_argument('--deps-header',type=Path,required=True);p.add_argument('--window-header',type=Path,required=True);a=p.parse_args();base=a.tree/'native/petari/src/Game/System'
f=base/'GameSystem.cpp';s=f.read_text()
def replace(old,new):
 global s
 if s.count(old)!=1:raise ValueError('SysInfo source anchor mismatch: '+old[:100])
 s=s.replace(old,new,1)
if 'GalaxyGameSystemSysInfoCheckpoint' not in s:
 replace('#include "Game/Screen/SystemWipeHolder.hpp"','#include "Game/Screen/SystemWipeHolder.hpp"\n#if defined(GALAXY_NATIVE_GAME_SYSTEM_SYSINFO_TEST)\n#include "Game/Screen/SysInfoWindow.hpp"\n#include "Game/Screen/YesNoController.hpp"\n#include "Game/Screen/ButtonPaneController.hpp"\n#include "Game/Screen/IconAButton.hpp"\n#include "Game/Ui/TextBox.hpp"\n#include "Game/Ui/Window.hpp"\n#include "Game/Ui/Picture.hpp"\n#include "Game/Ui/Material.hpp"\n#include "Game/NameObj/NameObjExecuteHolder.hpp"\n#include "Game/Scene/SceneFunction.hpp"\n#include "sysinfo_fixture.hpp"\n#include "sysinfo_window_fixture.hpp"\n#endif')
 replace('extern "C" int GalaxyGameSystemIconsCheckpoint','''extern "C" int GalaxyGameSystemSysInfoCheckpoint(int,const void*) __attribute__((weak));
#if defined(GALAXY_NATIVE_GAME_SYSTEM_SYSINFO_TEST)
extern "C" SysInfoWindow* GalaxyCutsceneWindow();
extern "C" bool GalaxyClearCutsceneWindow(SysInfoWindow*);
#endif
extern "C" int GalaxyGameSystemIconsCheckpoint''')
 replace('    const auto probeSystemIcons=iconsSlot;','    const auto probeSystemIcons=iconsSlot;\n    decltype(&GalaxyGameSystemSysInfoCheckpoint) volatile sysInfoSlot=&GalaxyGameSystemSysInfoCheckpoint;\n    const auto probeSystemSysInfo=sysInfoSlot;')
 replace('    if(sysIconsStop)return; // original icon font extension only, no later windows\n#endif\n    NebulaCutsceneSkip::init();\n    NebulaSettingsMenu::init();','''    decltype(&GalaxyGameSystemSysInfoCheckpoint) volatile sysInfoStop=&GalaxyGameSystemSysInfoCheckpoint;
    if(sysIconsStop&&!sysInfoStop)return; // original icon font extension only
#endif
    NebulaCutsceneSkip::init();
#if defined(GALAXY_NATIVE_GAME_AUDIO_INIT_TEST)
    if(sysInfoStop)return; // real hidden SysInfoWindow only; no settings/prepare/title
#endif
    NebulaSettingsMenu::init();''')
 replace('                                                        bool gameOK=gameData&&','''#if defined(GALAXY_NATIVE_GAME_SYSTEM_SYSINFO_TEST)
                                                        const bool extendedMsg=probeSystemSysInfo!=nullptr;
#else
                                                        constexpr bool extendedMsg=false;
#endif
                                                        const u32 gameBytes=extendedMsg?192:160,idBytes=extendedMsg?256:192,recordCount=extendedMsg?4:2;
                                                        bool gameOK=gameData&&''')
 replace('rawGame&&rawGameId&&gameArc->getResSize(rawGame)==160&&gameArc->getResSize(rawGameId)==192&&','rawGame&&rawGameId&&gameArc->getResSize(rawGame)==gameBytes&&gameArc->getResSize(rawGameId)==idBytes&&')
 replace('gameData->getMessageNum()==2&&','gameData->getMessageNum()==recordCount&&')
 replace('                                                            gameOK=cd::message_shape(rawGame,160,shape)&&cd::message_index_shape(rawGameId,192,shape.messages)&&\n                                                                rawBytes[72]==\'G\'&&rawBytes[88]==\'Z\'&&rawBytes[52]==0x21&&rawBytes[53]==0x43&&\n                                                                !memcmp(rawIds+153,"Gamma",5)&&!memcmp(rawIds+159,"Zeta",4);','''                                                            gameOK=cd::message_shape(rawGame,gameBytes,shape)&&cd::message_index_shape(rawGameId,idBytes,shape.messages);
#if defined(GALAXY_NATIVE_GAME_SYSTEM_SYSINFO_TEST)
                                                            if(gameOK&&extendedMsg){
                                                                namespace si=galaxy::x360::sysinfo_fixture;
                                                                TalkMessageInfo no,yes;
                                                                const bool big=cd::native_order==cd::Order::Big;
                                                                gameOK=!memcmp(rawGame,si::GameMessage,gameBytes)&&!memcmp(rawGameId,si::GameMessageId,idBytes)&&
                                                                    !memcmp(gameData->mFile,big?si::GameMessage_be:si::GameMessage,gameBytes)&&
                                                                    !memcmp(gameData->mIDTable->mData,big?si::GameMessageId_be:si::GameMessageId,idBytes)&&
                                                                    MessageSystem::getGameMessageDirect(&no,"System_Save00_No")&&MessageSystem::getGameMessageDirect(&yes,"System_Save00_Yes")&&
                                                                    no.mMessage[0]=='A'&&!no.mMessage[1]&&yes.mMessage[0]=='?'&&!yes.mMessage[1];
                                                            }else
#endif
                                                            gameOK=gameOK&&rawBytes[72]=='G'&&rawBytes[88]=='Z'&&rawBytes[52]==0x21&&rawBytes[53]==0x43&&
                                                                !memcmp(rawIds+153,"Gamma",5)&&!memcmp(rawIds+159,"Zeta",4);''')
 replace('                                                                partOK=partOK&&iconsOK&&!iconStatus;\n                                                            }\n#endif','''                                                                partOK=partOK&&iconsOK&&!iconStatus;
                                                            }
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_SYSINFO_TEST)
                                                            if(probeSystemSysInfo&&partOK){
                                                                namespace si=galaxy::x360::sysinfo_fixture;namespace sw=galaxy::x360::sysinfo_window_fixture;
                                                                auto* win=GalaxyCutsceneWindow();auto* icon=win?win->mIconAButton:nullptr;
                                                                auto* yesno=win?win->mYesNoSelector:nullptr;auto* yes=yesno?yesno->mButtonYesPaneCtrl:nullptr;auto* no=yesno?yesno->mButtonNoPaneCtrl:nullptr;
                                                                auto* lm=win?win->mLayoutManager:nullptr;auto* im=icon?icon->mLayoutManager:nullptr;
                                                                auto* left=lm?Ui::PaneCast<Ui::TextBox>(lm->getPane("LeftText")):nullptr;
                                                                auto* right=lm?Ui::PaneCast<Ui::TextBox>(lm->getPane("RightText")):nullptr;
                                                                auto* panel=lm?Ui::PaneCast<Ui::Window>(lm->getPane("WinInfo")):nullptr;
                                                                auto* shadow=lm?Ui::PaneCast<Ui::Window>(lm->getPane("ShaInfo")):nullptr;
                                                                auto* bg=lm?Ui::PaneCast<Ui::Picture>(lm->getPane("BG")):nullptr;
                                                                auto* anim=im?im->getAnimTransform("Appear"):nullptr;
                                                                auto* ctrl=im?im->getPaneCtrl(nullptr):nullptr;
                                                                auto* player=ctrl&&ctrl->mAnmPlayerArray.size()?ctrl->mAnmPlayerArray[0]:nullptr;
                                                                auto* executor=scene->mSceneObjHolder->getObj(SceneObj_NameObjExecuteHolder);
                                                                auto* exec=static_cast<NameObjExecuteHolder*>(executor);
                                                                auto* info=exec&&icon?exec->getConnectToSceneInfo(icon):nullptr;
                                                                const bool big=cd::native_order==cd::Order::Big;
                                                                auto* sysArc=MR::getArchive("/LayoutData/SysInfoWindow");auto* icoArc=MR::getArchive("/LayoutData/IconAButton");
                                                                auto rawExact=[](auto* arc,const char* name,const auto& bytes){auto* raw=arc?arc->getResource(name):nullptr;return raw&&arc->getResSize(raw)==sizeof(bytes)&&!memcmp(raw,bytes,sizeof(bytes));};
                                                                bool sysOK=validActor(win,"SysInfoWindow")&&validActor(icon,"IconAButton")&&ownedBy(win->mSpine)&&ownedBy(icon->mSpine)&&
                                                                    ownedBy(yesno)&&ownedBy(yes)&&ownedBy(no)&&yesno->mHost==win&&yes->mHost==win&&no->mHost==win&&
                                                                    yesno->getNerveStep()==0&&yes->isHidden()&&no->isHidden()&&!yesno->mIsActive&&!yesno->isSelected()&&
                                                                    win->mFlag.mIsDead&&icon->mFlag.mIsDead&&!icon->isOpen()&&win->mIsBackAnswersNo&&!win->mExecutesIconAButton&&
                                                                    left&&right&&panel&&shadow&&bg&&panel->mFrameNum==1&&shadow->mFrameNum==1&&left->mTextLen==1&&left->mTextBuf[0]=='A'&&!left->mTextBuf[1]&&
                                                                    !left->mBits.bAllocFont&&!right->mBits.bAllocFont&&right->mTextLen==1&&right->mTextBuf[0]=='?'&&!right->mTextBuf[1]&&left->mpFont==fonts[0]&&right->mpFont==fonts[0]&&
                                                                    yes->mBoundingPane==lm->getPane("BoxRight")&&no->mBoundingPane==lm->getPane("BoxLeft")&&
                                                                    lm->getPane("InfoWindow")&&lm->getPane("WinInfoWindow")&&lm->getPane("BG")&&lm->getPane("AButtonPosition")&&
                                                                    icon->mFollowActor==win&&!strcmp(icon->mFollowPaneName.c_str(),"AButtonPosition")&&anim&&player&&
                                                                    player->mAnimTransform==anim&&player->mFrameCtrl.getRate()==0&&player->mFrameCtrl.getFrame()==0&&
                                                                    anim->GetFrameSize()==20&&anim->mpRes&&ownedBy(anim->mpRes)&&
                                                                    !memcmp(anim->mpRes,big?si::Appear_be:si::Appear,sizeof(si::Appear))&&info&&info->mExecutedObj==icon&&info->getMovementType()==MR::MovementType_Layout&&
                                                                    info->mDrawType==MR::DrawType_TalkLayout&&info->mCalcAnimType==MR::CalcAnimType_Layout&&
                                                                    info->mDrawBufferType==MR::DrawBufferType_None&&
                                                                    rawExact(sysArc,"SysInfoWindow.brlyt",sw::SysInfoWindow)&&rawExact(sysArc,"Color.tpl",sw::ColorTpl)&&
                                                                    rawExact(icoArc,"IconAButton.brlyt",si::IconAButton)&&rawExact(icoArc,"Appear.brlan",si::Appear)&&!isDoneLoadSystemArchive();
                                                                if(sysOK){
                                                                    auto* lh=lm->mLayoutHolder;auto* rawSys=sysArc->getResource("SysInfoWindow.brlyt");
                                                                    auto* tpl=lh?lh->mResOther.findFileInfo("Color.tpl"):nullptr;
                                                                    auto* native=left->GetMaterial()?left->GetMaterial()->mpFile:nullptr;
                                                                    auto* pMat=panel->GetContentMaterial();auto* pFrame=panel->GetFrameMaterial(0);
                                                                    auto* sMat=shadow->GetContentMaterial();auto* sFrame=shadow->GetFrameMaterial(0);
                                                                    auto* bMat=bg?bg->GetMaterial():nullptr;auto* rMat=right->GetMaterial();
                                                                    auto* ownedTpl=tpl?NebulaArena::findFromRoot(tpl->mResource):nullptr;
                                                                    sysOK=lh&&lh->mArchive==sysArc&&tpl&&tpl->mData==sysArc->getResource("Color.tpl")&&tpl->mSize==sizeof(sw::ColorTpl)&&
                                                                        tpl->mData!=tpl->mResource&&ownedTpl==NebulaArena::findFromRoot(lh)&&
                                                                        !memcmp(tpl->mResource,big?sw::ColorTpl_be:sw::ColorTpl,sizeof(sw::ColorTpl))&&native&&native!=rawSys&&ownedBy(native)&&
                                                                        !memcmp(native,big?sw::SysInfoWindow_be:sw::SysInfoWindow,sizeof(sw::SysInfoWindow))&&
                                                                        pMat&&pFrame&&sMat&&sFrame&&bMat&&rMat&&pMat!=pFrame&&sMat!=sFrame&&
                                                                        pMat->mpFile==native&&pFrame->mpFile==native&&sMat->mpFile==native&&sFrame->mpFile==native&&bMat->mpFile==native&&rMat->mpFile==native&&
                                                                        pMat->GetTextureNum()==1&&pFrame->GetTextureNum()==1&&sMat->GetTextureNum()==1&&sFrame->GetTextureNum()==1&&bMat->GetTextureNum()==1&&
                                                                        pMat->GetTexture(0).mImage&&pMat->GetTexture(0).mImage==pFrame->GetTexture(0).mImage&&
                                                                        pMat->GetTexture(0).mImage==sMat->GetTexture(0).mImage&&pMat->GetTexture(0).mImage==sFrame->GetTexture(0).mImage&&
                                                                        pMat->GetTexture(0).mImage==bMat->GetTexture(0).mImage&&NebulaArena::findFromRoot(pMat->GetTexture(0).mImage)==ownedTpl;
                                                                }
                                                                // Nessun tick/draw dopo il clear del registry precedente: rilasciare le risorse prima degli arena stock.
                                                                if(win){if(exec&&icon){exec->disconnectToScene(icon);exec->disconnectToDraw(icon);exec->executeRequirementDisconnectMovement();exec->executeRequirementDisconnectDraw();if(info){const bool cleanExec=(info->mMovementState==NameObjConnect_UnwantedBeforeInit||info->mMovementState==NameObjConnect_Disconnected)&&(info->mDrawState==NameObjConnect_UnwantedBeforeInit||info->mDrawState==NameObjConnect_Disconnected);sysOK=sysOK&&cleanExec;if(cleanExec){info->mExecutedObj=nullptr;icon->mExecutorIdx=-1;}}}delete yes;delete no;delete yesno;win->mYesNoSelector=nullptr;releaseLayout(icon);delete icon;win->mIconAButton=nullptr;releaseLayout(win);const bool cleared=GalaxyClearCutsceneWindow(win);sysOK=sysOK&&cleared;delete win;}
                                                                sysOK=sysOK&&!GalaxyCutsceneWindow();
                                                                const int sysStatus=probeSystemSysInfo(sysOK?0:1,this);
                                                                partOK=partOK&&sysOK&&!sysStatus;
                                                            }
#endif''')
 f.write_text(s)
g=base/'NebulaCutsceneSkip.cpp';t=g.read_text()
if 'GalaxyCutsceneWindow' not in t:g.write_text(t+'''\n#if defined(GALAXY_NATIVE_GAME_SYSTEM_SYSINFO_TEST)\n// Accesso e ritiro diagnostico della vera istanza statica; init stock invariata.\nextern "C" SysInfoWindow* GalaxyCutsceneWindow(){return sWindow;}\nextern "C" bool GalaxyClearCutsceneWindow(SysInfoWindow* p){if(!p||sWindow!=p)return false;sWindow=nullptr;return sState==State_Idle;}\n#endif\n''')
h=a.tree/'native/petari/include/Game/NameObj/NameObjExecuteHolder.hpp';u=h.read_text()
if 'friend class GameSystem; // X360 diagnostic' not in u:
 old='class NameObjExecuteInfo {\n    friend class NameObjExecuteHolder;'
 if u.count(old)!=1:raise ValueError('Executor diagnostic friend anchor mismatch')
 h.write_text(u.replace(old,old+'\n    friend class GameSystem; // X360 diagnostic, no layout change',1))
(base/'sysinfo_fixture.hpp').write_bytes(a.deps_header.read_bytes())
(base/'sysinfo_window_fixture.hpp').write_bytes(a.window_header.read_bytes())
print('GALAXY_SYSINFO_SOURCE_STAGE PASS')
