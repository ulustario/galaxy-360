#!/usr/bin/env python3
"""Stage first original SystemArchive initialization instruction only, with mounted synthetic fonts."""
from pathlib import Path
import argparse

def one(s,a,b):
    if s.count(a)!=1: raise ValueError("Original SystemArchive font anchor mismatch: "+repr(a[:100]))
    return s.replace(a,b,1)

def stage(s):
    mark='extern "C" int GalaxyGameSystemFontsCheckpoint'
    if mark in s:
        if s.count(mark)!=1: raise ValueError("Duplicate system fonts hook")
        return s
    s=one(s,'extern "C" int GalaxyGameBootStartCheckpoint',mark+'(int,const void*,u32) __attribute__((weak));\nextern "C" int GalaxyGameBootStartCheckpoint')
    s=one(s,'    const auto probeBootStart=bootStartSlot;', '''    const auto probeBootStart=bootStartSlot;
    decltype(&GalaxyGameSystemFontsCheckpoint) volatile systemFontsSlot=&GalaxyGameSystemFontsCheckpoint;
    const auto probeSystemFonts=systemFontsSlot;''')
    s=one(s,'                                            loaded=loaded&&started&&!startStatus;', '''                                            loaded=loaded&&started&&!startStatus;
                                            if(probeSystemFonts&&loaded){
                                                auto* oldEmbedded=mFontHolder->mEmbeddedMessageFont;
                                                auto* oldFolder=mFontHolder->mEmbeddedFontFolder;
                                                const auto oldFile=reinterpret_cast<uintptr_t>(oldEmbedded?oldEmbedded->GetFile():nullptr);
                                                // Actual first original instruction, guarded return in that method;
                                                // never execute the stock archive-complete nerve in this partial gate.
                                                initAfterSystemArchiveLoaded();
                                                auto* fontArchive=MR::getArchive("/LayoutData/Font");
                                                Ui::ResFont* fonts[]={mFontHolder->mMessageFont,mFontHolder->mPictureFont,mFontHolder->mMenuFont,mFontHolder->mNumberFont,mFontHolder->mCinemaFont};
                                                const char* paths[]={"MessageFont26.brfnt","PictureFont.brfnt","MenuFont64.brfnt","NumberFont.brfnt","CinemaFont26.brfnt"};
                                                bool fontOK=oldEmbedded&&oldFolder&&oldFile&&!mFontHolder->mEmbeddedMessageFont&&mFontHolder->getMessageFont()==fonts[0]&&fontArchive&&
                                                    isNerve(GET_NERVE(GameSystem,GameSystemLoadSystemArchive))&&!isDoneLoadSystemArchive()&&!mObjHolder->mParticleResHolder;
                                                if(fontOK){
                                                    // The stock method removed the old embedded copy before deleting its holder.
                                                    void* reused=permanent->alloc(probeFontSize,32);
                                                    fontOK=reinterpret_cast<uintptr_t>(reused)==oldFile;
                                                    permanent->free(reused);
                                                }
                                                u32 count=0;
                                                for(unsigned i=0;i<5&&fontOK;++i){
                                                    const auto* raw=static_cast<const u8*>(fontArchive->getResource(paths[i]));
                                                    const auto* f=fonts[i]?fonts[i]->GetFile():nullptr;
                                                    fontOK=raw&&f&&static_cast<const void*>(f)!=raw&&fontArchive->getResSize(raw)==2208&&f->fileSize==2208&&
                                                        NebulaArena::findFromRoot(fonts[i])==permanent&&NebulaArena::findFromRoot(const_cast<Ui::FontFile*>(f))==permanent&&
                                                        raw[1618]==2+i&&fonts[i]->GetCharWidth('A')==static_cast<int>(2+i)&&fonts[i]->GetFile()->alterGlyph==0;
                                                    for(unsigned j=0;j<i&&fontOK;++j)fontOK=fonts[i]!=fonts[j]&&f!=fonts[j]->GetFile();
                                                    if(fontOK)++count;
                                                }
                                                const int fontsStatus=probeSystemFonts(fontOK&&count==5?0:1,this,count);
                                                // Original deletes old embedded folder but leaves pointer stale; no additional delete.
                                                mFontHolder->mEmbeddedFontFolder=nullptr;
                                                for(auto* font:fonts){if(font){font->RemoveResource();delete font;}}
                                                mFontHolder->mMessageFont=mFontHolder->mPictureFont=mFontHolder->mMenuFont=mFontHolder->mNumberFont=mFontHolder->mCinemaFont=nullptr;
                                                loaded=loaded&&fontOK&&!fontsStatus;
                                            }''')
    s=one(s,'''void GameSystem::initAfterSystemArchiveLoaded() {
    mFontHolder->createFontFromFile();''','''void GameSystem::initAfterSystemArchiveLoaded() {
    mFontHolder->createFontFromFile();
#if defined(GALAXY_NATIVE_GAME_AUDIO_INIT_TEST)
    decltype(&GalaxyGameSystemFontsCheckpoint) volatile sysFontStop=&GalaxyGameSystemFontsCheckpoint;
    if(sysFontStop)return; // explicitly partial diagnostic, no stock completion
#endif''')
    return s

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--tree",required=True,type=Path);a=p.parse_args()
    f=a.tree/"native/petari/src/Game/System/GameSystem.cpp";s=f.read_text();new=stage(s)
    if stage(new)!=new:raise ValueError("Non-idempotent original system fonts stage")
    if s!=new:f.write_text(new)
    print("GALAXY_GAME_SYSTEM_FONTS_STAGE PASS")
