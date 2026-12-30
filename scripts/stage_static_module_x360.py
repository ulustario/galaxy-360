#!/usr/bin/env python3
"""Static attach per il titolo xsdk. I sei export sono reali riferimenti C,
non stub; mancanza di uno qualunque fa fallire il link. Desktop invariato."""
from pathlib import Path
import argparse

def one(s,old,new):
    if s.count(old)!=1:
        raise ValueError(f'Sorgente Nebula inattesa: {old[:90]!r}')
    return s.replace(old,new,1)

def stage(tree):
    host=tree/'native/host/host_main.cpp';s=host.read_text()
    if 'GALAXY_XSDK_STATIC_MODULE' not in s:
        s=one(s,'#include <dlfcn.h>\n#include <fcntl.h>',
            '#if !defined(NEBULA_XBOX360)\n#include <dlfcn.h>\n#endif\n#include <fcntl.h>')
        s=one(s,'void* find_symbol(void* module, const char* name) {',
            '#if !defined(NEBULA_XBOX360)\nvoid* find_symbol(void* module, const char* name) {')
        s=one(s,'    return p;\n}\n\n#if defined(_WIN32)\n// --diagnostics profile:',
            '    return p;\n}\n#endif\n\n#if defined(_WIN32)\n// --diagnostics profile:')
        s=one(s,'void load_module(const fs::path& path) {\n#if defined(_WIN32)',
            '''void load_module(const fs::path& path) {
#if defined(NEBULA_XBOX360)
    // GALAXY_XSDK_STATIC_MODULE: link statico, nessun handle DLL fittizio.
    if(!path.empty())die("--module is not supported on Xbox 360: the game is statically linked");
    gModule.attach=&nebula_game_attach;
    gModule.run=&nebula_game_run;
    gModule.module=nullptr;
    gModule.audio_tick=&nebula_game_sound_frame;
    gModule.mii_valid=&nebula_game_mii_valid;
    gModule.mii_changed=&nebula_game_mii_changed;
#else
#if defined(_WIN32)''')
        s=one(s,'        reinterpret_cast<decltype(gModule.mii_changed)>(find_symbol(module, "nebula_game_mii_changed"));\n}',
            '        reinterpret_cast<decltype(gModule.mii_changed)>(find_symbol(module, "nebula_game_mii_changed"));\n#endif\n}')
        s=one(s,'    if (module.empty()) {\n#if defined(_WIN32)',
            '#if !defined(NEBULA_XBOX360)\n    if (module.empty()) {\n#if defined(_WIN32)')
        s=one(s,'        module = fs::path(argv[0]).parent_path() / "libsmg_game.so";\n#endif\n    }\n    gSaveRoot = saves;',
            '        module = fs::path(argv[0]).parent_path() / "libsmg_game.so";\n#endif\n    }\n#endif\n    gSaveRoot = saves;')
        # I due ingressi plugin/tunables usano lo stesso export diretto.
        s=one(s,'        const auto game_api = reinterpret_cast<const NebulaModApi* (*)()>(find_symbol(gModule.module, "nebula_game_mod_api"));',
            '''#if defined(NEBULA_XBOX360)
        const auto game_api=&nebula_game_mod_api;
#else
        const auto game_api = reinterpret_cast<const NebulaModApi* (*)()>(find_symbol(gModule.module, "nebula_game_mod_api"));
#endif''')
        s=one(s,'    const auto game_api = reinterpret_cast<const NebulaModApi* (*)()>(find_symbol(gModule.module, "nebula_game_mod_api"));\n    galaxy::mods::start_plugins',
            '''#if defined(NEBULA_XBOX360)
    // I mod con sole righe dati continuano a usare start_plugins e l'API
    // vera del gioco. Il caricamento di codice binario non e' supportato.
    if(!gPlugins.empty())die("binary mods are not supported on Xbox 360");
    const auto game_api=&nebula_game_mod_api;
#else
    const auto game_api = reinterpret_cast<const NebulaModApi* (*)()>(find_symbol(gModule.module, "nebula_game_mod_api"));
#endif
    galaxy::mods::start_plugins''')
        s=one(s,'                                    return dlsym(gModule.module, name);',
            '''#if defined(NEBULA_XBOX360)
                                    (void)name;
                                    return nullptr; // simboli dinamici non disponibili
#else
                                    return dlsym(gModule.module, name);
#endif''')
        s=one(s,'#else\n        // The importer\\047s library, as the launcher loads it.'.replace('\\047',"'"),
            '''#elif defined(NEBULA_XBOX360)
        log_line("mods:", "dynamic overlay cooking is not supported on Xbox 360; prepare the data on a supported host");
        return false;
#else
        // The importer's library, as the launcher loads it.''')
    else:
        if s.count('gModule.attach=&nebula_game_attach;')!=1:
            raise ValueError('Static attach duplicato o mancante')
    mods=tree/'runtime/src/mod_plugins.cpp';m=mods.read_text()
    if 'GALAXY_XSDK_NO_DYNAMIC_PLUGIN' not in m:
        m=one(m,'#else\n#include <dlfcn.h>',
            '#elif defined(NEBULA_XBOX360)\n// GALAXY_XSDK_NO_DYNAMIC_PLUGIN: nessun loader o hook dinamico.\n#else\n#include <dlfcn.h>')
        m=one(m,'#else\n    return dlopen(path.c_str(), RTLD_NOW | RTLD_LOCAL);',
            '#elif defined(NEBULA_XBOX360)\n    (void)path;\n    return nullptr;\n#else\n    return dlopen(path.c_str(), RTLD_NOW | RTLD_LOCAL);')
        m=one(m,'#else\n    dlclose(module);',
            '#elif defined(NEBULA_XBOX360)\n    if(module)std::abort(); // non esiste un handle loader nativo\n#else\n    dlclose(module);')
        m=one(m,'#else\n    return dlsym(module, name);',
            '#elif defined(NEBULA_XBOX360)\n    (void)module;(void)name;\n    return nullptr;\n#else\n    return dlsym(module, name);')
        m=one(m,'#else\n    const char* text = dlerror();',
            '#elif defined(NEBULA_XBOX360)\n    return "binary mods are not supported on Xbox 360";\n#else\n    const char* text = dlerror();')
        m=one(m,'#else\n    Dl_info info{};',
            '#elif defined(NEBULA_XBOX360)\n    (void)address;\n#else\n    Dl_info info{};')
    # Non modificare la logica dei mod tabellari: solo boundary loader/hook.
    host.write_text(s);mods.write_text(m)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--tree',type=Path,required=True)
    a=p.parse_args();stage(a.tree.resolve())
    print('GALAXY_XSDK_STATIC_MODULE_STAGE PASS')
