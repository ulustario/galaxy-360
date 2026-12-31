#!/usr/bin/env python3
"""Stage a terminal checkpoint after the complete real GameSystemObjHolder init."""
from pathlib import Path
import argparse

def one(text,old,new):
    if text.count(old)!=1:
        raise ValueError("Game controls/display anchor changed: "+repr(old[:100]))
    return text.replace(old,new,1)

def stage_game(text):
    marker='extern "C" int GalaxyGameControlsCheckpoint'
    if marker in text:
        if text.count(marker)!=1:raise ValueError("Duplicate controls gate")
        return text
    text=one(text,'#include "Game/Screen/MessageTagSkipTagProcessor.hpp"\nextern "C" int GalaxyGameMessageCheckpoint',
        '#include "Game/Screen/MessageTagSkipTagProcessor.hpp"\n#include "Game/System/PlayerInput.hpp"\n'
        '#include "Game/System/PlayerInputs.hpp"\n#include "Game/System/InputButtons.hpp"\n#include "Game/System/InputPointer.hpp"\n'
        '#include "Game/System/InputTilt.hpp"\n#include "Game/System/InputSwing.hpp"\n'
        '#include "Game/System/InputInfoChecker.hpp"\n#include "Game/System/InputStick.hpp"\n'
        '#include "Game/System/InputRumble.hpp"\n#include "Game/Screen/StarPointerDirector.hpp"\n'
        '#include "Game/Screen/StarPointerController.hpp"\n#include "Game/Screen/CaptureScreenDirector.hpp"\n'
        '#include "Game/Screen/ScreenPreserver.hpp"\n#include "Game/Render/GameTexture.hpp"\n'
        'extern "C" int GalaxyGameControlsCheckpoint(int,const void*,u32) __attribute__((weak));\n'
        'extern "C" int GalaxyGameMessageCheckpoint')
    text=one(text,'    const auto probeMessage=messageSlot;',
        '    const auto probeMessage=messageSlot;\n'
        '    decltype(&GalaxyGameControlsCheckpoint) volatile controlsSlot=&GalaxyGameControlsCheckpoint;\n'
        '    const auto probeControls=controlsSlot;')
    text=one(text,'''            !mObjHolder->mPlayerInputs&&!mObjHolder->mStarPointerDirector&&!mObjHolder->mCaptureScreenDirector&&!mObjHolder->mScreenPreserver&&''',
        '''            (probeControls?(mObjHolder->mPlayerInputs&&mObjHolder->mStarPointerDirector&&mObjHolder->mCaptureScreenDirector&&mObjHolder->mScreenPreserver):
                (!mObjHolder->mPlayerInputs&&!mObjHolder->mStarPointerDirector&&!mObjHolder->mCaptureScreenDirector&&!mObjHolder->mScreenPreserver))&&''')
    text=one(text,'''        sGameInitProbeStatus=probeMessage(valid?0:1,this,rawMessage,rawTable,messageSize,tableSize);
        // Il terminatore di test rilascia''','''        sGameInitProbeStatus=probeMessage(valid?0:1,this,rawMessage,rawTable,messageSize,tableSize);
        if(probeControls){
            auto* inputs=mObjHolder->mPlayerInputs;
            auto* star=mObjHolder->mStarPointerDirector;
            auto* capture=mObjHolder->mCaptureScreenDirector;
            auto* preserver=mObjHolder->mScreenPreserver;
            auto* list=mObjHolder->mObjHolder;
            const void* ownedPointers[34]{};
            u32 ownedCount=0;
            auto distinct=[&](const void* at){
                if(!owned(at)||ownedCount>=34)return false;
                for(u32 i=0;i<ownedCount;++i)if(ownedPointers[i]==at)return false;
                ownedPointers[ownedCount++]=at;
                return true;
            };
            bool graph=distinct(inputs)&&distinct(inputs->mReadDataInfoArray);
            for(s32 i=0;graph&&i<2;++i){
                auto* pad=inputs->mPad[i];
                graph=distinct(pad)&&distinct(pad->mButton)&&distinct(pad->mPointer)&&distinct(pad->mMainTilt)&&
                    distinct(pad->mMainSwing)&&distinct(pad->mRumble)&&distinct(pad->mMenuRumble)&&
                    distinct(pad->mSubTilt)&&distinct(pad->mSubSwing)&&distinct(pad->mStick)&&distinct(pad->mInfoChecker);
            }
            graph=graph&&distinct(star)&&distinct(star->mPeekZ)&&distinct(star->mPeekZ->mInfos)&&
                distinct(star->mTransHolder)&&distinct(star->mControllers)&&
                distinct(star->mControllers[0].mNextPastPosition)&&distinct(star->mControllers[1].mNextPastPosition)&&
                distinct(capture)&&distinct(capture->getResTIMG())&&distinct(preserver);
            const ResTIMG* info=graph?capture->getResTIMG():nullptr;
            bool controlsValid=graph&&ownedCount==34&&!sGameInitProbeStatus&&
                NebulaArena::current()==permanent&&NebulaInputPlayers::count()==2&&
                StarPointerFunction::getNumStarPointer()==2&&inputs->mMode==INPUT_MODE_GAME&&
                !inputs->getPlayerInput(-1)&&!inputs->getPlayerInput(2)&&
                !star->mIsUpdateTransHolder&&!star->mIsAllowP1StarPieceShot&&!star->mIsAllowP2StarPieceShot&&
                !star->mStarPointerLayouts&&!star->mGuidance&&star->mPeekZ->mAsker&&
                capture->mNameHolder==list&&preserver->mNameHolder==list&&
                list->find(capture->getName())==capture&&list->find(preserver->getName())==preserver&&
                !preserver->mIsActive&&!capture->getCurrentTiming()&&capture->getUsingTiming()&&
                !strcmp(capture->getUsingTiming()->mName,"Indirect")&&
                info->mWidth==640&&info->mHeight==456&&info->mFormat==NEBULA_TEXTURE_LINEAR_L8&&
                info->mWrapS==NEBULA_WRAP_CLAMP&&info->mWrapT==NEBULA_WRAP_CLAMP&&
                info->mImageNum==1&&info->mImageDataOffset==sizeof(ResTIMG)&&owned(info->image());
            for(s32 i=0;controlsValid&&i<2;++i){
                auto* pad=inputs->mPad[i];auto* pointer=star->getStarPointerController(i);
                controlsValid=MR::getPlayerInput(i)==pad&&pad->mChannel==i&&
                    pad->mReadInfo==&inputs->mReadDataInfoArray[i]&&!pad->getSample()&&
                    !pad->mIsConnected&&!pad->mHasMoveStick&&pad->getBattery()==-1&&
                    pad->getRumbleInstance()==pad->mRumble&&pad->mRumble->mStrength==0&&
                    pad->mRumble->mPad==pad&&pad->mMenuRumble->mPad==pad&&pad->mStick->mPad==pad&&
                    pad->mPointer->mPad==pad&&pad->mMainTilt->mPad==pad&&pad->mSubTilt->mPad==pad&&
                    pad->mMainSwing->mPad==pad&&pad->mSubSwing->mPad==pad&&
                    pointer==&star->mControllers[i]&&pointer->mPadChannel==i&&
                    star->mPeekZ->mInfos[i]==&pointer->mInfo&&!pointer->mInfo.mDrawReady&&!pointer->mInfo.mInScreen&&
                    pointer->mNextPastPointNum==0;
            }
            for(u32 i=0;controlsValid&&i<16;++i)controlsValid=info->image()[i]==0;
            if(controlsValid){
                // Questo provider headless originale offre un solo pad
                // con campione neutro: prova la logica, non XInput fisico.
                inputs->update();
                auto* pad0=inputs->mPad[0];auto* pad1=inputs->mPad[1];
                controlsValid=pad0->mIsConnected&&pad0->mHasMoveStick&&pad0->getBattery()==4&&
                    !pad0->getSample()&&!pad1->mIsConnected&&!pad1->getSample();
                inputs->update();
                const auto* sample=pad0->getSample();
                Vec3f accel;
                controlsValid=controlsValid&&sample&&sample->mHold==0&&sample->mTrigger==0&&sample->mRelease==0&&
                    sample->mHasMoveStick&&!sample->mIsPointerOn&&sample->mStick.x==0&&sample->mStick.y==0&&
                    sample->mAccel.z==1&&sample->mSubTilt.z==1&&
                    !pad0->mButton->testButtonA()&&!pad0->mButton->testTriggerA()&&
                    !pad0->mPointer->mIsPointInScreen&&pad0->mStick->mHold==0&&pad0->mRumble->mStrength==0&&
                    pad0->mMainTilt->getAcceleration(&accel)&&accel.z==1&&pad1->getBattery()==-1;
                MR::setPlayerInputsModeHome();
                controlsValid=controlsValid&&inputs->mMode==INPUT_MODE_HOME;
                MR::setPlayerInputsModeGame();
                MR::resetPlayerInput();inputs->update();
                controlsValid=controlsValid&&inputs->mMode==INPUT_MODE_GAME&&!pad0->getSample();
                // Il target logico esiste nell'arena. Non chiamare copyFrame
                // con il servizio grafico headless; le richieste sono reali.
                capture->requestCaptureTiming("Missing");
                controlsValid=controlsValid&&!capture->getCurrentTiming();
                capture->requestCaptureTiming("Camera");
                const auto* camera=capture->getCurrentTiming();
                capture->requestCaptureTiming("Indirect");
                controlsValid=controlsValid&&camera&&camera->mTiming==4&&capture->getCurrentTiming()==camera;
                capture->requestCaptureTiming("SystemWipe");
                controlsValid=controlsValid&&capture->getCurrentTiming()&&capture->getCurrentTiming()->mTiming==20;
                preserver->activate();
                controlsValid=controlsValid&&preserver->mIsActive&&capture->getCurrentTiming()&&
                    capture->getCurrentTiming()->mTiming==32&&!strcmp(capture->getCurrentTiming()->mName,"GameScreen");
                preserver->deactivate();
                controlsValid=controlsValid&&!preserver->mIsActive&&!capture->getCurrentTiming()&&
                    !strcmp(capture->getUsingTiming()->mName,"Indirect");
            }
            sGameInitProbeStatus=probeControls(controlsValid?0:1,this,ownedCount);
            if(graph){
                // NameObj permanenti; il GameTexture privato e il suo
                // placeholder, non registrati nel renderer, vengono
                // liberati con la vera arena al termine.
                list->clearArray();delete preserver;delete capture;
                mObjHolder->mScreenPreserver=nullptr;mObjHolder->mCaptureScreenDirector=nullptr;
                for(int i=1;i>=0;--i)delete[] star->mControllers[i].mNextPastPosition;
                delete[] star->mControllers;delete star->mTransHolder;
                delete[] star->mPeekZ->mInfos;delete star->mPeekZ;
                delete star;mObjHolder->mStarPointerDirector=nullptr;
                for(int i=1;i>=0;--i){
                    auto* pad=inputs->mPad[i];
                    if(pad->mIsConnected)pad->disconnected();
                    delete pad->mInfoChecker;delete pad->mStick;delete pad->mSubSwing;delete pad->mSubTilt;
                    delete pad->mMenuRumble;delete pad->mRumble;delete pad->mMainSwing;delete pad->mMainTilt;
                    delete pad->mPointer;delete pad->mButton;delete pad;
                }
                delete[] inputs->mReadDataInfoArray;delete inputs;mObjHolder->mPlayerInputs=nullptr;
            }
            GALAXY_ENTRY_TRACE("controls/display graph released");
        }
        // Il terminatore di test rilascia''')
    return text

