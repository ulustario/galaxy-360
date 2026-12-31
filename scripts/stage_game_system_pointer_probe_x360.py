#!/usr/bin/env python3
"""Stage narrowly bounded original StarPointer constructor diagnostic after game-message init."""
from pathlib import Path
import argparse
import hashlib

# Exact pre-/post-stage SHA hashes and line replacements pin the original source.
PATCHES = {'GameSystem.cpp': ('237c78e8bd691fa26e9a5a570aa49f2b92719eab187d7780635c09fe269edd53',
                    'fbd345a5be1ac60533ba833190972d44755021ab7035e435a4770a4178111f8f',
                    [(74,
                      74,
                      [],
                      ['#include "Game/Screen/StarPointerLayout.hpp"\n',
                       '#include "Game/Screen/StarPointerBlur.hpp"\n',
                       '#include "Game/Screen/StarPointerCommandStream.hpp"\n',
                       '#include "Game/Screen/LayoutGroupCtrl.hpp"\n',
                       '#include "Game/System/ResourceHolder.hpp"\n',
                       '#include "Game/Util/ObjUtil.hpp"\n']),
                     (82,
                      82,
                      [],
                      ['#include "Game/Ui/Animation.hpp"\n',
                       '#if defined(GALAXY_NATIVE_GAME_SYSTEM_POINTER_TEST)\n',
                       '#include "X360PointerFixture.hpp"\n',
                       '#endif\n']),
                     (109,
                      109,
                      [],
                      ['extern "C" int GalaxyGameSystemPointerCheckpoint(int,const void*) '
                       '__attribute__((weak));\n']),
                     (349,
                      349,
                      [],
                      ['    decltype(&GalaxyGameSystemPointerCheckpoint) volatile '
                       'pointerSlot=&GalaxyGameSystemPointerCheckpoint;\n',
                       '    const auto probeSystemPointer=pointerSlot;\n']),
                     (1240,
                      1241,
                      ['                                                        '
                       '!mObjHolder->mStarPointerDirector->mStarPointerLayouts&&\n'],
                      ['                                                        '
                       '(probeSystemPointer?mObjHolder->mStarPointerDirector->mStarPointerLayouts!=nullptr:!mObjHolder->mStarPointerDirector->mStarPointerLayouts)&&\n']),
                     (1260,
                      1261,
                      ['                                                            '
                       '!gameData->findNode("Alpha")&&!mObjHolder->mStarPointerDirector->mStarPointerLayouts;\n'],
                      ['                                                            '
                       '!gameData->findNode("Alpha")&&(probeSystemPointer?mObjHolder->mStarPointerDirector->mStarPointerLayouts!=nullptr:!mObjHolder->mStarPointerDirector->mStarPointerLayouts);\n']),
                     (1270,
                      1270,
                      [],
                      ['#if defined(GALAXY_NATIVE_GAME_SYSTEM_POINTER_TEST)\n',
                       '                                                        '
                       'if(probeSystemPointer&&partOK){\n',
                       '                                                            auto* '
                       'director=mObjHolder->mStarPointerDirector;\n',
                       '                                                            auto* '
                       'ptr=director->mStarPointerLayouts;\n',
                       '                                                            auto* '
                       'guide=director->mGuidance;\n',
                       '                                                            auto '
                       'validActor=[&](LayoutActor* actor,const char* name){\n',
                       '                                                                auto* '
                       'lm=actor?actor->mLayoutManager:nullptr;\n',
                       '                                                                return '
                       'ownedBy(actor)&&ownedBy(lm)&&ownedBy(lm->mLayout)&&lm->mLayoutHolder&&\n',
                       '                                                                    '
                       'lm->mLayoutName&&!strcmp(lm->mLayoutName,name);\n',
                       '                                                            };\n',
                       '                                                            bool '
                       'ptrOK=ownedBy(ptr)&&validActor(guide,"PointerGuidance")&&guide->mGuidePane&&\n',
                       '                                                                '
                       'guide->mFrame1PPane&&guide->mFrame2PPane&&guide->mSpineFrame1P&&guide->mSpineFrame2P&&guide->mSpineGuidance;\n',
                       '                                                            for(int '
                       'i=0;i<2&&ptrOK;++i){\n',
                       '                                                                auto& a=ptr[i];auto* '
                       'num=a.mNumber;\n',
                       '                                                                '
                       'ptrOK=validActor(&a,i==0?"DPDPointer":"DPDPointerSub")&&a.mPadChannel==i&&a.mDirector==director&&\n',
                       '                                                                    '
                       'a.mStarPointerPane&&a.mHandPointerPane&&a.mSpine&&a.mPointerKind==StarPointerKind_StarPointer&&\n',
                       '                                                                    '
                       '(i==0?(a.mPicNozzlePane&&a.mHandArrowPane):(!a.mPicNozzlePane&&!a.mHandArrowPane))&&\n',
                       '                                                                    '
                       'validActor(a.mCommandStream,"CommandStream")&&a.mCommandStream->mScreenPos==&a.mPosition&&\n',
                       '                                                                    '
                       'a.mCommandStream->mPadChannel==i&&!a.mCommandStream->mWorldPos&&\n',
                       '                                                                    '
                       'validActor(num,"DPDPointerNumber")&&num->mParent==&a&&num->mPadChannel==i&&ownedBy(a.mBlur)&&ownedBy(a.mBlur->mTexture);\n',
                       '                                                                if(ptrOK){\n',
                       '                                                                    auto* '
                       'n=num->mLayoutManager;auto* c=n->getPaneCtrl("NumberRoot");\n',
                       '                                                                    auto* '
                       'p=c?c->mAnmPlayerArray[0]:nullptr;\n',
                       '                                                                    '
                       'ptrOK=p&&p->mAnimTransform&&p->mAnimTransform==n->getAnimTransform("Position")&&p->mFrameCtrl.getRate()==0&&\n',
                       '                                                                       '
                       'p->mFrameCtrl.getFrame()==i*10;\n',
                       '                                                                }\n',
                       '                                                            }\n',
                       '                                                            if(ptrOK){\n',
                       '                                                                auto* '
                       'a=ptr[0].mBlur->mTexture;auto* b=ptr[1].mBlur->mTexture;\n',
                       '                                                                auto* '
                       'arc=MR::getArchive("/ObjectData/StarPointerBlur");\n',
                       '                                                                auto* '
                       'rawBlur=arc?arc->getResource("Blur.bti"):nullptr;\n',
                       '                                                                '
                       'ptrOK=a!=b&&a->info()==b->info()&&a->image()==b->image()&&ownedBy(a->info())&&\n',
                       '                                                                    '
                       'ownedBy(a->image())&&rawBlur&&arc->getResSize(rawBlur)==144&&\n',
                       '                                                                    '
                       'rawBlur!=a->image()&&!memcmp(rawBlur,"NBTI",4);\n',
                       '                                                            }\n',
                       '                                                            namespace '
                       'pf=galaxy::x360::pointer_fixture;\n',
                       '                                                            if(ptrOK){\n',
                       '                                                                const char* '
                       'names[]={"DPDPointer","DPDPointerSub","CommandStream","DPDPointerNumber","PointerGuidance"};\n',
                       '                                                                const u8* '
                       'expected[]={pf::DPDPointer,pf::DPDPointerSub,pf::CommandStream,pf::DPDPointerNumber,pf::PointerGuidance};\n',
                       '                                                                const u32 '
                       'sizes[]={sizeof(pf::DPDPointer),sizeof(pf::DPDPointerSub),sizeof(pf::CommandStream),sizeof(pf::DPDPointerNumber),sizeof(pf::PointerGuidance)};\n',
                       '                                                                LayoutManager* '
                       'lm[]={ptr[0].mLayoutManager,ptr[1].mLayoutManager,ptr[0].mCommandStream->mLayoutManager,ptr[0].mNumber->mLayoutManager,guide->mLayoutManager};\n',
                       '                                                                for(unsigned '
                       'i=0;i<5&&ptrOK;++i){\n',
                       '                                                                    '
                       'MR::FormattedName folder("/LayoutData/%s",names[i]),file("%s.brlyt",names[i]);\n',
                       '                                                                    auto* '
                       'holder=lm[i]->mLayoutHolder;\n',
                       '                                                                    const auto* '
                       'entry=holder->mLayoutRes.findFileInfo(file.c_str());\n',
                       '                                                                    auto* '
                       'arc=MR::getArchive(folder.c_str());\n',
                       '                                                                    const auto* '
                       'raw=arc?arc->getResource(file.c_str()):nullptr;\n',
                       '                                                                    '
                       'ptrOK=ownedBy(holder)&&arc&&raw&&entry&&entry->mData==raw&&entry->mResource==raw&&\n',
                       '                                                                        '
                       'entry->mSize==sizes[i]&&arc->getResSize(raw)==sizes[i]&&!memcmp(raw,expected[i],sizes[i]);\n',
                       '                                                                }\n',
                       '                                                                auto* '
                       'm0=ptr[0].mNumber->mLayoutManager;auto* m1=ptr[1].mNumber->mLayoutManager;\n',
                       '                                                                auto* '
                       'c0=ptr[0].mCommandStream->mLayoutManager;auto* '
                       'c1=ptr[1].mCommandStream->mLayoutManager;\n',
                       '                                                                auto* '
                       'a0=m0->getAnimTransform("Position");auto* a1=m1->getAnimTransform("Position");\n',
                       '                                                                auto* '
                       'posEntry=m0->mLayoutHolder->mAnimRes.findFileInfo("Position.brlan");\n',
                       '                                                                auto* '
                       'posArc=MR::getArchive("/LayoutData/DPDPointerNumber");\n',
                       '                                                                const auto* '
                       'posRaw=posArc?posArc->getResource("Position.brlan"):nullptr;\n',
                       '                                                                '
                       'ptrOK=ptrOK&&m0!=m1&&m0->mLayout!=m1->mLayout&&m0->mLayoutHolder==m1->mLayoutHolder&&\n',
                       '                                                                    '
                       'c0!=c1&&c0->mLayout!=c1->mLayout&&c0->mLayoutHolder==c1->mLayoutHolder&&\n',
                       '                                                                    '
                       'a0&&a1&&a0!=a1&&a0->mpRes!=a1->mpRes&&ownedBy(a0->mpRes)&&ownedBy(a1->mpRes)&&\n',
                       '                                                                    '
                       'posEntry&&posRaw&&posEntry->mData==posRaw&&posEntry->mSize==128&&posArc->getResSize(posRaw)==128&&\n',
                       '                                                                    '
                       'posRaw!=a0->mpRes&&posRaw!=a1->mpRes&&!memcmp(posRaw,pf::Position,sizeof(pf::Position));\n',
                       '                                                                auto* '
                       'bh=MR::createAndAddResourceHolder("StarPointerBlur");\n',
                       '                                                                const auto* '
                       'be=bh?bh->mFileInfoTable->findFileInfo("Blur.bti"):nullptr;\n',
                       '                                                                auto* '
                       'bt=ptr[0].mBlur->mTexture;\n',
                       '                                                                auto* '
                       'ba=MR::getArchive("/ObjectData/StarPointerBlur");\n',
                       '                                                                const auto* '
                       'br=ba?ba->getResource("Blur.bti"):nullptr;\n',
                       '                                                                '
                       'ptrOK=ptrOK&&ownedBy(bh)&&bh->mArena==permanent&&be&&br&&be->mResource==bt->info()&&be->mData==br&&\n',
                       '                                                                    '
                       'be->mSize==sizeof(pf::Blur)&&ba->getResSize(br)==sizeof(pf::Blur)&&!memcmp(br,pf::Blur,sizeof(pf::Blur))&&\n',
                       '                                                                    '
                       'bt->getWidth()==4&&bt->getHeight()==4;\n',
                       '                                                                const u16 '
                       'endian=0x0102;const bool big=*reinterpret_cast<const u8*>(&endian)==1;\n',
                       '                                                                const auto* '
                       'expectedAnim=big?pf::Position_be:pf::Position;\n',
                       '                                                                const auto* '
                       'expectedBlur=big?pf::Blur_be:pf::Blur;\n',
                       '                                                                '
                       'ptrOK=ptrOK&&!memcmp(a0->mpRes,expectedAnim,sizeof(pf::Position))&&\n',
                       '                                                                    '
                       '!memcmp(a1->mpRes,expectedAnim,sizeof(pf::Position))&&\n',
                       '                                                                    '
                       '!memcmp(bt->image()-64,expectedBlur,sizeof(pf::Blur));\n',
                       '                                                            }\n',
                       '                                                            // This bounded '
                       'diagnostic ends before pointer updates/draw or archive-complete.\n',
                       '                                                            // NameObj descriptors '
                       'never outlive their owners; clear registry before explicit reverse disposal.\n',
                       '                                                            list->clearArray();\n',
                       '                                                            auto '
                       'releaseLayout=[](LayoutActor* actor){\n',
                       '                                                                if(!actor)return;\n',
                       '                                                                auto* '
                       'lm=actor->mLayoutManager;\n',
                       '                                                                if(lm){\n',
                       '                                                                    for(u32 '
                       'j=0;j<lm->mPaneStateNum;++j){\n',
                       '                                                                        auto& '
                       'st=lm->mPaneStates[j];\n',
                       '                                                                        '
                       'if(st.mPaneCtrl){\n',
                       '                                                                            for(int '
                       'k=0;k<st.mPaneCtrl->mAnmPlayerArray.size();++k)delete '
                       'st.mPaneCtrl->mAnmPlayerArray[k];\n',
                       '                                                                            delete '
                       'st.mPaneCtrl;\n',
                       '                                                                        }\n',
                       '                                                                        for(auto* '
                       'link=st.mGroupCtrlLink;link;){auto* next=link->mNext;delete link;link=next;}\n',
                       '                                                                        delete[] '
                       'st.mMtxRef;\n',
                       '                                                                    }\n',
                       '                                                                    for(u32 '
                       'j=0;j<lm->mGroupCtrlCount;++j){auto* g=lm->mGroupCtrlList[j];if(g){\n',
                       '                                                                        for(int '
                       'k=0;k<g->mAnmPlayerArray.size();++k)delete g->mAnmPlayerArray[k];delete g;\n',
                       '                                                                    }}\n',
                       '                                                                    delete[] '
                       'lm->mPaneStates;delete[] lm->mGroupCtrlList;delete[] lm->mAnimTransList;delete[] '
                       'lm->mLayoutName;\n',
                       '                                                                    delete '
                       'lm->mLayout;delete lm;actor->mLayoutManager=nullptr;\n',
                       '                                                                }\n',
                       '                                                                delete '
                       'actor->mSpine;actor->mSpine=nullptr;\n',
                       '                                                            };\n',
                       '                                                            if(guide){delete '
                       'guide->mSpineFrame1P;delete guide->mSpineFrame2P;delete '
                       'guide->mSpineGuidance;releaseLayout(guide);delete '
                       'guide;director->mGuidance=nullptr;}\n',
                       '                                                            if(ptr){for(int '
                       'i=1;i>=0;--i){\n',
                       '                                                                auto& '
                       'a=ptr[i];releaseLayout(a.mNumber);delete a.mNumber;\n',
                       '                                                                '
                       'releaseLayout(a.mCommandStream);delete a.mCommandStream;\n',
                       '                                                                if(a.mBlur){delete '
                       'a.mBlur->mTexture;delete[] a.mBlur->mBlurPoints;delete[] '
                       'a.mBlur->mBlurThicks;delete[] a.mBlur->mBlurTexCoords;delete a.mBlur;}\n',
                       '                                                                releaseLayout(&a);\n',
                       '                                                            }delete[] '
                       'ptr;director->mStarPointerLayouts=nullptr;}\n',
                       '                                                            '
                       'ptrOK=ptrOK&&!director->mStarPointerLayouts&&!director->mGuidance;\n',
                       '                                                            const int '
                       'ptrStatus=probeSystemPointer(ptrOK?0:1,this);\n',
                       '                                                            '
                       'partOK=partOK&&ptrOK&&!ptrStatus;\n',
                       '                                                        }\n',
                       '#endif\n',
                       '\n'])]),
 'GameSystemObjHolder.cpp': ('ba6caa4625c4541a61c070edbe1d91763fc3c1c40a3dcd77a435b6b593201b14',
                             'cad4cccd6b2b8a0910a860c5d00fb3c6b336b306d31803c44156ca348a2f8cda',
                             [(29,
                               29,
                               [],
                               ['extern "C" int GalaxyGameSystemPointerCheckpoint(int,const void*) '
                                '__attribute__((weak));\n']),
                              (42,
                               43,
                               ['    if(messageStop)return; // actual message initialization only, pointer '
                                'layouts deferred\n'],
                               ['    decltype(&GalaxyGameSystemPointerCheckpoint) volatile '
                                'pointerStop=&GalaxyGameSystemPointerCheckpoint;\n',
                                '    if(messageStop&&!pointerStop)return; // actual message initialization '
                                'only\n']),
                              (45,
                               45,
                               [],
                               ['#if defined(GALAXY_NATIVE_GAME_SYSTEM_PARTICLE_TEST)\n',
                                '    if(pointerStop)return;\n',
                                '#endif\n'])])}
