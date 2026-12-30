#!/usr/bin/env python3
"""Percorsi nativi Galaxy/Xbox 360 (solo pin Nebula, niente accesso ai dati gioco).
Dopo arena e host_io, prima della build dell'host.
"""
from pathlib import Path
import argparse

def one(s,old,new):
    if s.count(old)!=1:
        raise ValueError(f'Sorgente Nebula inattesa: {old[:80]!r}')
    return s.replace(old,new,1)

def stage(tree):
    header=tree/'runtime/include/galaxy/platform_paths.h'
    h=header.read_text()
    if 'GALAXY_XSDK_LAUNCH_PATHS' not in h:
        h=one(h,'#else\n    if (const char* xdg = std::getenv("XDG_DATA_HOME");',
            '#elif defined(NEBULA_XBOX360)\n    // Layout documentato da Galaxy360 docs/RGH.md. Nessun fallback sul disco di gioco.\n    return std::filesystem::path("hdd:/Nebula");\n#else\n    if (const char* xdg = std::getenv("XDG_DATA_HOME");')
        h=one(h,'#else\n    std::error_code error;\n    const std::filesystem::path exe = std::filesystem::read_symlink("/proc/self/exe", error);',
            '#elif defined(NEBULA_XBOX360)\n    // Alias xsdk del percorso da cui il titolo e` stato lanciato.\n    return std::filesystem::path("game:/");\n#else\n    std::error_code error;\n    const std::filesystem::path exe = std::filesystem::read_symlink("/proc/self/exe", error);')
        h=one(h,'// fopen on a path (UTF-16 on Windows); null on failure, with errno set.',
            '''#if defined(NEBULA_XBOX360)
// GALAXY_XSDK_LAUNCH_PATHS: completare solo i valori omessi.
// Il pacchetto contiene data/; --data/--saves espliciti restano sovrani.
inline void console_launch_paths(std::filesystem::path& pak, std::filesystem::path& saves) {
    if(pak.empty())pak=program_directory() / "data" / "game.pak";
    if(saves.empty())saves=nebula_data_directory() / "save";
}
#endif

// fopen on a path (UTF-16 on Windows); null on failure, with errno set.''')
    else:
        if h.count('inline void console_launch_paths(')!=1:
            raise ValueError('Helper path nativo duplicato o mancante')
    host=tree/'native/host/host_main.cpp';s=host.read_text()
    if 'galaxy::console_launch_paths(pak, saves);' not in s:
        if '#include "galaxy/platform_paths.h"' not in s:
            raise ValueError('Header platform_paths assente')
        s=one(s,'    if (pak.empty() || saves.empty()) {',
            '''#if defined(NEBULA_XBOX360)
    galaxy::console_launch_paths(pak, saves);
#endif
    if (pak.empty() || saves.empty()) {''')
    # Nessuna apertura/creazione di file qui. Il vero startup valuta l'esito
    # di open_pak e dei servizi del filesystem (un HDD assente non viene finto).
    header.write_text(h);host.write_text(s)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--tree',type=Path,required=True)
    a=p.parse_args()
    stage(a.tree.resolve())
    print('GALAXY_XSDK_LAUNCH_PATHS_STAGE PASS')
