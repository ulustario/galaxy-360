#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import argparse
p=argparse.ArgumentParser();p.add_argument('--tree',type=Path,required=True);p.add_argument('--fixture-header',type=Path,required=True);a=p.parse_args();base=a.tree/'native/petari';src=base/'src/Game/System'
def modify(file,mark,pairs,append=''):
 s=file.read_text()
 if mark in s:return
 for old,new in pairs:
  if s.count(old)!=1:raise ValueError('Scenario source anchor mismatch '+file.name+' '+old[:100])
  s=s.replace(old,new,1)
 file.write_text(s+append)
modify(src/'NebulaDataTables.cpp','GalaxyScenarioGalaxyInfoProof',[
 ('#include "Game/Util/StringUtil.hpp"','#include "Game/Util/StringUtil.hpp"\n#if defined(GALAXY_NATIVE_GAME_SYSTEM_SCENARIO_TEST)\n#include "X360CookedData.hpp"\n#endif'),
 ('namespace {\n    // A file of the folder read into the permanent arena','''namespace {
#if defined(GALAXY_NATIVE_GAME_SYSTEM_SCENARIO_TEST)
    u8* sDiagnosticRawGalaxy=nullptr;const u8* sDiagnosticGalaxyTable=nullptr;u32 sDiagnosticGalaxyBytes=0;
#endif
    // A file of the folder read into the permanent arena'''),
 ('        return pData;\n    }','''#if defined(GALAXY_NATIVE_GAME_SYSTEM_SCENARIO_TEST)
        // Exact authorized synthetic file boundary. Original bytes are retained for independent proof.
        if(!strcmp(pName,"GalaxyInfoTable.bcsv")){
            namespace cd=galaxy::x360::cooked;cd::TableShape shape{};
            if(sDiagnosticRawGalaxy||file.mLength!=128||!cd::table_shape(pData,file.mLength,shape)||shape.rows!=2||shape.cols!=3)
                NEBULA_PANIC("Invalid bounded synthetic GalaxyInfo table");
            auto* native=static_cast<u8*>(NebulaArena::alloc(file.mLength,32,Arenas::permanent()));
            if(!native||!cd::convert_table(pData,file.mLength,native,file.mLength))NEBULA_PANIC("GalaxyInfo native clone failed");
            sDiagnosticRawGalaxy=pData;sDiagnosticGalaxyBytes=file.mLength;return native;
        }
#endif
        return pData;
    }'''),
 ('    const void* getGalaxyInfoTable() {\n        static const u8* sTable = nullptr;','''    const void* getGalaxyInfoTable() {
#if defined(GALAXY_NATIVE_GAME_SYSTEM_SCENARIO_TEST)
        const u8*& sTable=sDiagnosticGalaxyTable;
        if(sAddedGalaxyCount)NEBULA_PANIC("Synthetic GalaxyInfo profile excludes mods");
#else
        static const u8* sTable = nullptr;
#endif''')],'''
#if defined(GALAXY_NATIVE_GAME_SYSTEM_SCENARIO_TEST)
extern "C" bool GalaxyScenarioGalaxyInfoProof(const void** raw,const void** native,u32* bytes){
    if(!raw||!native||!bytes||!sDiagnosticRawGalaxy||!sDiagnosticGalaxyTable||sDiagnosticGalaxyBytes!=128)return false;
    *raw=sDiagnosticRawGalaxy;*native=sDiagnosticGalaxyTable;*bytes=sDiagnosticGalaxyBytes;return true;
}
extern "C" bool GalaxyDisposeScenarioGalaxyInfo(){
    if(!sDiagnosticRawGalaxy||!sDiagnosticGalaxyTable)return false;
    Arenas::permanent()->free(sDiagnosticRawGalaxy);Arenas::permanent()->free(const_cast<u8*>(sDiagnosticGalaxyTable));
    sDiagnosticRawGalaxy=nullptr;sDiagnosticGalaxyTable=nullptr;sDiagnosticGalaxyBytes=0;return true;
}
#endif
''')
modify(src/'ScenarioDataParser.cpp','GalaxyScenarioNativeTable',[
 ('#include "Game/System/GameAssets.hpp"','#include "Game/System/GameAssets.hpp"\n#if defined(GALAXY_NATIVE_GAME_SYSTEM_SCENARIO_TEST)\n#include "Game/System/NebulaArena.hpp"\n#include "X360CookedData.hpp"\n#endif'),
 ('    mScenarioData = new Table();\n    mScenarioData->attach(pArchive->getResource("/ScenarioData.bcsv"));\n\n    mZoneList = new Table();\n    mZoneList->attach(pArchive->getResource("/ZoneList.bcsv"));','''    mScenarioData = new Table();
#if defined(GALAXY_NATIVE_GAME_SYSTEM_SCENARIO_TEST)
    mZoneList = new Table();
    auto GalaxyScenarioNativeTable=[&](Table* table,const char* path,u32 expected,u32 rows,u32 cols){
        namespace cd=galaxy::x360::cooked;cd::TableShape shape{};auto* raw=pArchive?pArchive->getResource(path):nullptr;
        const u32 n=raw?pArchive->getResSize(raw):0;
        if(!raw||n!=expected||!cd::table_shape(raw,n,shape)||shape.rows!=rows||shape.cols!=cols)NEBULA_PANIC("Invalid bounded synthetic scenario table");
        auto* native=new u8[n];if(!native||!cd::convert_table(raw,n,native,n)||!table->attach(native))NEBULA_PANIC("Scenario table native clone failed");
    };
    GalaxyScenarioNativeTable(mScenarioData,"/ScenarioData.bcsv",192,3,6);
    GalaxyScenarioNativeTable(mZoneList,"/ZoneList.bcsv",96,2,1);
#else
    mScenarioData->attach(pArchive->getResource("/ScenarioData.bcsv"));
    mZoneList = new Table();
    mZoneList->attach(pArchive->getResource("/ZoneList.bcsv"));
#endif''')])
modify(src/'GameSystemSceneController.cpp','GalaxyGameSystemScenarioCheckpoint',[
 ('void GameSystemSceneController::initAfterSystemArchiveLoaded() {','''#if defined(GALAXY_NATIVE_GAME_SYSTEM_SCENARIO_TEST)
extern "C" int GalaxyGameSystemScenarioCheckpoint(int,const void*) __attribute__((weak));
#endif
void GameSystemSceneController::initAfterSystemArchiveLoaded() {'''),
 ('    mScenarioParser->initWithoutIter();\n\n    mScenarioSelectScene->init();','''    mScenarioParser->initWithoutIter();
#if defined(GALAXY_NATIVE_GAME_SYSTEM_SCENARIO_TEST)
    decltype(&GalaxyGameSystemScenarioCheckpoint) volatile stop=&GalaxyGameSystemScenarioCheckpoint;
    if(stop)return; // actual parser loaded, selection scene still deferred
#endif
    mScenarioSelectScene->init();''')])