def stage_holder(text):
    marker='extern "C" int GalaxyGameControlsCheckpoint'
    if marker in text:
        if text.count(marker)!=1:raise ValueError("Duplicate controls holder gate")
        return text
    text=one(text,'extern "C" int GalaxyGameMessageCheckpoint',
        'extern "C" int GalaxyGameControlsCheckpoint(int,const void*,u32) __attribute__((weak));\nextern "C" int GalaxyGameMessageCheckpoint')
    return one(text,'''    decltype(&GalaxyGameMessageCheckpoint) volatile hook=&GalaxyGameMessageCheckpoint;
    if(hook)return;''','''    decltype(&GalaxyGameMessageCheckpoint) volatile hook=&GalaxyGameMessageCheckpoint;
    decltype(&GalaxyGameControlsCheckpoint) volatile controls=&GalaxyGameControlsCheckpoint;
    if(hook&&!controls)return;''')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tree",required=True,type=Path)
    a=parser.parse_args()
    base=a.tree/"native/petari/src/Game/System"
    for name,transform in (("GameSystem.cpp",stage_game),("GameSystemObjHolder.cpp",stage_holder)):
        file=base/name;text=file.read_text(encoding="utf-8");out=transform(text)
        if transform(out)!=out:raise ValueError("Non-idempotent game controls stage")
        if out!=text:file.write_text(out,encoding="utf-8")
    print("GALAXY_NATIVE_GAME_CONTROLS_STAGE PASS")

if __name__=="__main__":main()
