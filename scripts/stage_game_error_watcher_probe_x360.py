#!/usr/bin/env python3
"""Stage terminal actual GameSystem tail checkpoint (not game assets/UI render)."""
from pathlib import Path
import argparse

def one(s,a,b):
    if s.count(a)!=1: raise ValueError('ErrorWatcher anchor mismatch: '+repr(a[:100]))
    return s.replace(a,b,1)

def stage_game(s):
    marker='extern "C" int GalaxyGameErrorWatcherCheckpoint'
    if marker in s:
        if s.count(marker)!=1: raise ValueError('Duplicate ErrorWatcher checkpoint')
        return s
    s=one(s,'extern "C" int GalaxyGameControlsCheckpoint', '''#include "Game/Screen/ErrorMessageWindow.hpp"
#include "Game/Screen/LayoutManager.hpp"
#include "Game/Screen/LayoutPaneCtrl.hpp"
#include "Game/Animation/LayoutAnmPlayer.hpp"
#include "Game/Util/ValueControl.hpp"
#include "Game/Ui/Group.hpp"
extern "C" int GalaxyGameErrorWatcherCheckpoint(int,const void*,const void*,u32) __attribute__((weak));
extern "C" int GalaxyGameControlsCheckpoint''')
    s=one(s,'    const auto probeControls=controlsSlot;', '''    const auto probeControls=controlsSlot;
    decltype(&GalaxyGameErrorWatcherCheckpoint) volatile errorSlot=&GalaxyGameErrorWatcherCheckpoint;
    const auto probeError=errorSlot;''')
    tail='''    mErrorWatcher = new GameSystemErrorWatcher();
    SingletonHolder< GameSystemRestartProcess >::init();
    SingletonHolder< GameSystemRestartProcess >::get()->initWithoutIter();
    mHomeButtonLayout = new HomeButtonLayout();
    setNerve(GET_NERVE(GameSystem, GameSystemInitializeAudio));'''
    s=one(s,tail,'''#if defined(GALAXY_NATIVE_GAME_ERROR_WATCHER_TEST)
    finishInit();
#else
'''+tail+'''\n#endif''')
    s=one(s,'    mObjHolder->init();', '''#if defined(GALAXY_NATIVE_GAME_ERROR_WATCHER_TEST)
    // Le cinque istruzioni della coda originale sono condivise, non emulate.
    const auto finishInit=[&](){
'''+''.join('    '+line+'\n' for line in tail.splitlines())+'''    };
#endif
    mObjHolder->init();''')
    s=one(s,'            sGameInitProbeStatus=probeControls(controlsValid?0:1,this,ownedCount);', '''            sGameInitProbeStatus=probeControls(controlsValid?0:1,this,ownedCount);
#if defined(GALAXY_NATIVE_GAME_ERROR_WATCHER_TEST)
            if(probeError){
                // Non oltre il primo init: né creazione audio né frame loop.
                const auto* rawLayout=layout?layout->getResource("ErrorMessageWindow.brlyt"):nullptr;
                const auto layoutBytes=rawLayout?layout->getResSize(rawLayout):0;
                bool errorValid=controlsValid&&!sGameInitProbeStatus&&rawLayout&&layoutBytes==632&&
                    layoutHolder->mLayoutRes.mCount==1&&layoutHolder->mAnimRes.mCount==0&&
                    !SingletonHolder<GameSystemRestartProcess>::get()&&!mErrorWatcher&&!mHomeButtonLayout;
                u8 layoutBefore[632]{};
                if(errorValid){
                    memcpy(layoutBefore,rawLayout,layoutBytes);
                    // Il precedente controllo con path completo crea un holder
                    // diagnostico distinto, mentre il nome base recupera quello
                    // originale registrato da initMessageResource.
                    auto* canonical=manager->createAndAddLayoutHolder("ErrorMessageWindow",permanent);
                    finishInit();
                    auto* watcher=mErrorWatcher;
                    auto* window=watcher?watcher->mWindow:nullptr;
                    auto* l=window?window->getLayoutManager():nullptr;
                    auto* restart=SingletonHolder<GameSystemRestartProcess>::get();
                    auto* home=mHomeButtonLayout;
                    auto* ui=l?l->mLayout:nullptr;
                    auto* rootPane=ui?ui->mpRootPane:nullptr;
                    auto* rootControl=rootPane?l->getPaneCtrl(rootPane->mName):nullptr;
                    auto* player=rootControl&&rootControl->mAnmPlayerArray.size()==1?rootControl->mAnmPlayerArray[0]:nullptr;
                    const auto* rootArena=NebulaArena::root();
                    bool rooted=restart&&NebulaArena::findFromRoot(restart)==rootArena&&restart->mFadeinoutControl&&
                        NebulaArena::findFromRoot(restart->mFadeinoutControl)==rootArena;
                    errorValid=owned(watcher)&&owned(watcher->mSpine)&&owned(window)&&owned(window->mSpine)&&owned(l)&&owned(ui)&&owned(rootPane)&&
                        owned(rootControl)&&owned(player)&&owned(home)&&rooted&&owned(restart->mSpine)&&
                        !watcher->isWarning()&&!watcher->getProperMessageId()&&!watcher->getProperErrorTexMap()&&
                        !watcher->mPermissionUpdateInputStatus&&!watcher->mBatteryLayout&&!watcher->mMessage&&
                        window->mFlag.mIsDead&&window->isAnimEnd()&&owned(canonical)&&canonical!=layoutHolder&&
                        canonical->mArchive==layout&&l->mLayoutHolder==canonical&&
                        canonical->GetResource('blyt',"ErrorMessageWindow.brlyt",nullptr)==rawLayout&&
                        !l->mAnimTransList&&!l->mIndDummyTexMap&&l->mGroupCtrlCount==2&&
                        ui->mpGroupContainer&&ui->GetOrder().mNum==5&&!strcmp(rootPane->mName,"root")&&
                        rootControl->mHost==l&&rootControl->mPane==rootPane&&rootControl->mStatePane==rootPane&&
                        player->mManager==l&&player->isStop()&&!player->mAnimTransform&&
                        !restart->isActive()&&!restart->mFlag.mIsDead&&!restart->mLayoutManager&&
                        restart->mFadeinoutControl->mMaxFrame==30&&restart->mFadeinoutControl->getValue()==1.0f&&
                        restart->mResetOperation==GameSystemRestartProcess::ResetOperation_Restart&&
                        !home->mIsInitialized&&!home->mForcedClosed&&!home->mLayoutManager&&!home->mSpine&&
                        window->mNameHolder==list&&restart->mNameHolder==list&&home->mNameHolder==list&&
                        list->find(window->getName())==window&&list->find(restart->getName())==restart&&list->find(home->getName())==home&&
                        isNerve(GET_NERVE(GameSystem,GameSystemInitializeAudio))&&getNerveStep()==-1&&
                        !audio->isCreated()&&!mIsExecuteLoadSystemArchive&&!mSystemWipeHolder&&
                        !memcmp(rawLayout,layoutBefore,layoutBytes);
                    if(errorValid){
                        watcher->movement();
                        errorValid=!watcher->isWarning()&&watcher->getNerveStep()==1&&window->mFlag.mIsDead&&
                            !memcmp(rawLayout,layoutBefore,layoutBytes);
                    }
                    sGameInitProbeStatus=probeError(errorValid?0:1,this,rawLayout,layoutBytes);
                    // Oggetti originali non hanno distruttori aggregati. Il
                    // registro non conserverà i puntatori durante la chiusura.
                    list->clearArray();
                    if(home){delete home;mHomeButtonLayout=nullptr;}
                    if(restart){delete restart->mFadeinoutControl;delete restart->mSpine;delete restart;}
                    if(window){
                        if(l){
                            if(rootControl){if(player)delete player;delete rootControl;}
                            delete[] l->mPaneStates;delete[] l->mGroupCtrlList;delete[] l->mLayoutName;
                            delete ui;delete l;
                        }
                        delete window->mSpine;delete window;
                    }
                    delete watcher;mErrorWatcher=nullptr;
                }else sGameInitProbeStatus=probeError(1,this,rawLayout,layoutBytes);
                GALAXY_ENTRY_TRACE("actual GameSystem final init graph released");
            }
#endif''')
    return s

def stage_friend(s):
    tag='    friend class GameSystem;'
    if tag in s:return s
    return one(s,'private:\n','private:\n'+tag+'\n')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tree',required=True,type=Path);a=p.parse_args()
    root=a.tree/'native/petari'
    for path,transform in ((root/'src/Game/System/GameSystem.cpp',stage_game),
                           (root/'include/Game/System/GameSystemErrorWatcher.hpp',stage_friend),
                           (root/'include/Game/System/GameSystemRestartProcess.hpp',stage_friend)):
        s=path.read_text();new=transform(s)
        if transform(new)!=new:raise ValueError('Non-idempotent ErrorWatcher stage')
        if new!=s:path.write_text(new)
    print('GALAXY_NATIVE_GAME_ERROR_WATCHER_STAGE PASS')
if __name__=='__main__':main()
