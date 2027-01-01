#!/usr/bin/env python3
"""Stage narrowly bounded original icon font table expansion with actual keyCode."""
import argparse
from pathlib import Path
def one(s,a,b):
    if s.count(a)!=1:raise ValueError("Icons source anchor mismatch: "+repr(a[:100]))
    return s.replace(a,b,1)
def stage(s):
    if 'extern "C" int GalaxyGameSystemIconsCheckpoint' in s:return s
    s=one(s,'#include "X360WipeFixture.hpp"','#include "X360WipeFixture.hpp"\n#if defined(GALAXY_NATIVE_GAME_SYSTEM_ICONS_TEST)\n#include "X360IconsFixture.hpp"\n#endif')
    s=one(s,'extern "C" int GalaxyGameSystemWipeCheckpoint','extern "C" int GalaxyGameSystemIconsCheckpoint(int,const void*,u32,u32,u32) __attribute__((weak));\n#if defined(GALAXY_NATIVE_GAME_SYSTEM_ICONS_TEST)\nextern "C" bool GalaxyDisposeIconsProbe(Ui::ResFont*,const Ui::ResFont::Tables*);\n#endif\nextern "C" int GalaxyGameSystemWipeCheckpoint')
    s=one(s,'static bool sGameHomePreBatteryProof=false;','static bool sGameHomePreBatteryProof=false;\n#if defined(GALAXY_NATIVE_GAME_SYSTEM_ICONS_TEST)\nstatic Ui::ResFont::Tables sOldIconTables{};\n#endif')
    s=one(s,'    const auto probeSystemWipe=wipeSlot;','    const auto probeSystemWipe=wipeSlot;\n    decltype(&GalaxyGameSystemIconsCheckpoint) volatile iconsSlot=&GalaxyGameSystemIconsCheckpoint;\n    const auto probeSystemIcons=iconsSlot;')
    old='''                                                    fontOK=raw&&f&&static_cast<const void*>(f)!=raw&&fontArchive->getResSize(raw)==2208&&f->fileSize==2208&&
                                                        NebulaArena::findFromRoot(fonts[i])==permanent&&NebulaArena::findFromRoot(const_cast<Ui::FontFile*>(f))==permanent&&
                                                        raw[1618]==2+i&&fonts[i]->GetCharWidth('A')==static_cast<int>(2+i)&&fonts[i]->GetFile()->alterGlyph==0;'''
    s=one(s,old,'''#if defined(GALAXY_NATIVE_GAME_SYSTEM_ICONS_TEST)
                                                    if(probeSystemIcons&&i==1){
                                                        namespace ic=galaxy::x360::icons_fixture;
                                                        const u16 endian=0x0102;const bool big=*reinterpret_cast<const u8*>(&endian)==1;
                                                        const auto* expected=big?ic::PictureFont_be:ic::PictureFont;
                                                        fontOK=raw&&f&&static_cast<const void*>(f)!=raw&&fontArchive->getResSize(raw)==sizeof(ic::PictureFont)&&
                                                            f->fileSize==sizeof(ic::PictureFont)&&NebulaArena::findFromRoot(fonts[i])==permanent&&
                                                            NebulaArena::findFromRoot(const_cast<Ui::FontFile*>(f))==permanent&&!memcmp(raw,ic::PictureFont,sizeof(ic::PictureFont))&&
                                                            !memcmp(f,expected,sizeof(ic::PictureFont))&&fonts[i]->GetCharWidth('A')==3&&f->alterGlyph==12;
                                                    }else
#endif
'''+old)
    s=one(s,'''                                                                partOK=partOK&&wipeOK&&!wipeStatus;
                                                            }''','''                                                                partOK=partOK&&wipeOK&&!wipeStatus;
                                                            }
#if defined(GALAXY_NATIVE_GAME_SYSTEM_ICONS_TEST)
                                                            if(probeSystemIcons&&partOK){
                                                                auto* picture=fonts[1];const auto* rawPicture=fontArchive->getResource("PictureFont.brfnt");
                                                                const auto& tables=picture->GetTables();const auto old=sOldIconTables;
                                                                const u16 codes[]={0x30,0x31,0x32,0x49,0x35,0x36,0x48,0x47,0x46,0x43};
                                                                const u32 sheets=tables.sheetNum,glyphs=tables.glyphNum;
                                                                bool iconsOK=old.sheetNum==1&&old.glyphNum==16&&old.pageBlockNum==2&&
                                                                    picture->GetFile()->sheetRow==4&&picture->GetFile()->sheetLine==4&&
                                                                    ownedBy(old.pSheets)&&ownedBy(tables.pSheets)&&ownedBy(tables.pGlyphs)&&ownedBy(tables.pPages)&&ownedBy(tables.pPageBlocks)&&
                                                                    old.pSheets!=tables.pSheets&&old.pGlyphs!=tables.pGlyphs&&old.pPages!=tables.pPages&&old.pPageBlocks!=tables.pPageBlocks&&
                                                                    sheets==22&&glyphs==352&&tables.pageBlockNum==3&&
                                                                    !memcmp(tables.pSheets,old.pSheets,picture->GetFile()->sheetSize)&&
                                                                    !memcmp(tables.pGlyphs,old.pGlyphs,16*sizeof(Ui::FontGlyph));
                                                                for(unsigned i=0;i<10&&iconsOK;++i)iconsOK=picture->FindGlyphIndex(codes[i])==i&&picture->HasGlyph(codes[i]);
                                                                const u32 keys=NEBULA_KEYS;
                                                                if(iconsOK){
                                                                    iconsOK=NebulaIcons::keyCode(-1)==0&&NebulaIcons::keyCode(NEBULA_KEYS)==0&&
                                                                       NebulaIcons::keyCode(NEBULA_KEY_A)==NebulaIcons::cKeyCodeFirst&&
                                                                       NebulaIcons::keyCode(NEBULA_KEYS-1)==NebulaIcons::cKeyCodeFirst+NEBULA_KEYS-1;
                                                                    for(u32 i=0;i<keys&&iconsOK;++i){
                                                                        const auto c=static_cast<u16>(NebulaIcons::cKeyCodeFirst+i);
                                                                        const auto index=picture->FindGlyphIndex(c);
                                                                        iconsOK=picture->HasGlyph(c)&&index>=16&&index<glyphs;
                                                                    }
                                                                    // La pittura CPU originale deve avere scritto almeno un texel nelle nuove sheet; la sheet vecchia resta intatta.
                                                                    const u32 stride=picture->GetFile()->sheetSize;
                                                                    bool painted=false;
                                                                    for(u32 i=1;i<sheets&&!painted;++i)for(u32 at=64;at<stride;++at)if(tables.pSheets[i*stride+at]){painted=true;break;}
                                                                    namespace ic=galaxy::x360::icons_fixture;
                                                                    iconsOK=iconsOK&&painted&&!memcmp(tables.pSheets,old.pSheets,stride)&&
                                                                        rawPicture&&fontArchive->getResSize(rawPicture)==sizeof(ic::PictureFont)&&!memcmp(rawPicture,ic::PictureFont,sizeof(ic::PictureFont));
                                                                }
                                                                const bool disposed=GalaxyDisposeIconsProbe(picture,&old);
                                                                iconsOK=iconsOK&&disposed&&picture->GetTables().pSheets==old.pSheets&&picture->FindGlyphIndex('A')==10;
                                                                const int iconStatus=probeSystemIcons(iconsOK?0:1,this,sheets,glyphs,keys);
                                                                partOK=partOK&&iconsOK&&!iconStatus;
                                                            }
#endif''')
    return one(s,'''    if(sysWipeStop)return; // original wipe constructor only; icons and remaining archive deferred
#endif
    NebulaIcons::init();
    NebulaCutsceneSkip::init();''','''    decltype(&GalaxyGameSystemIconsCheckpoint) volatile sysIconsStop=&GalaxyGameSystemIconsCheckpoint;
    if(sysWipeStop&&!sysIconsStop)return; // original wipe constructor only
#if defined(GALAXY_NATIVE_GAME_SYSTEM_ICONS_TEST)
    if(sysIconsStop)sOldIconTables=mFontHolder->mPictureFont->GetTables();
#endif
#endif
    NebulaIcons::init();
#if defined(GALAXY_NATIVE_GAME_AUDIO_INIT_TEST)
    if(sysIconsStop)return; // original icon font extension only, no later windows
#endif
    NebulaCutsceneSkip::init();''')