HEADER_SHA = '981dbd4b6af822c9e57123dc39ebe450d8a51f19811d0ab9690074376b2f7feb'

def digest(data):
    return hashlib.sha256(data).hexdigest()

def stage(name, data):
    before, after, ops = PATCHES[name]
    if digest(data)==after:
        return data
    if digest(data)!=before:
        raise ValueError(f"{name}: unexpected pre-pointer stage")
    lines=data.decode().splitlines(keepends=True)
    for i,j,old,new in reversed(ops):
        if lines[i:j]!=old:
            raise ValueError(f"{name}:{i}: source mismatch")
        lines[i:j]=new
    result="".join(lines).encode()
    if digest(result)!=after:
        raise ValueError(f"{name}: stage digest mismatch")
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tree", required=True, type=Path)
    parser.add_argument("--fixture-header", required=True,type=Path)
    args=parser.parse_args()
    base=args.tree/"native/petari/src/Game/System"
    header=args.fixture_header.read_bytes()
    if digest(header)!=HEADER_SHA:
        raise ValueError("unexpected independent pointer fixture header")
    results={name:stage(name,(base/name).read_bytes()) for name in PATCHES}
    for name,result in results.items():
        if stage(name,result)!=result:
            raise ValueError("pointer stage is not idempotent")
        (base/name).write_bytes(result)
    (base/"X360PointerFixture.hpp").write_bytes(header)
    print("GALAXY_GAME_SYSTEM_POINTER_STAGE PASS")

if __name__=="__main__":
    main()