modify(base/'include/Game/System/ScenarioDataParser.hpp','friend class GameSystem; // X360', [('private:\n    // Every stage folder','private:\n    friend class GameSystem; // X360 diagnostic, no layout change\n    // Every stage folder')])
modify(src/'GameSystem.cpp','GalaxyGameSystemScenarioCheckpoint',[
 ('#include "Game/Scene/SceneFunction.hpp"','#include "Game/Scene/SceneFunction.hpp"\n#if defined(GALAXY_NATIVE_GAME_SYSTEM_SCENARIO_TEST)\n#include "Game/System/ScenarioDataParser.hpp"\n#include "Game/Scene/ScenarioSelectScene.hpp"\n#include "scenario_fixture.hpp"\n#endif'),
 ('extern "C" int GalaxyGameSystemPrepareCheckpoint','''extern "C" int GalaxyGameSystemScenarioCheckpoint(int,const void*) __attribute__((weak));
#if defined(GALAXY_NATIVE_GAME_SYSTEM_SCENARIO_TEST)
extern "C" bool GalaxyScenarioGalaxyInfoProof(const void**,const void**,u32*);
extern "C" bool GalaxyDisposeScenarioGalaxyInfo();
#endif
extern "C" int GalaxyGameSystemPrepareCheckpoint'''),
 ('    const auto probeSystemPrepare=prepareSlot;','    const auto probeSystemPrepare=prepareSlot;\n    decltype(&GalaxyGameSystemScenarioCheckpoint) volatile scenarioSlot=&GalaxyGameSystemScenarioCheckpoint;\n    const auto probeSystemScenario=scenarioSlot;'),
 ('    if(prepareStop)return; // stock hidden preparation screen; no progress/title\n#endif\n    mSceneController->initAfterSystemArchiveLoaded();\n    mSequenceDirector->initAfterResourceLoaded();','''    decltype(&GalaxyGameSystemScenarioCheckpoint) volatile scenarioStop=&GalaxyGameSystemScenarioCheckpoint;
    if(prepareStop&&!scenarioStop)return; // stock hidden preparation screen
#endif
    mSceneController->initAfterSystemArchiveLoaded();
#if defined(GALAXY_NATIVE_GAME_AUDIO_INIT_TEST)
    if(scenarioStop)return; // actual scenario parser only, no selection scene or sequence
#endif
    mSequenceDirector->initAfterResourceLoaded();'''),
 ('                                                                partOK=partOK&&prepareOK&&!prepareStatus;\n                                                            }\n#endif','''                                                                partOK=partOK&&prepareOK&&!prepareStatus;
                                                            }
#endif
#if defined(GALAXY_NATIVE_GAME_SYSTEM_SCENARIO_TEST)
                                                            if(probeSystemScenario&&partOK){
                                                                namespace sf=galaxy::x360::scenario_fixture;
                                                                auto* parser=controller->mScenarioParser;auto* select=controller->mScenarioSelectScene;
                                                                const bool big=cd::native_order==cd::Order::Big;
                                                                const void* rawInfo=nullptr,*nativeInfo=nullptr;u32 infoBytes=0;
                                                                bool scenarioOK=ownedBy(parser)&&parser->getScenarioDataNum()==3&&ownedBy(parser->mScenarioData)&&
                                                                    select&&!select->mIsInitialized&&!select->mScenarioLayout&&!select->mCinemaFrame&&!select->mEffectSystem&&!select->mCameraContext&&
                                                                    ScenarioDataFunction::getScenarioDataParser()==parser&&!isDoneLoadSystemArchive()&&
                                                                    GalaxyScenarioGalaxyInfoProof(&rawInfo,&nativeInfo,&infoBytes)&&rawInfo!=nativeInfo&&ownedBy(rawInfo)&&ownedBy(nativeInfo)&&infoBytes==sizeof(sf::GalaxyInfoTable)&&
                                                                    !memcmp(rawInfo,sf::GalaxyInfoTable,infoBytes)&&!memcmp(nativeInfo,big?sf::GalaxyInfoTable_be:sf::GalaxyInfoTable,infoBytes)&&
                                                                    !parser->getScenarioData("UnknownDiagnostic")&&!parser->getScenarioData(static_cast<const char*>(nullptr));
                                                                const char* names[]={"DiagnosticBeta","DiagnosticAlpha","DiagnosticGamma"};
                                                                const u32 keys[]={0,1,0xffffffffu};const u32 stars[]={21,11,31};
                                                                const u8* scen[]={sf::DiagnosticBetaScenario,sf::DiagnosticAlphaScenario,sf::DiagnosticGammaScenario};
                                                                const u8* scenBE[]={sf::DiagnosticBetaScenario_be,sf::DiagnosticAlphaScenario_be,sf::DiagnosticGammaScenario_be};
                                                                const u8* zones[]={sf::DiagnosticBetaZoneList,sf::DiagnosticAlphaZoneList,sf::DiagnosticGammaZoneList};
                                                                const u8* zonesBE[]={sf::DiagnosticBetaZoneList_be,sf::DiagnosticAlphaZoneList_be,sf::DiagnosticGammaZoneList_be};
                                                                for(u32 i=0;i<3&&scenarioOK;++i){
                                                                    const auto* d=parser->getScenarioData(static_cast<s32>(i));MR::FormattedName path("/StageData/%sScenario",names[i]);
                                                                    auto* arc=MR::getArchive(path.c_str());auto* rawScen=arc?arc->getResource("/ScenarioData.bcsv"):nullptr;auto* rawZone=arc?arc->getResource("/ZoneList.bcsv"):nullptr;
                                                                    MR::FormattedName zoneA("%sZoneA",names[i]),zoneB("%sZoneB",names[i]);
                                                                    u32 power=0,layer=0;bool hidden=false;const char* label=nullptr;
                                                                    scenarioOK=ownedBy(d)&&ownedBy(d->mGalaxyName)&&!strcmp(d->mGalaxyName,names[i])&&d->mSortKey==keys[i]&&parser->getScenarioData(names[i])==d&&
                                                                        ownedBy(d->mScenarioData)&&ownedBy(d->mZoneList)&&ownedBy(d->mScenarioData->mData)&&ownedBy(d->mZoneList->mData)&&
                                                                        rawScen&&rawZone&&arc->getResSize(rawScen)==192&&arc->getResSize(rawZone)==96&&d->mScenarioData->mData!=rawScen&&d->mZoneList->mData!=rawZone&&
                                                                        !memcmp(rawScen,scen[i],192)&&!memcmp(rawZone,zones[i],96)&&!memcmp(d->mScenarioData->mData,big?scenBE[i]:scen[i],192)&&!memcmp(d->mZoneList->mData,big?zonesBE[i]:zones[i],96)&&
                                                                        d->getScenarioNum()==2&&d->getScenarioNoMax()==3&&d->getPowerStarNum()==2&&d->getZoneNum()==2&&
                                                                        !strcmp(d->getZoneName(0),zoneA.c_str())&&!strcmp(d->getZoneName(1),zoneB.c_str())&&d->getZoneId(zoneB.c_str())==1&&
                                                                        d->getValueU32("PowerStarId",1,&power)&&power==stars[i]&&d->getValueU32(zoneA.c_str(),3,&layer)&&layer==16&&
                                                                        d->getValueBool("IsHidden",3,&hidden)&&hidden&&d->getValueString("ProbeName",1,&label)&&label&&!strcmp(label,"A")&&
                                                                        d->getValueString("ProbeName",2,&label)&&!label;
                                                                }
                                                                scenarioOK=scenarioOK&&parser->getScenarioData("diagnosticbeta")==parser->getScenarioData(static_cast<s32>(0));
                                                                if(parser){for(s32 i=0;i<parser->mScenarioDataNum;++i){auto* d=parser->mScenarioData[i];if(d){if(d->mScenarioData){delete[] reinterpret_cast<u8*>(const_cast<TableData*>(d->mScenarioData->mData));delete d->mScenarioData;}if(d->mZoneList){delete[] reinterpret_cast<u8*>(const_cast<TableData*>(d->mZoneList->mData));delete d->mZoneList;}delete[] d->mGalaxyName;delete d;}}delete[] parser->mScenarioData;delete parser;controller->mScenarioParser=nullptr;}
                                                                const bool disposed=GalaxyDisposeScenarioGalaxyInfo();scenarioOK=scenarioOK&&disposed&&!controller->mScenarioParser;
                                                                const int scenarioStatus=probeSystemScenario(scenarioOK?0:1,this);
                                                                partOK=partOK&&scenarioOK&&!scenarioStatus;
                                                            }
#endif''')])
(src/'scenario_fixture.hpp').write_bytes(a.fixture_header.read_bytes());print('GALAXY_SCENARIO_STAGE PASS')
