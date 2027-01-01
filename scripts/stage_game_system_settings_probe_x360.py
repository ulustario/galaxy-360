#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import argparse
p=argparse.ArgumentParser();p.add_argument('--tree',type=Path,required=True);p.add_argument('--fixture-header',type=Path,required=True);a=p.parse_args();f=a.tree/'native/petari/src/Game/System/GameSystem.cpp';s=f.read_text()
def replace(old,new):
 global s
 if s.count(old)!=1:raise ValueError('Settings GameSystem anchor mismatch '+old[:100])
 s=s.replace(old,new,1)
if 'GalaxyGameSystemSettingsCheckpoint' not in s:
 replace('#include "sysinfo_window_fixture.hpp"','#include "sysinfo_window_fixture.hpp"\n#if defined(GALAXY_NATIVE_GAME_SYSTEM_SETTINGS_TEST)\n#include "settings_kits_fixture.hpp"\n#endif')
 replace('extern "C" int GalaxyGameSystemSysInfoCheckpoint','''extern "C" int GalaxyGameSystemSettingsCheckpoint(int,const void*,u32,u32,u32,u32,u32) __attribute__((weak));
#if defined(GALAXY_NATIVE_GAME_SYSTEM_SETTINGS_TEST)
extern "C" LayoutActor* GalaxySettingsScreenProbe(u32*,bool*);
extern "C" bool GalaxyClearSettingsScreen(LayoutActor*);
#endif
extern "C" int GalaxyGameSystemSysInfoCheckpoint''')
 replace('    const auto probeSystemSysInfo=sysInfoSlot;','    const auto probeSystemSysInfo=sysInfoSlot;\n    decltype(&GalaxyGameSystemSettingsCheckpoint) volatile settingsSlot=&GalaxyGameSystemSettingsCheckpoint;\n    const auto probeSystemSettings=settingsSlot;')
 replace('    if(sysInfoStop)return; // real hidden SysInfoWindow only; no settings/prepare/title\n#endif\n    NebulaSettingsMenu::init();\n    NebulaPrepare::init();','''    decltype(&GalaxyGameSystemSettingsCheckpoint) volatile settingsStop=&GalaxyGameSystemSettingsCheckpoint;
    if(sysInfoStop&&!settingsStop)return; // real hidden SysInfoWindow only
#endif
    NebulaSettingsMenu::init();
#if defined(GALAXY_NATIVE_GAME_AUDIO_INIT_TEST)
    if(settingsStop)return; // original full hidden SettingsScreen; no prepare/title
#endif
    NebulaPrepare::init();''')
 replace('                                                                partOK=partOK&&sysOK&&!sysStatus;\n                                                            }\n#endif','''                                                                partOK=partOK&&sysOK&&!sysStatus;
                                                            }
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_SETTINGS_TEST)
                                                            if(probeSystemSettings&&partOK){
                                                                namespace sk=galaxy::x360::settings_kits_fixture;namespace sw=galaxy::x360::sysinfo_window_fixture;
                                                                u32 counts[5]{};bool settingsOK=false;auto* settings=GalaxySettingsScreenProbe(counts,&settingsOK);
                                                                auto kitRaw=[&](const char* path,const char* file,const auto& expected){
                                                                    auto* arc=MR::getArchive(path);auto* raw=arc?arc->getResource(file):nullptr;auto* tpl=arc?arc->getResource("Color.tpl"):nullptr;
                                                                    return raw&&tpl&&arc->getResSize(raw)==sizeof(expected)&&!memcmp(raw,expected,sizeof(expected))&&
                                                                           arc->getResSize(tpl)==sizeof(sw::ColorTpl)&&!memcmp(tpl,sw::ColorTpl,sizeof(sw::ColorTpl));};
                                                                settingsOK=settingsOK&&validActor(settings,"NebulaSettingsMenu")&&!isDoneLoadSystemArchive()&&
                                                                    kitRaw("/LayoutData/SysInfoWindow","SysInfoWindow.brlyt",sw::SysInfoWindow)&&
                                                                    kitRaw("/LayoutData/InformationWindow","InformationWindow.brlyt",sk::InformationWindow)&&
                                                                    kitRaw("/LayoutData/SysInfoWindowMini","SysInfoWindowMini.brlyt",sk::SysInfoWindowMini)&&
                                                                    kitRaw("/LayoutData/BackButton","BackButton.brlyt",sk::BackButton);
                                                                if(settings){const bool cleared=GalaxyClearSettingsScreen(settings);releaseLayout(settings);delete settings;settingsOK=settingsOK&&cleared;}
                                                                bool still=false;u32 nothing[5]{};settingsOK=settingsOK&&!GalaxySettingsScreenProbe(nothing,&still)&&!still;
                                                                const int settingsStatus=probeSystemSettings(settingsOK?0:1,this,counts[0],counts[1],counts[2],counts[3],counts[4]);
                                                                partOK=partOK&&settingsOK&&!settingsStatus;
                                                            }
#endif''')
 f.write_text(s)
(f.parent/'settings_kits_fixture.hpp').write_bytes(a.fixture_header.read_bytes());print('GALAXY_SETTINGS_GAME_STAGE PASS')