def icons(s):
    if 'extern "C" bool GalaxyDisposeIconsProbe' in s:return s
    return s+'''
#if defined(GALAXY_NATIVE_GAME_SYSTEM_ICONS_TEST)
// Solo chiusura del test: il codice originale di installazione e keyCode non cambia.
extern "C" bool GalaxyDisposeIconsProbe(Ui::ResFont* font,const Ui::ResFont::Tables* old) {
    if(!font||!old||sFontState!=FontReady||sFont.mFont!=font||!sFont.mSheets||
       old->pSheets==sFont.mSheets||sHd.mRecord||sHd.mBand||sHd.mSheet!=-1)return false;
    font->SetTables(*old);
    NebulaArena::free(sFont.mSheets,nullptr);
    delete[] sHdWanted.mItems;delete[] sHdDone.mItems;delete[] sCanvasStore.mItems;
    sHdWanted={};sHdDone={};sCanvasStore={};
    sFont={};sFontState=FontUnread;sHdSheetNum=0;sShown={};
    return font->GetTables().pSheets==old->pSheets&&font->GetTables().pGlyphs==old->pGlyphs;
}
#endif
'''
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--tree",required=True,type=Path);p.add_argument("--fixture-header",required=True,type=Path);a=p.parse_args()
    base=a.tree/"native/petari"
    for name,fn in [("src/Game/System/GameSystem.cpp",stage),("src/Game/Screen/NebulaIcons.cpp",icons)]:
        f=base/name;s=f.read_text();new=fn(s)
        if fn(new)!=new:raise ValueError("Non-idempotent icons stage")
        if s!=new:f.write_text(new)
    (base/"src/Game/System/X360IconsFixture.hpp").write_bytes(a.fixture_header.read_bytes())
    print("GALAXY_GAME_SYSTEM_ICONS_STAGE PASS")
