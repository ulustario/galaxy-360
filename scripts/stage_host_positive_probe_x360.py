#!/usr/bin/env python3
"""Stage a test-only interception after the real host attaches, before game_run."""
from pathlib import Path
import argparse

def one(text,old,new):
    if text.count(new)==1:return text
    if text.count(old)!=1:raise ValueError("Host positive probe anchor changed: "+repr(old[:100]))
    return text.replace(old,new,1)

def stage(text):
    text=one(text,'#include <nebula_game_api.h>','''#include <nebula_game_api.h>
#if defined(GALAXY_NATIVE_HOST_POSITIVE_TEST)
extern "C" int GalaxyVerifyNativeHostServices(const NebulaHostServices*);
#endif
#if defined(GALAXY_NATIVE_GAME_ENTRY_HOST_TEST)
extern "C" void GalaxyFinishGameEntryHost(int,int) __attribute__((noreturn));
#endif
#if defined(GALAXY_NATIVE_GAME_INIT_HOST_TEST)
extern "C" void GalaxyGameInitHostEvent(unsigned,int);
#endif''')
    text=one(text,'''                    ready_.wait(lock, [this] { return !jobs_.empty(); });
                    job = std::move(jobs_.front());''','''#if defined(GALAXY_NATIVE_HOST_POSITIVE_TEST)
                    ready_.wait(lock, [this] { return probe_stopping_ || !jobs_.empty(); });
                    if(jobs_.empty() && probe_stopping_)return;
#else
                    ready_.wait(lock, [this] { return !jobs_.empty(); });
#endif
                    job = std::move(jobs_.front());''')
    text=one(text,'''        });
        thread_.detach();
    }

private:
    std::mutex mutex_;''','''        });
#if !defined(GALAXY_NATIVE_HOST_POSITIVE_TEST)
        thread_.detach();
#endif
    }

#if defined(GALAXY_NATIVE_HOST_POSITIVE_TEST)
    // Il gate usa il vero worker asincrono, non un falso completamento.
    // I job gia accodati terminano; il thread viene unito prima del ritorno.
    void stop_for_probe() {
        { std::lock_guard<std::mutex> lock(mutex_); probe_stopping_=true; }
        ready_.notify_one();
        if(thread_.joinable())thread_.join();
    }
#endif
private:
#if defined(GALAXY_NATIVE_HOST_POSITIVE_TEST)
    bool probe_stopping_=false;
#endif
    std::mutex mutex_;''')
    text=one(text,'''    boot_mark("settings and mods");
    static NebulaHostServices services{};''','''#if defined(GALAXY_NATIVE_HOST_POSITIVE_TEST)
    // Stesso percorso originale di salvataggio della variante renderer,
    // nel contenitore isolato passato dal gate. Non creare dati del gioco.
    const auto probe_folders=galaxy::saves::save_folders(std::string_view(gPak.id,4));
    gSaveDataPath=probe_folders.current;
    gOldSaveDataPath=probe_folders.earlier;
    fs::create_directories(gSaveRoot/gSaveDataPath.substr(1),error);
    if(error){log_line("host:", "probe save folder could not be created");return 2;}
#endif
    boot_mark("settings and mods");
    static NebulaHostServices services{};''')
    text=one(text,'''    gFs.start();
#if !defined(NEBULA_HOST_RENDERER)''','''    gFs.start();
#if defined(GALAXY_NATIVE_HOST_POSITIVE_TEST)
    // Attach originale riuscito; servizio vero, prima di audio/game thread.
    const int probe_result=GalaxyVerifyNativeHostServices(&services);
#if defined(GALAXY_NATIVE_GAME_ENTRY_HOST_TEST)
    if(probe_result==0){
        // Il vero export chiama il vero nebula_game_main. Il gate termina
        // nel checkpoint preasset, non finge di avere avviato il titolo.
        boot_mark("game entry probe");
        gModule.run();
    }
#endif
    gFs.stop_for_probe();
    const bool drained=gSavesPending.load(std::memory_order_acquire)==0;
    // load(nullptr,0) termina il vero store e rifiuta l'immagine invalida,
    // liberando handle/map prima che il wrapper rimuova il proprio file.
    const bool closed=!gPak.store.load(nullptr,0)&&!gPak.store.entry(0)&&gPak.store.game_id().empty();
    if(!drained||!closed){log_line("host:", "positive probe teardown failed");return 3;}
    return probe_result;
#endif
#if !defined(NEBULA_HOST_RENDERER)''')
    text=one(text,'''int main(int argc, char** argv) {''','''#if defined(GALAXY_NATIVE_GAME_ENTRY_HOST_TEST)
extern "C" void GalaxyGameEntryComplete(int result) __attribute__((noreturn));
extern "C" void GalaxyGameEntryComplete(int result) {
    // Il gioco ha gia' rilasciato le sue arene; completare i servizi veri
    // del thread host e chiudere lo store prima della rimozione fixture.
    gFs.stop_for_probe();
    const bool drained=gSavesPending.load(std::memory_order_acquire)==0;
    const bool closed=!gPak.store.load(nullptr,0)&&!gPak.store.entry(0)&&gPak.store.game_id().empty();
    GalaxyFinishGameEntryHost(result,drained&&closed?1:0);
}
#endif
int main(int argc, char** argv) {''')
    text=one(text,'''    if (!gModsChangeGame) {
        return;
    }''','''    if (!gModsChangeGame) {
#if defined(GALAXY_NATIVE_GAME_INIT_HOST_TEST)
        // Il ramo originale senza mod e' stato realmente percorso.
        GalaxyGameInitHostEvent(0,gPlugins.empty()?1:0);
#endif
        return;
    }''')
    text=one(text,'''int svc_asset_find(void*, const char* path, NebulaAssetEntry* out) {
    return path != nullptr ? asset_entry_out(asset_table().find(path), out) : 0;
}''','''int svc_asset_find(void*, const char* path, NebulaAssetEntry* out) {
    const int result=path != nullptr ? asset_entry_out(asset_table().find(path), out) : 0;
#if defined(GALAXY_NATIVE_GAME_INIT_HOST_TEST)
    if(path&&std::strcmp(path,"/NebulaData/Pipelines.bin")==0)
        GalaxyGameInitHostEvent(1,result);
#endif
    return result;
}''')
    return text

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tree",required=True,type=Path)
    a=p.parse_args()
    file=a.tree/"native/host/host_main.cpp"
    text=file.read_text(encoding="utf-8")
    out=stage(text)
    if stage(out)!=out:raise ValueError("Non-idempotent positive probe")
    if out!=text:file.write_text(out,encoding="utf-8")
    print("GALAXY_NATIVE_HOST_POSITIVE_STAGE PASS")
