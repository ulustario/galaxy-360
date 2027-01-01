#!/usr/bin/env python3
"""Stage narrowly bounded original ErrorWatcher resource initialization."""
import argparse
from pathlib import Path
def one(s,a,b):
    if s.count(a)!=1:raise ValueError("Battery source anchor mismatch: "+repr(a[:100]))
    return s.replace(a,b,1)
def stage(s):
    if 'extern "C" int GalaxyGameSystemBatteryCheckpoint' in s:return s
    s=one(s,'#include "Game/Screen/NebulaHomeMenu.hpp"','#include "Game/Screen/NebulaHomeMenu.hpp"\n#if defined(GALAXY_NATIVE_GAME_SYSTEM_BATTERY_TEST)\n#include "Game/Screen/BatteryInfo.hpp"\n#include "Game/Ui/TexMap.hpp"\n#endif')
    s=one(s,'#include "X360PointerFixture.hpp"','#include "X360PointerFixture.hpp"\n#if defined(GALAXY_NATIVE_GAME_SYSTEM_BATTERY_TEST)\n#include "X360BatteryFixture.hpp"\n#endif')
    s=one(s,'extern "C" int GalaxyGameSystemHomeCheckpoint','extern "C" int GalaxyGameSystemBatteryCheckpoint(int,const void*) __attribute__((weak));\nextern "C" int GalaxyGameSystemHomeCheckpoint')
    s=one(s,'static int sGameInitProbeStatus=-1;','static int sGameInitProbeStatus=-1;\n#if defined(GALAXY_NATIVE_GAME_SYSTEM_BATTERY_TEST)\nstatic bool sGameHomePreBatteryProof=false;\n#endif')
    s=one(s,'    const auto probeSystemHome=homeSlot;','    const auto probeSystemHome=homeSlot;\n    decltype(&GalaxyGameSystemBatteryCheckpoint) volatile batterySlot=&GalaxyGameSystemBatteryCheckpoint;\n    const auto probeSystemBattery=batterySlot;')
    s=one(s,'''                                                                    NebulaHomeMenu::view()==-1&&!watcher->mBatteryLayout&&!watcher->mUnplaggedTexMap;
                                                                if(homeOK){''','''                                                                    NebulaHomeMenu::view()==-1&&!watcher->mBatteryLayout&&!watcher->mUnplaggedTexMap;
#if defined(GALAXY_NATIVE_GAME_SYSTEM_BATTERY_TEST)
                                                                if(probeSystemBattery)homeOK=sGameHomePreBatteryProof&&ownedBy(home)&&ownedBy(home->mSpine)&&
                                                                    home->mSpine->mStep==1&&home->mFlag.mIsHidden&&home->mFlag.mIsOffCalcAnim&&!home->isActive()&&NebulaHomeMenu::view()==-1;
#endif
                                                                if(homeOK&&!probeSystemBattery){''')
    s=one(s,'''                                                                partOK=partOK&&homeOK&&!homeStatus;
                                                            }''','''                                                                partOK=partOK&&homeOK&&!homeStatus;
                                                            }
#if defined(GALAXY_NATIVE_GAME_SYSTEM_BATTERY_TEST)
                                                            if(probeSystemBattery&&partOK){
                                                                auto* battery=watcher->mBatteryLayout;
                                                                auto* layout=battery?battery->mLayoutManager:nullptr;
                                                                auto* map=watcher->mUnplaggedTexMap;
                                                                auto* p1=layout?layout->getPane("WinBattery1"):nullptr;
                                                                auto* p2=layout?layout->getPane("WinBattery2"):nullptr;
                                                                const auto* i1=battery?battery->mInfo1P:nullptr;
                                                                const auto* i2=battery?battery->mInfo2P:nullptr;
                                                                auto* larc=MR::getArchive("/LayoutData/BatteryInfo");
                                                                const auto* rawLayout=larc?larc->getResource("BatteryInfo.brlyt"):nullptr;
                                                                auto* rh=MR::createAndAddResourceHolder("ErrorMessageImage");
                                                                const auto* re=rh?rh->mFileInfoTable->findFileInfo("FreeStyleUnplagged.bti"):nullptr;
                                                                auto* rarc=MR::getArchive("/ObjectData/ErrorMessageImage");
                                                                const auto* rawWarning=rarc?rarc->getResource("FreeStyleUnplagged.bti"):nullptr;
                                                                const auto* warning=re?static_cast<const ResTIMG*>(re->mResource):nullptr;
                                                                namespace bf=galaxy::x360::battery_fixture;
                                                                namespace pf=galaxy::x360::pointer_fixture;
                                                                const u16 endian=0x0102;const bool big=*reinterpret_cast<const u8*>(&endian)==1;
                                                                const auto* expected=big?pf::Blur_be:pf::Blur;
                                                                bool batteryOK=validActor(battery,"BatteryInfo")&&p1&&p2&&p1!=p2&&!p1->IsVisible()&&!p2->IsVisible()&&
                                                                    ownedBy(i1)&&ownedBy(i2)&&i1!=i2&&i1->mHost==battery&&i2->mHost==battery&&i1->mChannel==0&&i2->mChannel==1&&
                                                                    !strcmp(i1->mPaneName,"WinBattery1")&&!strcmp(i2->mPaneName,"WinBattery2")&&
                                                                    ownedBy(i1->mSpine)&&ownedBy(i2->mSpine)&&i1->mSpine->mStep==-1&&i2->mSpine->mStep==-1&&
                                                                    i1->mSpine->getCurrentNerve()==i2->mSpine->getCurrentNerve()&&
                                                                    rawLayout&&larc->getResSize(rawLayout)==sizeof(bf::BatteryInfo)&&!memcmp(rawLayout,bf::BatteryInfo,sizeof(bf::BatteryInfo))&&
                                                                    rh&&ownedBy(rh)&&rh->mArena==permanent&&re&&rawWarning&&re->mData==rawWarning&&
                                                                    re->mSize==sizeof(pf::Blur)&&rarc->getResSize(rawWarning)==sizeof(pf::Blur)&&!memcmp(rawWarning,pf::Blur,sizeof(pf::Blur))&&
                                                                    ownedBy(warning)&&ownedBy(map)&&map->mImage==warning->image()&&map->mWidth==4&&map->mHeight==4&&
                                                                    ownedBy(map->mImage)&&!memcmp(static_cast<const u8*>(map->mImage)-64,expected,sizeof(pf::Blur))&&
                                                                    !watcher->isWarning()&&!watcher->mPermissionUpdateInputStatus&&!watcher->mMessage;
                                                                if(battery){
                                                                    delete battery->mInfo2P;delete battery->mInfo1P;
                                                                    releaseLayout(battery);delete battery;watcher->mBatteryLayout=nullptr;
                                                                }
                                                                delete map;watcher->mUnplaggedTexMap=nullptr;
                                                                batteryOK=batteryOK&&!watcher->mBatteryLayout&&!watcher->mUnplaggedTexMap;
                                                                const int batteryStatus=probeSystemBattery(batteryOK?0:1,this);
                                                                partOK=partOK&&batteryOK&&!batteryStatus;
                                                            }
#endif''')
    return one(s,'''    if(sysHomeStop)return; // original HomeButton init only; ErrorWatcher resources deferred
#endif
    mErrorWatcher->initAfterResourceLoaded();
    mSystemWipeHolder''','''    decltype(&GalaxyGameSystemBatteryCheckpoint) volatile sysBatteryStop=&GalaxyGameSystemBatteryCheckpoint;
    if(sysHomeStop&&!sysBatteryStop)return; // original HomeButton init only; ErrorWatcher resources deferred
#if defined(GALAXY_NATIVE_GAME_SYSTEM_BATTERY_TEST)
    if(sysBatteryStop){
        auto* home=mHomeButtonLayout;auto* arena=Arenas::permanent();
        sGameHomePreBatteryProof=home&&NebulaArena::findFromRoot(home)==arena&&home->mSpine&&
            NebulaArena::findFromRoot(home->mSpine)==arena&&home->mIsInitialized&&!home->mForcedClosed&&
            !home->mLayoutManager&&!home->mFlag.mIsDead&&home->mFlag.mIsHidden&&home->mFlag.mIsOffCalcAnim&&
            !home->isActive()&&home->mSpine->mStep==0&&GameSystemFunction::isBeforeTitle()&&
            NebulaHomeMenu::view()==-1&&!mErrorWatcher->mBatteryLayout&&!mErrorWatcher->mUnplaggedTexMap;
        if(sGameHomePreBatteryProof){
            const auto* nerve=home->mSpine->getCurrentNerve();
            home->movement();
            sGameHomePreBatteryProof=home->mSpine->mStep==1&&home->mSpine->getCurrentNerve()==nerve&&
                home->mFlag.mIsHidden&&home->mFlag.mIsOffCalcAnim&&!home->isActive()&&NebulaHomeMenu::view()==-1;
        }
    }
#endif
#endif
    mErrorWatcher->initAfterResourceLoaded();
#if defined(GALAXY_NATIVE_GAME_AUDIO_INIT_TEST)
    if(sysBatteryStop)return; // original resource constructors only, no warning movement or wipe
#endif
    mSystemWipeHolder''')
