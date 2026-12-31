#!/usr/bin/env python3
"""Stage a terminal checkpoint after the real object-holder message initialization."""
from pathlib import Path
import argparse

def one(text,old,new):
    if text.count(old)!=1:
        raise ValueError("Game message resource anchor changed: "+repr(old[:100]))
    return text.replace(old,new,1)

def stage_game(text):
    marker='extern "C" int GalaxyGameMessageCheckpoint'
    if marker in text:
        if text.count(marker)!=1:raise ValueError("Duplicate game message gate")
        return text
    text=one(text,'#include "Game/Scene/ScenarioSelectScene.hpp"\nextern "C" int GalaxyGameSceneCheckpoint',
        '#include "Game/Scene/ScenarioSelectScene.hpp"\n#include "Game/System/MessageHolder.hpp"\n'
        '#include "Game/System/ResourceHolderManager.hpp"\n#include "Game/System/LayoutHolder.hpp"\n'
        '#include "Game/NPC/TalkMessageInfo.hpp"\n#include "Game/NPC/TalkNodeCtrl.hpp"\n'
        '#include "Game/Util/Table.hpp"\n#include "Game/Screen/MessageTagSkipTagProcessor.hpp"\n'
        'extern "C" int GalaxyGameMessageCheckpoint(int,const void*,const void*,const void*,u32,u32) __attribute__((weak));\n'
        'extern "C" int GalaxyGameSceneCheckpoint')
    text=one(text,'''    mObjHolder = new GameSystemObjHolder();
#if defined(GALAXY_NATIVE_GAME_ENTRY_TEST)
    if((probeArchive || probeFont) && probeComplete){''','''    mObjHolder = new GameSystemObjHolder();
#if defined(GALAXY_NATIVE_GAME_ENTRY_TEST)
    decltype(&GalaxyGameMessageCheckpoint) volatile messageSlot=&GalaxyGameMessageCheckpoint;
    const auto probeMessage=messageSlot;
    if((probeArchive || probeFont) && probeComplete){''')
    text=one(text,'archive->countFile("/")==unsigned(probeFont?2:1)',
        'archive->countFile("/")==unsigned(probeMessage?3:probeFont?2:1)')
    first='        if(graph){\n            const auto address=reinterpret_cast<uintptr_t>(controller);'
    last='        return;\n    }\n#endif\n    mObjHolder->init();'
    if text.count(first)!=1 or text.count(last)!=1:raise ValueError("Scene cleanup anchors changed")
    start=text.index(first);end=text.index(last,start)
    cleanup=text[start:end]
    if not cleanup.endswith('        GALAXY_ENTRY_TRACE("scene controller graph released");\n'):
        raise ValueError("Scene cleanup body changed")
    release='''    auto releaseSceneGraph=[&](bool graph){
        auto* permanent=Arenas::permanent();
        auto* controller=mSceneController;
        auto* intermission=graph?controller->mIntermissionScene:nullptr;
        auto* scenario=graph?controller->mScenarioSelectScene:nullptr;
'''+cleanup+'''    };
'''
    text=text[:start]+'''        if(!probeMessage||sGameInitProbeStatus){
            releaseSceneGraph(graph);
            return;
        }
        GALAXY_ENTRY_TRACE("scene validated/object holder begin");
'''+text[end+len('        return;\n'):]
    text=one(text,'''    mSceneController = new GameSystemSceneController();
#if defined(GALAXY_NATIVE_GAME_ENTRY_TEST)
    if(probeFont && probeSequence && probeScene && probeComplete){''','''    mSceneController = new GameSystemSceneController();
#if defined(GALAXY_NATIVE_GAME_ENTRY_TEST)
'''+release+'''    if(probeFont && probeSequence && probeScene && probeComplete){''')
    text=one(text,'''    mObjHolder->init();
    mErrorWatcher = new GameSystemErrorWatcher();''','''    mObjHolder->init();
#if defined(GALAXY_NATIVE_GAME_ENTRY_TEST)
    if(probeFont&&probeSequence&&probeScene&&probeMessage&&probeComplete){
        auto* permanent=Arenas::permanent();
        auto* audio=mObjHolder->mAudioSystem;
        auto* holder=mObjHolder->mMessageHolder;
        auto* manager=SingletonHolder<ResourceHolderManager>::get();
        NebulaArena *sysArena=nullptr,*layoutArena=nullptr;
        auto* sys=GameAssets::findArchive("/Memory/SystemMessage",&sysArena);
        auto* layout=GameAssets::findArchive("/Memory/ErrorMessageWindow",&layoutArena);
        auto* data=holder?holder->mSystemMessageData:nullptr;
        auto* layoutHolder=manager&&layout?manager->createAndAddLayoutHolder("/Memory/ErrorMessageWindow",permanent):nullptr;
        const void* rawMessage=sys?sys->getResource("Message.bmg"):nullptr;
        const void* rawTable=sys?sys->getResource("MessageId.tbl"):nullptr;
        const u32 messageSize=rawMessage?sys->getResSize(rawMessage):0;
        const u32 tableSize=rawTable?sys->getResSize(rawTable):0;
        auto owned=[&](const void* at){return at&&NebulaArena::findFromRoot(const_cast<void*>(at))==permanent;};
        bool valid=owned(audio)&&audio->mArena==permanent&&!audio->isCreated()&&!audio->mIsResetDone&&
            !audio->mSeqArchive&&!audio->mChordArchive&&!audio->mMeArchive&&!audio->mRemixArchive&&!audio->mSpkRes&&
            audio->mSpeakerArena&&audio->mSpeakerArena!=permanent&&
            NebulaArena::findFromRoot(audio->mSpeakerArena->getStartAddr())==audio->mSpeakerArena&&
            manager&&NebulaArena::findFromRoot(manager)==NebulaArena::root()&&
            owned(holder)&&owned(data)&&!holder->mGameMessageData&&!holder->mSceneMessageData&&
            owned(sys)&&owned(layout)&&sysArena==permanent&&layoutArena==permanent&&
            owned(layoutHolder)&&layoutHolder->mArchive==layout&&layoutHolder->getResOtherNum()==1&&
            layoutHolder->isExistResOther("probe.bin")&&
            !mObjHolder->mPlayerInputs&&!mObjHolder->mStarPointerDirector&&!mObjHolder->mCaptureScreenDirector&&!mObjHolder->mScreenPreserver&&
            !mErrorWatcher&&!mHomeButtonLayout&&!mSystemWipeHolder&&NebulaArena::current()==permanent&&
            rawMessage&&rawTable&&messageSize==160&&tableSize==192&&
            owned(data->mFile)&&owned(data->mIDTable)&&owned(data->mIDTable->mData)&&
            data->mFile!=rawMessage&&data->mIDTable->mData!=rawTable&&
            !(reinterpret_cast<uintptr_t>(data->mFile)&3)&&!(reinterpret_cast<uintptr_t>(data->mIDTable->mData)&3);
        if(valid){
            const auto* marker=static_cast<const u8*>(layoutHolder->getResOther("probe.bin"));
            valid=marker&&layout->getResSize(marker)==16;
            for(u32 i=0;valid&&i<16;++i)valid=marker[i]==static_cast<u8>(i^0x3c);
            TalkMessageInfo first,second,missing;
            const char* name0=data->findMessageName(0);const char* name1=data->findMessageName(1);
            valid=valid&&name0&&name1&&data->getMessageNum()==2&&data->findMessageIndex("Alpha")==0&&data->findMessageIndex("Beta")==1&&
                data->findMessageIndex("Missing")==-1&&!strcmp(name0,"Alpha")&&
                !strcmp(name1,"Beta")&&!data->findMessageName(2)&&
                MessageSystem::getSystemMessageDirect(&first,"Alpha")&&MessageSystem::getSystemMessageDirect(&second,"Beta")&&
                !MessageSystem::getSystemMessageDirect(&missing,"Missing")&&!data->getMessage(&missing,2)&&
                first.mMessage&&second.mMessage&&first.mCameraSetID==0x0123&&first.mSoundId==-2&&
                first.mCameraType==2&&first.mTalkType==3&&first.mBalloonType==4&&first.mAreaId==-128&&first.mAlreadyReadId==-1&&
                second.mCameraSetID==0xfedc&&first.mMessage[0]==0x50&&first.mMessage[1]==0x1a&&
                first.mMessage[6]==0x03a9&&first.mMessage[7]==0&&second.mMessage[0]==0x42&&
                second.mMessage[1]==0xd83d&&second.mMessage[2]==0xde80&&second.mMessage[3]==0;
            if(valid){
                MessageEditorMessageTag tag(first.mMessage+2);
                valid=tag.isGroupTagId(2,0x3456)&&tag.getGroup()==2&&tag.getTag()==0x3456&&
                    tag.getTagLength()==8&&tag.getSkipLength()==4&&tag.getParamLength()==4&&
                    tag.getParam16(0)==0&&tag.getParam16(1)==0x1234&&tag.getParam32(0)==0x00001234&&
                    tag.getParam8(2)==0x12&&tag.getParam8(3)==0x34;
            }
            auto* table=data->mIDTable;
            s32 s8Value=0,s16Value=0;u32 field=0;f32 floatValue=0;
            valid=valid&&table->getNumEntries()==2&&table->getNumFields()==6&&
                table->getValue(0,"Signed8",&s8Value)&&s8Value==-14&&
                table->getValue(0,"Signed16",&s16Value)&&s16Value==-127&&
                table->getValue(0,"Field",&field)&&field==0x2a&&
                table->getValue(0,"Float",&floatValue)&&floatValue==1.5f&&
                table->getValue(1,"Float",&floatValue)&&floatValue==-1.0f;
            const auto* n0=data->getNode(0);const auto* n1=data->getNode(1);const auto* n2=data->getNode(2);
            valid=valid&&n0&&n1&&n2&&data->findNode("Alpha")==n0&&!data->findNode("Missing")&&
                n0->mNodeType==TalkNodeType_Message&&n0->mNextIdx==1&&n0->mNextGroup==0x5678&&
                n1->mNodeType==TalkNodeType_Branch&&n1->mNextIdx==0x100&&n1->mNextGroup==0&&
                n2->mNodeType==TalkNodeType_Event&&n2->mIndex==2&&n2->mArg==0x12345678&&
                data->getBranchNode(0)==n0&&data->getBranchNode(1)==n2&&!data->getBranchNode(2)&&
                !data->getBranchNode(3)&&!data->getNode(3)&&!data->getNode(MessageData::cNoNode)&&
                data->isValidBranchNode(0)&&!data->isValidBranchNode(2)&&!data->isValidBranchNode(3);
        }
        MessageData* copy=nullptr;
        if(valid){
            copy=new MessageData("/Memory/SystemMessage");
            TalkMessageInfo again;
            valid=owned(copy)&&owned(copy->mFile)&&owned(copy->mIDTable)&&owned(copy->mIDTable->mData)&&
                copy->mFile!=data->mFile&&copy->mFile!=rawMessage&&copy->mIDTable->mData!=data->mIDTable->mData&&
                copy->mIDTable->mData!=rawTable&&copy->getMessageDirect(&again,"Beta")&&again.mCameraSetID==0xfedc;
        }
        sGameInitProbeStatus=probeMessage(valid?0:1,this,rawMessage,rawTable,messageSize,tableSize);
        // Il terminatore di test rilascia le copie native prima degli
        // archivi, i layout via manager originale e l'arena speaker.
        auto releaseData=[](MessageData* p){
            if(!p)return;
            delete[] reinterpret_cast<u8*>(const_cast<TableData*>(p->mIDTable->mData));
            delete p->mIDTable;
            delete[] reinterpret_cast<u8*>(const_cast<MessageFileHeader*>(p->mFile));
            delete p;
        };
        releaseData(copy);
        releaseData(data);
        if(holder){holder->mSystemMessageData=nullptr;delete holder;mObjHolder->mMessageHolder=nullptr;}
        if(manager){manager->removeArenaHolders(permanent);delete manager;}
        delete layout;delete sys;
        if(audio){if(audio->mSpeakerArena)NebulaArena::destroy(audio->mSpeakerArena);delete audio;mObjHolder->mAudioSystem=nullptr;}
        releaseSceneGraph(true);
        if(GameAssets::findArchive("/Memory/SystemMessage",nullptr)||GameAssets::findArchive("/Memory/ErrorMessageWindow",nullptr))sGameInitProbeStatus=15;
        GALAXY_ENTRY_TRACE("message/owner graph released");
        return;
    }
#endif
    mErrorWatcher = new GameSystemErrorWatcher();''')
    return text

