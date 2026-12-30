#!/usr/bin/env python3
"""Real pinned libc + private math provider host link; no game data."""
import argparse
from pathlib import Path
import tempfile
import subprocess

def run(x,**kw):return subprocess.run([str(s) for s in x],check=True,**kw)
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--tree',type=Path,required=True)
    a=p.parse_args()
    repo=Path(__file__).resolve().parents[1];tree=a.tree.resolve()
    scope=repo/'ports/xbox360/native_math'
    with tempfile.TemporaryDirectory(prefix='galaxy-game-crt-') as td:
        t=Path(td)
        inc=['-I'+str(scope),'-I'+str(tree/'native/include'),'-I'+str(tree/'native/math/include')]
        common=['gcc','-std=gnu11','-O2','-fno-builtin','-fno-fast-math','-ffp-contract=off',*inc]
        run([*common,'-c',tree/'native/math/src/nebula_libc.c','-o',t/'crt.o'])
        run([*common,'-DNEBULA_LIBM_SOURCE="'+str(tree/'native/math/src/nebula_libm.c')+'"','-c',scope/'native_libm.c','-o',t/'math.o'])
        run(['g++','-std=c++17',*inc,'-c',repo/'ports/xbox360/petari_math/sincos_private.cpp','-o',t/'sincos.o'])
        game=t/'game.c';game.write_text(r'''
#include <string.h>
#include <math.h>
int game_bytes(char* dest, const char* src){memcpy(dest+1,src+1,11);memmove(dest+3,dest+1,8);return memcmp(dest+3,src+1,8);}
float game_sin(float v){return sinf(v);}
''')
        run([*common,'-c',game,'-o',t/'game.o'])
        run(['ar','rcs',t/'raw.a',t/'crt.o',t/'math.o',t/'sincos.o',t/'game.o'])
        tool=repo/'scripts/isolate_game_crt.py'
        options=['--nm','nm','--objcopy','objcopy','--ranlib','ranlib','--host-audit']
        run(['python3',tool,t/'raw.a',t/'isolated.a',*options])
        test=t/'test.cpp';test.write_text(r'''
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstring>
extern "C" int game_bytes(char*,const char*);
extern "C" float game_sin(float);
extern "C" void* __galaxy_game_crt_memcpy(void*,const void*,size_t);
int main(){char dest[32]{},src[32]="abcdefghijklmno";assert(game_bytes(dest,src)==0);
    assert(&std::memcpy!=&__galaxy_game_crt_memcpy);
    assert(std::abs(game_sin(.3f)-std::sin(.3f))<.000001f);
    std::puts("GALAXY_GAME_CRT_HOST PASS: unaligned copies, private libm, separate host CRT");}
''')
        run(['g++','-std=c++17','-fsanitize=undefined',test,t/'isolated.a','-o',t/'test'])
        run([t/'test'])
        syms=run(['nm','-g','--defined-only',t/'test'],capture_output=True,text=True).stdout.splitlines()
        assert not any(l.endswith(' T memcpy') or l.endswith(' T sinf') for l in syms)
        assert any(l.endswith(' T __galaxy_game_crt_memcpy') for l in syms)
        assert any(l.endswith(' T galaxy_nebula_sinf') for l in syms)
        # Provider incompleto deve essere rifiutato, non ricadere nel CRT.
        run(['ar','rcs',t/'bad.a',t/'crt.o',t/'game.o'])
        out=t/'negative.a';out.write_bytes(b'old output preserved')
        r=subprocess.run([str(x) for x in ['python3',tool,t/'bad.a',out,*options]],capture_output=True,text=True)
        assert r.returncode!=0 and 'libm privata richiesta' in r.stderr and out.read_bytes()==b'old output preserved'
        print('GALAXY_GAME_CRT_NEGATIVE PASS: missing private provider rejected, old output preserved')
if __name__=='__main__':main()
