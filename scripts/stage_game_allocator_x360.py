#!/usr/bin/env python3
"""Wiring dell'archive gioco isolato per il titolo xsdk (non desktop/XDK).
Eseguire dopo le altre trasformazioni CMake del layer console.
"""
import argparse
from pathlib import Path
import shutil

def one(text,old,new):
    if text.count(old)!=1:
        raise ValueError(f'CMake Galaxy inatteso: {old[:80]!r}')
    return text.replace(old,new,1)

def stage(tree,repo):
    # Questi anchor si riferiscono a patches/0002-xbox360-platform.patch;
    # altri provider possono aggiungere sorgenti ma non sostituire il link raw.
    file=tree/'platform/xbox360/CMakeLists.txt'
    s=file.read_text()
    if 'GALAXY_XSDK_GAME_ALLOCATOR' not in s:
        old='if(CMAKE_CXX_COMPILER_ID STREQUAL "MSVC")\n    target_link_libraries(nebula_x360 PRIVATE nebula_x360_platform ${NEBULA_X360_GAME_OBJECTS}'
        new='''if(XSDK)
    # GALAXY_XSDK_GAME_ALLOCATOR: un solo archive completo gioco, non raw .o.
    # xsdk.cmake aggiunge CRT/kernel standard; non linkare raw né -lxenon.
    include("${x360}/game_allocator_link.cmake")
    target_link_libraries(nebula_x360 PRIVATE nebula_x360_platform)
    galaxy_link_isolated_game(nebula_x360 "${NEBULA_X360_GAME_OBJECTS}")
elseif(CMAKE_CXX_COMPILER_ID STREQUAL "MSVC")
    target_link_libraries(nebula_x360 PRIVATE nebula_x360_platform ${NEBULA_X360_GAME_OBJECTS}'''
        s=one(s,old,new)
        s=one(s,'if(NOT XENON_CC)','if(NOT XSDK AND NOT XENON_CC)')
        s=one(s,'# The ELF is what XeLL boots over FTP or USB.','''if(XSDK)
    xsdk_add_xex(nebula_x360 NAME "Nebula Xbox 360")
endif()

# The ELF is what XeLL boots over FTP or USB.''')
        s=one(s,'add_custom_command(TARGET nebula_x360 POST_BUILD',
              'if(NOT XSDK)\nadd_custom_command(TARGET nebula_x360 POST_BUILD')
        if not s.rstrip().endswith('")'):
            raise ValueError('Comando packaging finale CMake inatteso')
        s=s.rstrip()+'\nendif()\n'
    else:
        if sum(s.count(x) for x in ('galaxy_link_isolated_game(nebula_x360 "${NEBULA_X360_GAME_OBJECTS}")','galaxy_link_isolated_game(nebula_x360 "${NEBULA_X360_GAME_OBJECTS}" FULL_CRT)'))!=1:
            raise ValueError('Wiring Galaxy xsdk non valido')
    # Full title: anche il CRT/libm deve restare confinato nel game archive.
    if 'galaxy_link_isolated_game(nebula_x360 "${NEBULA_X360_GAME_OBJECTS}" FULL_CRT)' not in s:
        s=one(s,'galaxy_link_isolated_game(nebula_x360 "${NEBULA_X360_GAME_OBJECTS}")',
            'galaxy_link_isolated_game(nebula_x360 "${NEBULA_X360_GAME_OBJECTS}" FULL_CRT)')
    # Il helper cerca lo script in ../../scripts sia nel repository port,
    # sia nel checkout Nebula trasformato.
    scripts=tree/'scripts';scripts.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(repo/'scripts/isolate_game_allocator.py',scripts/'isolate_game_allocator.py')
    shutil.copyfile(repo/'scripts/isolate_game_crt.py',scripts/'isolate_game_crt.py')
    shutil.copyfile(repo/'ports/xbox360/game_allocator_link.cmake',file.parent/'game_allocator_link.cmake')
    file.write_text(s)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--tree',type=Path,required=True)
    p.add_argument('--repo',type=Path,default=Path(__file__).resolve().parents[1])
    a=p.parse_args()
    stage(a.tree.resolve(),a.repo.resolve())
    print('GALAXY_XSDK_GAME_ALLOCATOR_WIRING PASS: only isolated archive on xsdk title link')
