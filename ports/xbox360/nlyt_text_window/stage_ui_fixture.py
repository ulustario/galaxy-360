#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import argparse
p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();s=a.input.read_text()
def replace(old,new):
 global s
 if s.count(old)!=1:raise ValueError("Host fixture anchor mismatch")
 s=s.replace(old,new,1)
replace('#include "arena_memory_x360.hpp"','#include "arena_memory_x360.hpp"\n#if defined(GALAXY_NATIVE_TEXT_WINDOW_HOST_TEST)\n#include "synthetic_text_window.hpp"\n#include "synthetic_tpl.hpp"\n#if !defined(GALAXY_NATIVE_GAME_SYSTEM_FONTS_HOST_TEST) || defined(GALAXY_NATIVE_GAME_SYSTEM_PARTICLE_HOST_TEST) || defined(GALAXY_NATIVE_GAME_SYSTEM_ICONS_HOST_TEST)\n#error "TextWindow fixture stops at actual SystemFonts"\n#endif\n#endif')
replace('        ,{},{},{},{},{},{},{}\n#ifdef GALAXY_NATIVE_GAME_SYSTEM_PARTICLE_HOST_TEST','        ,{},{},{},{},{},{},{}\n#ifdef GALAXY_NATIVE_TEXT_WINDOW_HOST_TEST\n        ,{},{},{},{},{}\n#endif\n#ifdef GALAXY_NATIVE_GAME_SYSTEM_PARTICLE_HOST_TEST')
replace('    static_assert(count==36);','#ifdef GALAXY_NATIVE_TEXT_WINDOW_HOST_TEST\n    static_assert(count==41);\n#else\n    static_assert(count==36);\n#endif')
anchor='    for(unsigned i=0;i<5;++i)nodes[31+i]={fontNames[i],fontPaths[i],system_fonts_pos+i*font_size,font_size,0,0,0,0};'
if anchor not in s:
 anchor='    for(unsigned i=0;i<5;++i)nodes[31+i]={fontNames[i],fontPaths[i],systemFontOffset(i),i==1?picture_size:font_size,0,0,0,0};'
replace(anchor,anchor+'''
#ifdef GALAXY_NATIVE_TEXT_WINDOW_HOST_TEST
    namespace tw=galaxy::x360::text_window_fixture;
    constexpr U64 text_pos=system_fonts_pos+system_fonts_size,window_pos=text_pos+sizeof(tw::SyntheticText),tpl_pos=window_pos+sizeof(tw::SyntheticWindow);
    constexpr U64 ui_size=sizeof(tw::SyntheticText)+sizeof(tw::SyntheticWindow)+sizeof(synthetic_tpl);
    nodes[0].size+=ui_size;nodes[29].size+=ui_size;
    nodes[36]={"SyntheticText","LayoutData/SyntheticText",text_pos,sizeof(tw::SyntheticText),0,3,0,0};
    nodes[37]={"SyntheticWindow","LayoutData/SyntheticWindow",window_pos,sizeof(tw::SyntheticWindow)+sizeof(synthetic_tpl),0,3,0,0};
    nodes[38]={"SyntheticText.brlyt","LayoutData/SyntheticText/SyntheticText.brlyt",text_pos,sizeof(tw::SyntheticText),0,NEBULA_ASSET_KIND_LAYOUT<<8,0,0};
    nodes[39]={"SyntheticWindow.brlyt","LayoutData/SyntheticWindow/SyntheticWindow.brlyt",window_pos,sizeof(tw::SyntheticWindow),0,NEBULA_ASSET_KIND_LAYOUT<<8,0,0};
    nodes[40]={"Color.tpl","LayoutData/SyntheticWindow/Color.tpl",tpl_pos,sizeof(synthetic_tpl),0,NEBULA_ASSET_KIND_OTHER<<8,0,0};
#endif''')
replace('    const U64 ix=meta_end+system_fonts_size;','#ifdef GALAXY_NATIVE_TEXT_WINDOW_HOST_TEST\n    const U64 ix=meta_end+system_fonts_size+ui_size;\n#else\n    const U64 ix=meta_end+system_fonts_size;\n#endif')
replace('    }\n#ifdef GALAXY_NATIVE_GAME_SYSTEM_PARTICLE_HOST_TEST\n    // Canonical empty ParticleIr','''    }
#ifdef GALAXY_NATIVE_TEXT_WINDOW_HOST_TEST
    std::memcpy(bytes.data()+text_pos,tw::SyntheticText,sizeof(tw::SyntheticText));
    std::memcpy(bytes.data()+window_pos,tw::SyntheticWindow,sizeof(tw::SyntheticWindow));
    std::memcpy(bytes.data()+tpl_pos,synthetic_tpl,sizeof(synthetic_tpl));
#endif
#ifdef GALAXY_NATIVE_GAME_SYSTEM_PARTICLE_HOST_TEST
    // Canonical empty ParticleIr''')
a.output.write_text(s)