def stage_holder(text):
    marker='extern "C" int GalaxyGameMessageCheckpoint'
    if marker in text:
        if text.count(marker)!=1:raise ValueError("Duplicate holder gate")
        return text
    text=one(text,'void GameSystemObjHolder::init() {','''#if defined(GALAXY_NATIVE_GAME_ENTRY_TEST)
extern "C" int GalaxyGameMessageCheckpoint(int,const void*,const void*,const void*,u32,u32) __attribute__((weak));
#endif
void GameSystemObjHolder::init() {''')
    return one(text,'''    initMessageResource();
    initGameController();''','''    initMessageResource();
#if defined(GALAXY_NATIVE_GAME_ENTRY_TEST)
    // Solo la nuova variante di test termina qui: le quattro precedenti
    // chiamate sono quelle vere dell'init originale, senza aggirare risorse.
    decltype(&GalaxyGameMessageCheckpoint) volatile hook=&GalaxyGameMessageCheckpoint;
    if(hook)return;
#endif
    initGameController();''')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tree",required=True,type=Path)
    a=parser.parse_args()
    base=a.tree/"native/petari/src/Game/System"
    for name,transform in (("GameSystem.cpp",stage_game),("GameSystemObjHolder.cpp",stage_holder)):
        file=base/name;text=file.read_text(encoding="utf-8");out=transform(text)
        if transform(out)!=out:raise ValueError("Non-idempotent game message stage")
        if out!=text:file.write_text(out,encoding="utf-8")
    print("GALAXY_NATIVE_GAME_MESSAGE_STAGE PASS")

if __name__=="__main__":main()
