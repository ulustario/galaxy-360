#!/usr/bin/env python3
"""Verifica host del reale attach C e funzioni loader stageate.
I callback estranei al gate sono sentinelle (non una prova di boot)."""
import argparse
from pathlib import Path
import tempfile
import shutil
import subprocess
import stage_static_module_x360

FILES=(
    'native/host/host_main.cpp','runtime/src/mod_plugins.cpp',
    'native/petari/src/Game/System/NebulaModule.c','native/petari/src/Game/System/NebulaFormat.c',
    'native/include/nebula_game_api.h','native/include/nebula_module.h','native/include/nebula_format.h',
    'native/include/nebula_types.h','native/include/nebula_frame_list.h','native/include/nebula_limits.h',
    'runtime/src/render/materials/nebula_limits.hlsli','native/include/nebula_mod_api.h',
    'runtime/include/galaxy/mod_plugins.h','runtime/include/galaxy/mods.h',
    'runtime/include/galaxy/luma.h','runtime/include/galaxy/texture_categories.h',
)
def run(args,**kw):
    return subprocess.run([str(s) for s in args],check=True,**kw)
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--tree',type=Path,required=True)
    a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='galaxy-static-attach-') as td:
        t=Path(td)
        for f in FILES:
            out=t/f;out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(a.tree/f,out)
        stage_static_module_x360.stage(t)
        host=t/FILES[0];mods=t/FILES[1]
        h=host.read_text();m=mods.read_text()
        stage_static_module_x360.stage(t)
        assert host.read_text()==h and mods.read_text()==m
        # I corpi del vero loader, non una copia riscritta per il test.
        struct='struct Module {'+h.split('struct Module {',1)[1].split('Module gModule;',1)[0]+'Module gModule;'
        loader='void load_module('+h.split('void load_module(',1)[1].split('\n#if defined(NEBULA_HOST_RENDERER)',1)[0]
        assert 'binary mods are not supported on Xbox 360' in h
        assert 'dynamic overlay cooking is not supported on Xbox 360' in h
        assert 'const auto game_api=&nebula_game_mod_api;' in h
        fixture=r'''
#include <nebula_game_api.h>
#include <nebula_module.h>
#include <nebula_mod_api.h>
#include "galaxy/mod_plugins.h"
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <stdexcept>
namespace fs=std::filesystem;
[[noreturn]] void die(const char* s,...) { throw std::runtime_error(s); }
'''
        fixture+=struct+'\n'+loader+r'''
static unsigned ticks=0,changed=0,texts=0;
static std::string log_line;
extern "C" void nebula_game_main(){std::abort();} // game logic outside this gate
extern "C" void nebula_game_sound_frame(){++ticks;}
extern "C" uint32_t nebula_game_mii_valid(const NebulaMii*){return 17;}
#ifndef OMIT_MII_CHANGED
extern "C" void nebula_game_mii_changed(){++changed;}
#endif
static int32_t add_text(const char* id,const char* words){
    assert(std::strcmp(id,"fixture")==0&&std::strcmp(words,"synthetic")==0);
    ++texts;return 0;
}
static NebulaModApi api{};
extern "C" const NebulaModApi* nebula_game_mod_api(){return &api;}
namespace galaxy::mods {
std::filesystem::path mods_folder(){std::abort();} // nessun file plugin nel gate
}
int main(){
    load_module({});
    assert(gModule.module==nullptr&&gModule.attach==&nebula_game_attach&&gModule.run==&nebula_game_run);
    assert(gModule.attach(nullptr)==0&&nebula_host()==nullptr);
    NebulaHostServices services{};services.version=NEBULA_GAME_API_VERSION;services.size=sizeof(services)-1;
    assert(gModule.attach(&services)==0&&nebula_host()==nullptr);
    services.size=sizeof(services);services.version=NEBULA_GAME_API_VERSION-1;
    assert(gModule.attach(&services)==0&&nebula_host()==nullptr);
    services.version=NEBULA_GAME_API_VERSION;
    assert(gModule.attach(&services)==NEBULA_GAME_API_VERSION&&nebula_host()==&services);
    gModule.audio_tick();assert(ticks==1);
    NebulaMii mii{};assert(gModule.mii_valid(&mii)==17);
    gModule.mii_changed();assert(changed==1);
    bool rejected=false;
    try{load_module("game:/foreign.xex");}catch(const std::runtime_error& e){rejected=std::strstr(e.what(),"not supported")!=nullptr;}
    assert(rejected);
    // Data-only rows transit through the genuine staged mod_plugins.cpp.
    api.size=sizeof(api);api.add_text=add_text;
    galaxy::mods::ModRows rows;rows.texts.push_back({"fixture","synthetic",""});
    auto logger=[](const char* s){log_line=s;};
    assert(galaxy::mods::start_plugins({},rows,nebula_game_mod_api(),nullptr,logger)==0&&texts==1);
    galaxy::mods::PluginFile plugin;plugin.mod_id="fixture";plugin.path="game:/no-binary.so";
    assert(galaxy::mods::start_plugins({plugin},{},nebula_game_mod_api(),nullptr,logger)==0);
    assert(log_line.find("binary mods are not supported")!=std::string::npos);
    assert(galaxy::mods::plugin_at(reinterpret_cast<const void*>(&nebula_game_attach))==nullptr);
    std::puts("GALAXY_XSDK_STATIC_MODULE_HOST PASS: actual attach ABI, five bound exports, mod API/data rows, binary module/plugin rejected");
}
'''
        f=t/'fixture.cpp';f.write_text(fixture)
        # GCC C non offre il builtin Clang. Memcpy rappresentazione, senza
        # alterare l'algoritmo originale del formatter usato da NebulaModule.
        bc=t/'bitcast.h'
        bc.write_text('#include <string.h>\n#define __builtin_bit_cast(T, value) ({ __auto_type src_=(value); T dst_; _Static_assert(sizeof(dst_)==sizeof(src_), "size"); memcpy(&dst_, &src_, sizeof(dst_)); dst_; })\n')
        inc=t/'native/include';rt=t/'runtime/include'
        run(['gcc','-std=gnu11','-I'+str(inc),'-include',inc/'nebula_format.h','-c',t/FILES[2],'-o',t/'module.o'])
        run(['gcc','-std=gnu11','-I'+str(inc),'-include',bc,'-c',t/FILES[3],'-o',t/'format.o'])
        args=['g++','-std=c++20','-DNEBULA_XBOX360=1','-I'+str(inc),'-I'+str(rt),'-fsanitize=undefined','-fno-sanitize-recover=all']
        run([*args,'-c',mods,'-o',t/'mods.o'])
        syms=run(['nm','-u',t/'mods.o'],capture_output=True,text=True).stdout
        for symbol in ('dlopen','dlsym','dlclose','dladdr','dlerror','hook_function'):
            assert symbol not in syms,(symbol,syms)
        objs=[t/'module.o',t/'format.o',t/'mods.o']
        run([*args,f,*objs,'-o',t/'test']);run([t/'test'])
        bad=subprocess.run([str(x) for x in [*args,'-DOMIT_MII_CHANGED=1',f,*objs,'-o',t/'missing']],capture_output=True,text=True)
        assert bad.returncode!=0 and 'nebula_game_mii_changed' in bad.stderr and not (t/'missing').exists()
        print('GALAXY_XSDK_STATIC_MODULE_NEGATIVE PASS: omitted game export rejected by actual linker')
if __name__=='__main__':main()
