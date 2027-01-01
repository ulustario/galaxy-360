#!/usr/bin/env python3
"""Stage narrowly bounded original SystemWipeHolder constructor/selection."""
import argparse
from pathlib import Path
def one(s,a,b):
    if s.count(a)!=1:raise ValueError("Wipe source anchor mismatch: "+repr(a[:100]))
    return s.replace(a,b,1)
def stage(s):
    if 'extern "C" int GalaxyGameSystemWipeCheckpoint' in s:return s
    s=one(s,'#include "Game/Screen/SystemWipeHolder.hpp"','#include "Game/Screen/SystemWipeHolder.hpp"\n#if defined(GALAXY_NATIVE_GAME_SYSTEM_WIPE_TEST)\n#include "Game/Screen/WipeFade.hpp"\n#include "Game/Screen/WipeRing.hpp"\n#endif')
    s=one(s,'#include "X360BatteryFixture.hpp"','#include "X360BatteryFixture.hpp"\n#if defined(GALAXY_NATIVE_GAME_SYSTEM_WIPE_TEST)\n#include "X360WipeFixture.hpp"\n#endif')
    s=one(s,'extern "C" int GalaxyGameSystemBatteryCheckpoint','extern "C" int GalaxyGameSystemWipeCheckpoint(int,const void*) __attribute__((weak));\nextern "C" int GalaxyGameSystemBatteryCheckpoint')
    s=one(s,'    const auto probeSystemBattery=batterySlot;','    const auto probeSystemBattery=batterySlot;\n    decltype(&GalaxyGameSystemWipeCheckpoint) volatile wipeSlot=&GalaxyGameSystemWipeCheckpoint;\n    const auto probeSystemWipe=wipeSlot;')
    s=one(s,'!mSystemWipeHolder&&!isDoneLoadSystemArchive();','(probeSystemWipe?mSystemWipeHolder!=nullptr:!mSystemWipeHolder)&&!isDoneLoadSystemArchive();')
    s=one(s,'''                                                                partOK=partOK&&batteryOK&&!batteryStatus;
                                                            }''','''                                                                partOK=partOK&&batteryOK&&!batteryStatus;
                                                            }
#if defined(GALAXY_NATIVE_GAME_SYSTEM_WIPE_TEST)
                                                            if(probeSystemWipe&&partOK){
                                                                auto* wipe=mSystemWipeHolder;
                                                                auto** entries=wipe?wipe->mWipeLayoutArray:nullptr;
                                                                auto* black=entries?static_cast<WipeFade*>(entries[0]):nullptr;
                                                                auto* ring=entries?static_cast<WipeRing*>(entries[1]):nullptr;
                                                                auto* white=entries?static_cast<WipeFade*>(entries[2]):nullptr;
                                                                auto* lm=ring?ring->mLayoutManager:nullptr;
                                                                auto* pane=lm?lm->getPane("Ring"):nullptr;
                                                                auto* ctrl=lm?lm->getPaneCtrl("Ring"):nullptr;
                                                                auto* arc=MR::getArchive("/LayoutData/WipeRing");
                                                                const auto* rawRing=arc?arc->getResource("WipeRing.brlyt"):nullptr;
                                                                namespace wf=galaxy::x360::wipe_fixture;
                                                                bool wipeOK=ownedBy(wipe)&&ownedBy(entries)&&wipe->mWipeLayoutCount==3&&
                                                                    ownedBy(black)&&ownedBy(ring)&&ownedBy(white)&&black!=white&&
                                                                    wipe->getCurrent()==black&&!wipe->isCurrentAlive()&&!wipe->mIsCapturing&&
                                                                    black->mFlag.mIsDead&&white->mFlag.mIsDead&&ring->mFlag.mIsDead&&
                                                                    black->isClose()&&white->isClose()&&ring->isOpen()&&black->mStep==black->mFrame&&white->mStep==white->mFrame&&
                                                                    black->mFillColor.r==0&&black->mFillColor.g==0&&black->mFillColor.b==0&&black->mFillColor.a==255&&
                                                                    white->mFillColor.r==255&&white->mFillColor.g==255&&white->mFillColor.b==255&&white->mFillColor.a==255&&
                                                                    validActor(ring,"WipeRing")&&ownedBy(ring->mSpine)&&ring->mSpine->mStep==0&&!ring->mIsCenterOnPlayer&&
                                                                    pane&&ctrl&&ctrl->mPane==pane&&ctrl->mFollowPos==&ring->mCenterPos&&ring->mCenterPos.x==0&&ring->mCenterPos.y==0&&
                                                                    rawRing&&arc->getResSize(rawRing)==sizeof(wf::WipeRing)&&!memcmp(rawRing,wf::WipeRing,sizeof(wf::WipeRing));
                                                                if(wipeOK){
                                                                    // Solo selezione originale; nessun avvio wipe, movimento, cattura o draw.
                                                                    wipe->setCurrent(white->getWipeName());
                                                                    wipeOK=wipe->getCurrent()==white&&white->isOpen()&&!wipe->isCurrentAlive();
                                                                    wipe->setCurrent(ring->getWipeName());
                                                                    wipeOK=wipeOK&&wipe->getCurrent()==ring&&ring->isOpen()&&!wipe->isCurrentAlive();
                                                                    wipe->setCurrent("synthetic-missing-wipe");
                                                                    wipeOK=wipeOK&&wipe->getCurrent()==ring&&ring->isOpen();
                                                                    wipe->setCurrent(black->getWipeName());
                                                                    wipeOK=wipeOK&&wipe->getCurrent()==black&&black->isOpen()&&!wipe->isCurrentAlive()&&!wipe->mIsCapturing;
                                                                }
                                                                if(wipe){
                                                                    for(int i=2;i>=0;--i){releaseLayout(entries[i]);delete entries[i];}
                                                                    delete[] entries;delete wipe;mSystemWipeHolder=nullptr;
                                                                }
                                                                wipeOK=wipeOK&&!mSystemWipeHolder;
                                                                const int wipeStatus=probeSystemWipe(wipeOK?0:1,this);
                                                                partOK=partOK&&wipeOK&&!wipeStatus;
                                                            }
#endif''')
    return one(s,'''    if(sysBatteryStop)return; // original resource constructors only, no warning movement or wipe
#endif
    mSystemWipeHolder = MR::createSystemWipeHolder();
    NebulaIcons::init();''','''    decltype(&GalaxyGameSystemWipeCheckpoint) volatile sysWipeStop=&GalaxyGameSystemWipeCheckpoint;
    if(sysBatteryStop&&!sysWipeStop)return; // original resource constructors only, no warning movement or wipe
#endif
    mSystemWipeHolder = MR::createSystemWipeHolder();
#if defined(GALAXY_NATIVE_GAME_AUDIO_INIT_TEST)
    if(sysWipeStop)return; // original wipe constructor only; icons and remaining archive deferred
#endif
    NebulaIcons::init();''')
