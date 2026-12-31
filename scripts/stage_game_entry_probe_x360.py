#!/usr/bin/env python3
"""Stage an opt-in checkpoint in the actual game entry, before asset-dependent init."""
from pathlib import Path
import argparse

def one(text,old,new):
    if text.count(new)==1:return text
    if text.count(old)!=1:raise ValueError("Game entry probe anchor changed: "+repr(old[:100]))
    return text.replace(old,new,1)

def stage_game(text):
    text=one(text,'extern "C" void nebula_game_main(void) {','''#if defined(GALAXY_NATIVE_GAME_ENTRY_TEST)
extern "C" int GalaxyGameEntryCheckpoint(int, const void*, const void*, const void*,
                                           const void*, const void*, const void*) __attribute__((weak));
extern "C" void GalaxyGameEntryComplete(int) __attribute__((weak,noreturn));
extern "C" void GalaxyDestroyBootProbeArenas();
#endif
extern "C" void nebula_game_main(void) {''')
    text=one(text,'''    Arenas::permanent()->makeCurrent();
    SingletonHolder< GameSystem >::init();''','''    Arenas::permanent()->makeCurrent();
#if defined(GALAXY_NATIVE_GAME_ENTRY_TEST)
    // Solo il gate dedicato fornisce entrambe le callback. Nessun cambio
    // al percorso originale negli altri XEX; macro assente in produzione.
    if(GalaxyGameEntryCheckpoint && GalaxyGameEntryComplete){
        NebulaArena* root=NebulaArena::root();
        NebulaArena* permanent=Arenas::permanent();
        NebulaArena* game=Arenas::game();
        int status=0;
        if(!root||!permanent||!game||root==permanent||root==game||permanent==game||
           NebulaArena::current()!=permanent||Arenas::scene()||Arenas::sceneFiles())status=1;
        void* r=nullptr;void* p=nullptr;void* g=nullptr;
        if(!status){
            // Le allocazioni sono quelle originali della classe gioco,
            // non buffer del test. Commit effettivo in tutte e tre le arene.
            r=root->alloc(64,16);p=permanent->alloc(96,32);g=game->alloc(128,64);
            if(!r||!p||!g||r==p||r==g||p==g||
               (reinterpret_cast<uintptr_t>(r)&15)||(reinterpret_cast<uintptr_t>(p)&31)||
               (reinterpret_cast<uintptr_t>(g)&63)||NebulaArena::findFromRoot(r)!=root||
               NebulaArena::findFromRoot(p)!=permanent||NebulaArena::findFromRoot(g)!=game||
               NebulaArena::current()!=permanent)status=2;
            if(!status){
                memset(r,0x31,64);memset(p,0x52,96);memset(g,0x73,128);
            }
        }
        const int checked=GalaxyGameEntryCheckpoint(status,root,permanent,game,r,p,g);
        if(!status){
            // Ordine inverso, con owner esatto; poi le arene originali.
            game->free(g);permanent->free(p);root->free(r);
        }
        GalaxyDestroyBootProbeArenas();
        int result=status?status:checked;
        if(NebulaArena::root()||NebulaArena::current()||Arenas::permanent()||
           Arenas::game()||Arenas::scene()||Arenas::sceneFiles())result=3;
        GalaxyGameEntryComplete(result);
    }
#endif
    SingletonHolder< GameSystem >::init();''')
    return text

def stage_arenas(text):
    marker='extern "C" void GalaxyDestroyBootProbeArenas()'
    if marker in text:
        if text.count(marker)!=1:raise ValueError("Duplicate arena probe cleanup")
        return text
    return one(text,'}  // namespace Arenas','''}  // namespace Arenas

#if defined(GALAXY_NATIVE_GAME_ENTRY_TEST)
extern "C" void GalaxyDestroyBootProbeArenas() {
    // Conservare la vera ownership e azzerare anche i puntatori statici.
    destroyArena(&sScene);
    destroyArena(&sSceneFiles);
    destroyArena(&sGame);
    destroyArena(&sPermanent);
    if(NebulaArena::root())NebulaArena::destroy(NebulaArena::root());
}
#endif''')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tree",required=True,type=Path)
    a=p.parse_args()
    base=a.tree/"native/petari/src/Game/System"
    for name,transform in (("GameSystem.cpp",stage_game),("Arenas.cpp",stage_arenas)):
        file=base/name;text=file.read_text(encoding="utf-8");out=transform(text)
        if transform(out)!=out:raise ValueError("Non-idempotent game entry stage")
        if out!=text:file.write_text(out,encoding="utf-8")
    print("GALAXY_NATIVE_GAME_ENTRY_STAGE PASS")

if __name__=="__main__":
    main()
