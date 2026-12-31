#!/usr/bin/env python3
"""Stage original game-message archive initialization after the particle prefix."""
from pathlib import Path
import argparse

def one(s,a,b):
    if s.count(a)!=1: raise ValueError("Original game message prefix anchor mismatch: "+repr(a[:100]))
    return s.replace(a,b,1)

def stage_holder(s):
    mark='extern "C" int GalaxyGameSystemMessageCheckpoint'
    if mark in s:return s
    s=one(s,'extern "C" int GalaxyGameSystemParticleCheckpoint',mark+'(int,const void*) __attribute__((weak));\nextern "C" int GalaxyGameSystemParticleCheckpoint')
    s=one(s,'    if(stop)return; // actual first original instruction only; no message/pointer init','''    decltype(&GalaxyGameSystemMessageCheckpoint) volatile messageStop=&GalaxyGameSystemMessageCheckpoint;
    if(stop&&!messageStop)return; // previous isolated particle-only prefix''')
    s=one(s,'    mMessageHolder->initGameData();\n    MR::createStarPointerLayout();','''    mMessageHolder->initGameData();
#if defined(GALAXY_NATIVE_GAME_SYSTEM_PARTICLE_TEST)
    if(messageStop)return; // actual message initialization only, pointer layouts deferred
#endif
    MR::createStarPointerLayout();''')
    return s

def stage_game(s):
    mark='extern "C" int GalaxyGameSystemMessageCheckpoint'
    if mark in s:return s
    s=one(s,'extern "C" int GalaxyGameSystemParticleCheckpoint',mark+'(int,const void*) __attribute__((weak));\nextern "C" int GalaxyGameSystemParticleCheckpoint')
    s=one(s,'    const auto probeSystemParticle=systemParticleSlot;', '''    const auto probeSystemParticle=systemParticleSlot;
    decltype(&GalaxyGameSystemMessageCheckpoint) volatile systemMessageSlot=&GalaxyGameSystemMessageCheckpoint;
    const auto probeSystemMessage=systemMessageSlot;''')
    s=one(s,'!mObjHolder->mMessageHolder->mGameMessageData&&!mObjHolder->mStarPointerDirector->mStarPointerLayouts&&',
        '(probeSystemMessage?mObjHolder->mMessageHolder->mGameMessageData!=nullptr:mObjHolder->mMessageHolder->mGameMessageData==nullptr)&&\n                                                        !mObjHolder->mStarPointerDirector->mStarPointerLayouts&&')
    s=one(s,'                                                    partOK=partOK&&!partStatus;', '''                                                    partOK=partOK&&!partStatus;
                                                    if(probeSystemMessage&&partOK){
                                                        auto* holder=mObjHolder->mMessageHolder;auto* gameData=holder->mGameMessageData;
                                                        auto* gameArc=MR::getArchive("/MessageData/Message");
                                                        const auto* rawGame=gameArc?gameArc->getResource("Message.bmg"):nullptr;
                                                        const auto* rawGameId=gameArc?gameArc->getResource("MessageId.tbl"):nullptr;
                                                        TalkMessageInfo gamma,zeta,systemAlpha,missing;
                                                        bool gameOK=gameData&&gameData!=holder->mSystemMessageData&&ownedBy(gameData)&&ownedBy(gameData->mFile)&&
                                                            ownedBy(gameData->mIDTable)&&ownedBy(gameData->mIDTable->mData)&&
                                                            rawGame&&rawGameId&&gameArc->getResSize(rawGame)==160&&gameArc->getResSize(rawGameId)==192&&
                                                            gameData->mFile!=rawGame&&gameData->mIDTable->mData!=rawGameId&&gameData->getMessageNum()==2&&
                                                            gameData->mFile!=holder->mSystemMessageData->mFile&&gameData->mIDTable->mData!=holder->mSystemMessageData->mIDTable->mData&&
                                                            MessageSystem::getGameMessageDirect(&gamma,"Gamma")&&MessageSystem::getLayoutMessageDirect(&zeta,"Zeta")&&
                                                            gamma.mMessage[0]=='G'&&zeta.mMessage[0]=='Z'&&gamma.mCameraSetID==0x4321&&zeta.mCameraSetID==0x1234&&
                                                            MessageSystem::getSystemMessageDirect(&systemAlpha,"Alpha")&&systemAlpha.mMessage[0]=='P'&&
                                                            !MessageSystem::getGameMessageDirect(&missing,"Alpha")&&!MessageSystem::getSystemMessageDirect(&missing,"Gamma")&&
                                                            !holder->mSceneMessageData&&gameData->findNode("Gamma")==gameData->getNode(0)&&
                                                            !gameData->findNode("Alpha")&&!mObjHolder->mStarPointerDirector->mStarPointerLayouts;
                                                        if(gameOK){
                                                            const auto* rawBytes=static_cast<const u8*>(rawGame),*rawIds=static_cast<const u8*>(rawGameId);
                                                            cd::MessageShape shape{};
                                                            gameOK=cd::message_shape(rawGame,160,shape)&&cd::message_index_shape(rawGameId,192,shape.messages)&&
                                                                rawBytes[72]=='G'&&rawBytes[88]=='Z'&&rawBytes[52]==0x21&&rawBytes[53]==0x43&&
                                                                !memcmp(rawIds+153,"Gamma",5)&&!memcmp(rawIds+159,"Zeta",4);
                                                        }
                                                        const int msgStatus=probeSystemMessage(gameOK?0:1,this);
                                                        partOK=partOK&&gameOK&&!msgStatus;
                                                        if(gameData){delete[] reinterpret_cast<u8*>(const_cast<TableData*>(gameData->mIDTable->mData));delete gameData->mIDTable;
                                                            delete[] reinterpret_cast<u8*>(const_cast<MessageFileHeader*>(gameData->mFile));delete gameData;holder->mGameMessageData=nullptr;}
                                                    }''')
    return s

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--tree",required=True,type=Path);a=p.parse_args()
    base=a.tree/"native/petari/src/Game/System"
    for name,fn in [("GameSystemObjHolder.cpp",stage_holder),("GameSystem.cpp",stage_game)]:
        f=base/name;s=f.read_text();new=fn(s)
        if fn(new)!=new:raise ValueError("Non-idempotent original game message stage")
        if s!=new:f.write_text(new)
    print("GALAXY_GAME_SYSTEM_MESSAGE_STAGE PASS")
