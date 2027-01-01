#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Capture the same strict embedded-font allocation reuse at its actual retirement boundary."""
from pathlib import Path
import argparse
MARK='static bool sGameSystemFontRetired=false;'
LATE='''                                                    void* reused=permanent->alloc(probeFontSize,32);
                                                    fontOK=reinterpret_cast<uintptr_t>(reused)==oldFile;
                                                    permanent->free(reused);'''
FUTURE_LATE='''#if defined(GALAXY_NATIVE_GAME_SYSTEM_SELECT_PREFIX_TEST)
                                                    if(probeSystemSelectPrefix)fontOK=sSelectFontRetired;
                                                    else
#endif
                                                    {
'''+ '\n'.join('    '+line for line in LATE.splitlines()) +'''
                                                    }'''
FUTURE_BOUNDARY='''#if defined(GALAXY_NATIVE_GAME_SYSTEM_SELECT_PREFIX_TEST)
    decltype(&GalaxyGameSystemSelectPrefixCheckpoint) volatile selectFontStop=&GalaxyGameSystemSelectPrefixCheckpoint;
    const auto* oldEmbedded=mFontHolder->mEmbeddedMessageFont;const auto* old=oldEmbedded?oldEmbedded->GetFile():nullptr;
    const uintptr_t retired= reinterpret_cast<uintptr_t>(old);const u32 size=old?old->fileSize:0;
#endif
    mFontHolder->createFontFromFile();
#if defined(GALAXY_NATIVE_GAME_SYSTEM_SELECT_PREFIX_TEST)
    if(selectFontStop){
        // Observe retirement at its actual source boundary, before later emitter allocations may reuse the block.
        auto* permanent=Arenas::permanent();void* reused=size?permanent->alloc(size,32):nullptr;
        sSelectFontRetired=retired&&size==2208&&reinterpret_cast<uintptr_t>(reused)==retired&&!mFontHolder->mEmbeddedMessageFont;
        if(reused)permanent->free(reused);
    }
#endif'''
BOUNDARY='''#if defined(GALAXY_NATIVE_GAME_AUDIO_INIT_TEST)
    decltype(&GalaxyGameSystemFontsCheckpoint) volatile retireProbe=&GalaxyGameSystemFontsCheckpoint;
    const auto* embedded=retireProbe?mFontHolder->mEmbeddedMessageFont:nullptr;
    const auto* old=embedded?embedded->GetFile():nullptr;
    const uintptr_t retired=reinterpret_cast<uintptr_t>(old);
    const u32 size=old?old->fileSize:0;
    if(retireProbe)sGameSystemFontRetired=false;
#endif
    mFontHolder->createFontFromFile();
#if defined(GALAXY_NATIVE_GAME_AUDIO_INIT_TEST)
    if(retireProbe){
        // ResFont::RemoveResource retires the old allocation during the stock method.
        // Test the identical LIFO arena reuse before any later layout/particle/model allocations.
        auto* permanent=Arenas::permanent();
        void* reused=permanent&&size==2208?permanent->alloc(size,32):nullptr;
        sGameSystemFontRetired=retired&&size==2208&&reinterpret_cast<uintptr_t>(reused)==retired&&!mFontHolder->mEmbeddedMessageFont;
        nebula_log("GALAXY_FONT_RETIREMENT bytes=%u old=%p recycled=%p exact=%u\\n",size,reinterpret_cast<void*>(retired),reused,static_cast<u32>(sGameSystemFontRetired));
        if(reused)permanent->free(reused);
    }
#endif'''
def one(s,a,b):
 if s.count(a)!=1:raise ValueError('Original font retirement anchor mismatch: '+a[:120])
 return s.replace(a,b,1)
def stage(s):
 if MARK in s:return s
 # Applied after all other optional archive stages, including the independent Select prefix.
 if FUTURE_BOUNDARY in s:
  s=one(s,FUTURE_BOUNDARY,'    mFontHolder->createFontFromFile();')
  s=one(s,'#if defined(GALAXY_NATIVE_GAME_SYSTEM_SELECT_PREFIX_TEST)\nstatic bool sSelectFontRetired=false;\n#endif\n','')
  s=one(s,FUTURE_LATE,LATE)
 s=one(s,'static int sGameInitProbeStatus=-1;','static int sGameInitProbeStatus=-1;\n'+MARK)
 s=one(s,LATE,'                                                    fontOK=sGameSystemFontRetired;')
 s=one(s,'    mFontHolder->createFontFromFile();',BOUNDARY)
 # Preserve strict old pointer, independent native bytes/widths, five distinct fonts and every later gate.
 s=one(s,'                                                const int fontsStatus=probeSystemFonts(fontOK&&count==5?0:1,this,count);','''                                                nebula_log("GALAXY_FONT_RETIREMENT_VALIDATION exact=%u fonts=%u strict=%u\\n",static_cast<u32>(sGameSystemFontRetired),count,static_cast<u32>(fontOK));
                                                const int fontsStatus=probeSystemFonts(fontOK&&count==5?0:1,this,count);''')
 return s
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--tree',type=Path,required=True);a=p.parse_args();f=a.tree/'native/petari/src/Game/System/GameSystem.cpp';s=f.read_text();new=stage(s);assert stage(new)==new;f.write_text(new);print('GALAXY_SYSTEM_FONT_RETIREMENT_STAGE PASS')