def layout(s):
    if '{"BatteryInfo",420,3,0,0}' in s:return s
    return one(s,'{"PointerGuidance",692,6,0,0}','''{"PointerGuidance",692,6,0,0}
#if defined(GALAXY_NATIVE_GAME_SYSTEM_BATTERY_TEST)
        ,{"BatteryInfo",420,3,0,0}
#endif''')
def friend(s):
    if 'friend class GameSystem;' in s:return s
    if s.count('private:\n')!=2:raise ValueError("BatteryInfo private anchor")
    return s.replace('private:\n','private:\n    friend class GameSystem; // Accesso diagnostico; nessun membro aggiunto.\n')
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--tree",required=True,type=Path);p.add_argument("--fixture-header",required=True,type=Path);a=p.parse_args()
    base=a.tree/"native/petari"
    for name,fn in [("src/Game/System/GameSystem.cpp",stage),("src/Game/Screen/LayoutManager.cpp",layout),("include/Game/Screen/BatteryInfo.hpp",friend)]:
        f=base/name;s=f.read_text();new=fn(s)
        if fn(new)!=new:raise ValueError("Non-idempotent battery stage")
        if s!=new:f.write_text(new)
    (base/"src/Game/System/X360BatteryFixture.hpp").write_bytes(a.fixture_header.read_bytes())
    print("GALAXY_GAME_SYSTEM_BATTERY_STAGE PASS")