def layout(s):
    if '{"WipeRing",304,2,0,0}' in s:return s
    return one(s,',{"BatteryInfo",420,3,0,0}\n#endif',',{"BatteryInfo",420,3,0,0}\n#endif\n#if defined(GALAXY_NATIVE_GAME_SYSTEM_WIPE_TEST)\n        ,{"WipeRing",304,2,0,0}\n#endif')
def friend(s):
    if 'friend class GameSystem;' in s:return s
    return one(s,'private:\n','private:\n    friend class GameSystem; // Accesso diagnostico senza variazioni di layout.\n')
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--tree",required=True,type=Path);p.add_argument("--fixture-header",required=True,type=Path);a=p.parse_args()
    base=a.tree/"native/petari"
    files=[("src/Game/System/GameSystem.cpp",stage),("src/Game/Screen/LayoutManager.cpp",layout)]+[("include/Game/Screen/"+n+".hpp",friend) for n in ("WipeHolderBase","WipeFade","WipeRing","SystemWipeHolder")]
    for name,fn in files:
        f=base/name;s=f.read_text();new=fn(s)
        if fn(new)!=new:raise ValueError("Non-idempotent wipe stage")
        if s!=new:f.write_text(new)
    (base/"src/Game/System/X360WipeFixture.hpp").write_bytes(a.fixture_header.read_bytes())
    print("GALAXY_GAME_SYSTEM_WIPE_STAGE PASS")
