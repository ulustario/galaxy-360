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
extern "C" int GalaxyGameInitCheckpoint(int,const void*,const void*,const void*,const void*) __attribute__((weak));
extern "C" int GalaxyGameArchiveCheckpoint(int,const void*,const void*,const void*,const void*,const void*,const void*) __attribute__((weak));
extern "C" int GalaxyGameFontCheckpoint(int,const void*,const void*,const void*,u32) __attribute__((weak));
static int sGameInitProbeStatus=-1;
// Solo diagnostica terminale: nessun cambiamento a chiamate/condizioni originali.
static __attribute__((noinline)) void galaxyEntryTrace(const char* phase) {
    if(GalaxyGameEntryComplete)nebula_log("GALAXY_ENTRY_TRACE %s\\n",phase);
}
#define GALAXY_ENTRY_TRACE(phase) galaxyEntryTrace(phase)
#else
#define GALAXY_ENTRY_TRACE(phase) ((void)0)
#endif
extern "C" void nebula_game_main(void) {''')
    text=one(text,'''    NebulaArena::create(nullptr);
    Ui::LytInit();
    Arenas::create();''','''    GALAXY_ENTRY_TRACE("game_main entered/root begin");
    NebulaArena::create(nullptr);
    GALAXY_ENTRY_TRACE("root created/ui begin");
    Ui::LytInit();
    GALAXY_ENTRY_TRACE("ui complete/arenas begin");
    Arenas::create();
    GALAXY_ENTRY_TRACE("arenas created");''')
    text=one(text,'''    Arenas::permanent()->makeCurrent();
    SingletonHolder< GameSystem >::init();''','''    Arenas::permanent()->makeCurrent();
    GALAXY_ENTRY_TRACE("permanent current");
#if defined(GALAXY_NATIVE_GAME_ENTRY_TEST)
    // Le chiamate dirette a un simbolo weak PPC non definito possono
    // produrre REL24 verso un indirizzo fuori immagine anche in un ramo
    // non preso. Usare lo stesso puntatore tipato letto da volatile sia
    // per il controllo sia per la chiamata indiretta (nessun hook finto).
    decltype(&GalaxyGameEntryCheckpoint) volatile entrySlot=&GalaxyGameEntryCheckpoint;
    decltype(&GalaxyGameInitCheckpoint) volatile initSlot=&GalaxyGameInitCheckpoint;
    decltype(&GalaxyGameArchiveCheckpoint) volatile archiveSlot=&GalaxyGameArchiveCheckpoint;
    decltype(&GalaxyGameFontCheckpoint) volatile fontSlot=&GalaxyGameFontCheckpoint;
    decltype(&GalaxyGameEntryComplete) volatile completeSlot=&GalaxyGameEntryComplete;
    const auto probeEntry=entrySlot;
    const auto probeInit=initSlot;
    const auto probeArchive=archiveSlot;
    const auto probeFont=fontSlot;
    const auto probeComplete=completeSlot;
    if(probeComplete)nebula_log("GALAXY_ENTRY_TRACE hooks entry=%p init=%p archive=%p font=%p\\n",
        reinterpret_cast<void*>(probeEntry),reinterpret_cast<void*>(probeInit),
        reinterpret_cast<void*>(probeArchive),reinterpret_cast<void*>(probeFont));
    // Solo il gate dedicato fornisce entrambe le callback. Nessun cambio
    // al percorso originale negli altri XEX; macro assente in produzione.
    if(probeEntry && probeComplete && !probeInit && !probeArchive && !probeFont){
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
        const int checked=probeEntry(status,root,permanent,game,r,p,g);
        if(!status){
            // Ordine inverso, con owner esatto; poi le arene originali.
            game->free(g);permanent->free(p);root->free(r);
        }
        GalaxyDestroyBootProbeArenas();
        int result=status?status:checked;
        if(NebulaArena::root()||NebulaArena::current()||Arenas::permanent()||
           Arenas::game()||Arenas::scene()||Arenas::sceneFiles())result=3;
        probeComplete(result);
        __builtin_unreachable();
    }
#endif
    GALAXY_ENTRY_TRACE("singleton begin");
    SingletonHolder< GameSystem >::init();
    GALAXY_ENTRY_TRACE("singleton created");''')
    text=one(text,'''    SingletonHolder< GameSystem >::get()->init();''','''    GALAXY_ENTRY_TRACE("GameSystem::init begin");
    SingletonHolder< GameSystem >::get()->init();
    GALAXY_ENTRY_TRACE("GameSystem::init returned");''')
    text=one(text,'''    GameSystem* pGameSystem = SingletonHolder< GameSystem >::get();

    pGameSystem->drawFrame();''','''    GameSystem* pGameSystem = SingletonHolder< GameSystem >::get();
#if defined(GALAXY_NATIVE_GAME_ENTRY_TEST)
    if((probeInit || probeArchive || probeFont) && probeComplete){
        // Solo processo di test terminale: distruggere il vero singleton
        // prima delle sue arene. Il puntatore statico non viene riusato.
        const auto address=reinterpret_cast<uintptr_t>(pGameSystem);
        auto* root=NebulaArena::root();
        GALAXY_ENTRY_TRACE("singleton delete begin");
        delete pGameSystem;
        GALAXY_ENTRY_TRACE("singleton delete complete");
        // La classe di blocco deve tornare disponibile in root, non
        // sul CRT host o nell'arena corrente permanent.
        void* recycled=root->alloc(sizeof(GameSystem),4);
        int result=sGameInitProbeStatus;
        if(!recycled||reinterpret_cast<uintptr_t>(recycled)!=address)result=5;
        root->free(recycled);
        GALAXY_ENTRY_TRACE("recycle complete/arenas destroy begin");
        GalaxyDestroyBootProbeArenas();
        GALAXY_ENTRY_TRACE("arenas destroyed");
        if(NebulaArena::root()||NebulaArena::current()||Arenas::permanent()||
           Arenas::game()||Arenas::scene()||Arenas::sceneFiles())result=4;
        probeComplete(result);
        __builtin_unreachable();
    }
#endif

    pGameSystem->drawFrame();''')
    text=one(text,'''    pHost->mods_start(pHost->user);
    Frame::registerPipelineList();
    mObjHolder = new GameSystemObjHolder();''','''    GALAXY_ENTRY_TRACE("mods_start begin");
    pHost->mods_start(pHost->user);
    GALAXY_ENTRY_TRACE("mods_start complete/pipeline lookup begin");
    Frame::registerPipelineList();
    GALAXY_ENTRY_TRACE("pipeline lookup complete");
#if defined(GALAXY_NATIVE_GAME_ENTRY_TEST)
    decltype(&GalaxyGameInitCheckpoint) volatile initSlot=&GalaxyGameInitCheckpoint;
    decltype(&GalaxyGameArchiveCheckpoint) volatile archiveSlot=&GalaxyGameArchiveCheckpoint;
    decltype(&GalaxyGameFontCheckpoint) volatile fontSlot=&GalaxyGameFontCheckpoint;
    decltype(&GalaxyGameEntryComplete) volatile completeSlot=&GalaxyGameEntryComplete;
    const auto probeInit=initSlot;
    const auto probeArchive=archiveSlot;
    const auto probeFont=fontSlot;
    const auto probeComplete=completeSlot;
    if(probeInit && probeComplete && !probeArchive && !probeFont){
        // Entrambe le chiamate originali sopra sono gia' avvenute.
        // Il primo archive obbligatorio viene montato dal costruttore
        // successivo; non simulare l'asset o inizializzare a meta'.
        const auto* root=NebulaArena::root();
        const auto* permanent=Arenas::permanent();
        const auto* game=Arenas::game();
        const bool valid=SingletonHolder<GameSystem>::get()==this&&root&&permanent&&game&&
            NebulaArena::findFromRoot(this)==root&&NebulaArena::current()==permanent&&
            !mSpine&&!mSequenceDirector&&!mErrorWatcher&&!mFontHolder&&!mObjHolder&&
            !mSceneController&&!mHomeButtonLayout&&!mSystemWipeHolder&&
            !mIsExecuteLoadSystemArchive&&!mWasSceneHeld&&!mIsSceneResumed;
        GALAXY_ENTRY_TRACE("prefix callback begin");
        sGameInitProbeStatus=probeInit(valid?0:1,this,root,permanent,game);
        GALAXY_ENTRY_TRACE("prefix callback returned");
        return;
    }
#endif
    mObjHolder = new GameSystemObjHolder();''')
    text=one(text,'#include "Game/System/GameAssets.hpp"','''#include "Game/System/GameAssets.hpp"
#if defined(GALAXY_NATIVE_GAME_ENTRY_TEST)
#include "Game/System/AssetFolder.hpp"
#include "Game/NameObj/NameObj.hpp"
#include "Game/Util/FileUtil.hpp"
#include "Game/System/Language.hpp"
#include <nebula_module.h>
#include <nebula_cooked_texture.h>
#include "Game/Ui/ResFont.hpp"
#endif''')
    text=one(text,'''    mObjHolder = new GameSystemObjHolder();
    mFontHolder = new GameSystemFontHolder();''','''    mObjHolder = new GameSystemObjHolder();
#if defined(GALAXY_NATIVE_GAME_ENTRY_TEST)
    if((probeArchive || probeFont) && probeComplete){
        // Il costruttore reale ha gia' creato il registro e montato
        // l'archivio obbligatorio tramite il vero AssetStore.
        auto* root=NebulaArena::root();
        auto* permanent=Arenas::permanent();
        auto* reg=SingletonHolder<NameObjRegister>::get();
        auto* list=mObjHolder->mObjHolder;
        auto* archive=MR::getArchive("ErrorMessageArchive");
        const auto* payload=archive?static_cast<const u8*>(archive->getResource("marker.bin")):nullptr;
        bool valid=root&&permanent&&reg&&list&&archive&&payload&&
            SingletonHolder<GameSystem>::get()==this&&NebulaArena::findFromRoot(this)==root&&
            NebulaArena::findFromRoot(reg)==root&&NebulaArena::findFromRoot(list)==permanent&&
            NebulaArena::findFromRoot(mObjHolder)==permanent&&NebulaArena::findFromRoot(archive)==permanent&&
            NebulaArena::findFromRoot(const_cast<u8*>(payload))==permanent&&
            MR::getArchiveArena("ErrorMessageArchive")==permanent&&
            archive->getResSize(payload)==32&&archive->countFile("/")==unsigned(probeFont?2:1)&&
            !strcmp(MR::getCurrentLanguagePrefix(),"UsEnglish")&&
            reg->mHolder==list&&!list->find("synthetic:object")&&
            !mObjHolder->mAudioSystem&&!mObjHolder->mMessageHolder&&!mFontHolder&&!mSpine;
        NameObj* marker=nullptr;
        if(valid){
            marker=new NameObj("synthetic:object");
            valid=marker&&list->find("synthetic:object")==marker&&marker->mNameHolder==list&&
                NebulaArena::findFromRoot(marker)==permanent;
            if(valid){
                marker->setName("synthetic:renamed");
                valid=!list->find("synthetic:object")&&list->find("synthetic:renamed")==marker;
            }
        }
        // Il nome diagnostico non resta nel registro in nessuna variante.
        if(list)list->clearArray();
        delete marker;
        if(!probeFont||!valid){
            sGameInitProbeStatus=probeFont?7:probeArchive(valid?0:1,this,root,permanent,mObjHolder,archive,payload);
            if(reg)reg->setCurrentHolder(nullptr);
            delete list;mObjHolder->mObjHolder=nullptr;
            delete reg;
            delete mObjHolder;mObjHolder=nullptr;
            GameAssets::unloadArena(permanent);
            if(GameAssets::findArchive("ErrorMessageArchive",nullptr))sGameInitProbeStatus=6;
            // Gli statici singleton non vengono riusati dopo il terminale.
            return;
        }
        // Il gate font prosegue attraverso le chiamate originali sottostanti.
        GALAXY_ENTRY_TRACE("archive holder validated/font begin");
    }
#endif
    mFontHolder = new GameSystemFontHolder();''')
    text=one(text,'''    mFontHolder->createFontFromEmbeddedData();
    initNerve(GET_NERVE(GameSystem, GameSystemInitializeAudio));''','''    mFontHolder->createFontFromEmbeddedData();
#if defined(GALAXY_NATIVE_GAME_ENTRY_TEST)
    if(probeFont && probeComplete){
        auto* permanent=Arenas::permanent();
        auto* font=mFontHolder->mEmbeddedMessageFont;
        auto* folder=mFontHolder->mEmbeddedFontFolder;
        const void* raw=folder?folder->getResource("MessageFont26.brfnt"):nullptr;
        const u32 size=raw?folder->getResSize(raw):0;
        const auto* file=font?font->GetFile():nullptr;
        bool valid=font&&folder&&raw&&size==2208&&file&&file!=raw&&file->fileSize==size&&
            file->version==1&&file->glyphNum==2&&file->sheetNum==1&&file->sheetSize==576&&
            mFontHolder->getMessageFont()==font&&NebulaArena::findFromRoot(mFontHolder)==permanent&&
            NebulaArena::findFromRoot(font)==permanent&&NebulaArena::findFromRoot(folder)==permanent&&
            NebulaArena::findFromRoot(const_cast<Ui::FontFile*>(file))==permanent&&
            !(reinterpret_cast<uintptr_t>(file)&31)&&font->GetTables().pageBlockNum==2&&
            font->GetHeight()==6&&font->GetWidth()==6&&font->GetAscent()==5&&
            font->GetLineFeed()==7&&font->GetCellWidth()==6&&font->GetCellHeight()==6&&
            font->GetEncoding()==Ui::FONT_ENCODING_UTF16&&font->GetFieldRange()==0&&
            font->HasGlyph('?')&&font->HasGlyph('A')&&font->HasGlyph(0x03a9)&&!font->HasGlyph(0x2603)&&
            font->FindGlyphIndex('A')==1&&font->FindGlyphIndex(0x03a9)==1&&font->FindGlyphIndex('?')==0&&
            font->GetCharWidth('A')==5&&font->GetCharWidth('?')==6&&font->GetCharWidth(0x2603)==6&&
            font->GetCharWidths('?').left==-1&&font->GetCharWidths('A').left==1;
        Ui::Glyph glyph{},omega{};
        if(valid){
            font->GetGlyph(&glyph,'A');font->GetGlyph(&omega,0x03a9);
            const auto* tex=nebula_texture_record(glyph.pTexture);
            const auto* bytes=static_cast<const u8*>(raw);
            valid=tex&&glyph.pTexture==omega.pTexture&&glyph.cellX==8&&glyph.cellY==1&&
                omega.cellX==8&&omega.cellY==1&&glyph.texWidth==16&&glyph.texHeight==8&&
                tex->version==3&&tex->size==576&&tex->width==16&&tex->height==8&&tex->levels==1&&
                tex->layout==0&&tex->image_id==0x1020304050607080ull&&tex->name_hash==0x8877665544332211ull&&
                !memcmp(static_cast<const u8*>(glyph.pTexture)+64,bytes+file->sheets+64,512);
        }
        auto* second=new (permanent,32) Ui::ResFont();
        if(valid){
            valid=second&&!second->SetResourceSized(raw,size-1)&&!second->GetFile()&&
                second->SetResourceSized(raw,size)&&second->GetFile()!=file&&second->GetFile()!=raw&&
                NebulaArena::findFromRoot(const_cast<Ui::FontFile*>(second->GetFile()))==permanent&&
                font->SetAlternateChar('A')&&font->GetFile()->alterGlyph==1&&
                second->GetFile()->alterGlyph==0&&font->SetAlternateChar('?')&&font->GetFile()->alterGlyph==0;
        }
        sGameInitProbeStatus=probeFont(valid?0:1,this,raw,file,size);
        // Il buffer della seconda copia e quello del font originale devono
        // tornare alle classi dell'arena; i puntatori pubblici vengono azzerati.
        auto releaseFont=[&](Ui::ResFont* f){
            if(!f)return;
            const auto at=reinterpret_cast<uintptr_t>(f->GetFile());
            f->RemoveResource();
            if(f->GetFile()||f->GetTables().pSheets||f->GetTables().pGlyphs||
               f->GetTables().pPages||f->GetTables().pPageBlocks)sGameInitProbeStatus=8;
            if(at){
                void* reused=permanent->alloc(size,32);
                if(reinterpret_cast<uintptr_t>(reused)!=at)sGameInitProbeStatus=9;
                permanent->free(reused);
            }
            delete f;
        };
        releaseFont(second);
        releaseFont(font);
        mFontHolder->mEmbeddedMessageFont=nullptr;
        delete folder;mFontHolder->mEmbeddedFontFolder=nullptr;
        delete mFontHolder;mFontHolder=nullptr;
        auto* reg=SingletonHolder<NameObjRegister>::get();
        auto* list=mObjHolder->mObjHolder;
        if(reg)reg->setCurrentHolder(nullptr);
        delete list;mObjHolder->mObjHolder=nullptr;
        delete reg;delete mObjHolder;mObjHolder=nullptr;
        GameAssets::unloadArena(permanent);
        if(GameAssets::findArchive("ErrorMessageArchive",nullptr))sGameInitProbeStatus=6;
        return;
    }
#endif
    initNerve(GET_NERVE(GameSystem, GameSystemInitializeAudio));''')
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
