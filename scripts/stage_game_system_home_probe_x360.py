#!/usr/bin/env python3
"""Stage narrowly bounded original HomeButton init and pre-title deactive nerve."""
import argparse
from pathlib import Path
def one(s,a,b):
    if s.count(a)!=1:raise ValueError("HomeButton source anchor mismatch: "+repr(a[:100]))
    return s.replace(a,b,1)
def stage(s):
    if 'extern "C" int GalaxyGameSystemHomeCheckpoint' in s:return s
    s=one(s,'#include "Game/Screen/HomeButtonLayout.hpp"','#include "Game/Screen/HomeButtonLayout.hpp"\n#include "Game/Screen/NebulaHomeMenu.hpp"')
    s=one(s,'extern "C" int GalaxyGameSystemPointerCheckpoint','extern "C" int GalaxyGameSystemHomeCheckpoint(int,const void*) __attribute__((weak));\nextern "C" int GalaxyGameSystemPointerCheckpoint')
    s=one(s,'    const auto probeSystemPointer=pointerSlot;','    const auto probeSystemPointer=pointerSlot;\n    decltype(&GalaxyGameSystemHomeCheckpoint) volatile homeSlot=&GalaxyGameSystemHomeCheckpoint;\n    const auto probeSystemHome=homeSlot;')
    s=one(s,'                                                            partOK=partOK&&ptrOK&&!ptrStatus;','''                                                            partOK=partOK&&ptrOK&&!ptrStatus;
                                                            if(probeSystemHome&&partOK){
                                                                bool homeOK=ownedBy(home)&&ownedBy(home->mSpine)&&home->mIsInitialized&&!home->mForcedClosed&&
                                                                    !home->mLayoutManager&&!home->mFlag.mIsDead&&home->mFlag.mIsHidden&&home->mFlag.mIsOffCalcAnim&&
                                                                    !home->isActive()&&home->mSpine->mStep==0&&GameSystemFunction::isBeforeTitle()&&
                                                                    NebulaHomeMenu::view()==-1&&!watcher->mBatteryLayout&&!watcher->mUnplaggedTexMap;
                                                                if(homeOK){
                                                                    const auto* nerve=home->mSpine->getCurrentNerve();
                                                                    home->movement(); // Primo tick originale prima del titolo; nessuna apertura menu.
                                                                    homeOK=home->mSpine->mStep==1&&home->mSpine->getCurrentNerve()==nerve&&
                                                                        home->mFlag.mIsHidden&&home->mFlag.mIsOffCalcAnim&&!home->isActive()&&NebulaHomeMenu::view()==-1;
                                                                }
                                                                const int homeStatus=probeSystemHome(homeOK?0:1,this);
                                                                partOK=partOK&&homeOK&&!homeStatus;
                                                            }''')
    s=one(s,'''    if(sysParticleStop)return; // partial particle boundary; no remaining archive work
#endif
    mHomeButtonLayout->initWithoutIter();
    mErrorWatcher->initAfterResourceLoaded();''','''    decltype(&GalaxyGameSystemHomeCheckpoint) volatile sysHomeStop=&GalaxyGameSystemHomeCheckpoint;
    if(sysParticleStop&&!sysHomeStop)return; // partial archive boundary
#endif
    mHomeButtonLayout->initWithoutIter();
#if defined(GALAXY_NATIVE_GAME_AUDIO_INIT_TEST)
    if(sysHomeStop)return; // original HomeButton init only; ErrorWatcher resources deferred
#endif
    mErrorWatcher->initAfterResourceLoaded();''')
    return one(s,'if(home){delete home;mHomeButtonLayout=nullptr;}','if(home){delete home->mSpine;home->mSpine=nullptr;delete home;mHomeButtonLayout=nullptr;}')
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--tree",required=True,type=Path);a=p.parse_args()
    f=a.tree/"native/petari/src/Game/System/GameSystem.cpp";s=f.read_text();new=stage(s)
    if stage(new)!=new:raise ValueError("HomeButton stage not idempotent")
    if s!=new:f.write_text(new)
    print("GALAXY_GAME_SYSTEM_HOME_STAGE PASS")
