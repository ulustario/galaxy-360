#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Bounded native clone for original NebulaPaneKit. Diagnostic profile only."""
from pathlib import Path
import argparse,hashlib,shutil
p=argparse.ArgumentParser();p.add_argument('--tree',type=Path,required=True);p.add_argument('--header',type=Path,required=True);a=p.parse_args();base=a.tree/'native/petari';file=base/'src/Game/Screen/NebulaPaneKit.cpp';s=file.read_text()
inc='#include <Game/Ui/Window.hpp>';inc_new=inc+'''
#if defined(NEBULA_XBOX360) && defined(GALAXY_NATIVE_GAME_SYSTEM_SETTINGS_TEST)
#include "Game/Ui/SettingsKits360.hpp"
#include "Game/System/AssetFolder.hpp"
#include "Game/System/NebulaArena.hpp"
#include <cstring>
#endif'''
anchor='''    Ui::ResBlockSet blocksOf(LayoutHolder* pHolder) {
        if (pHolder == nullptr || pHolder->mLayoutRes.mCount == 0) {'''
new='''    Ui::ResBlockSet blocksOf(LayoutHolder* pHolder, const char* archiveName, Ui::Layout* pInto) {
#if defined(NEBULA_XBOX360) && defined(GALAXY_NATIVE_GAME_SYSTEM_SETTINGS_TEST)
        using namespace galaxy360::settingskits;
        constexpr struct Known { const char* archive; const char* file; Kind kind; bool font; } known[] = {
            {"SysInfoWindow","SysInfoWindow.brlyt",Kind::SysInfo,true},
            {"InformationWindow","InformationWindow.brlyt",Kind::Information,true},
            {"SysInfoWindowMini","SysInfoWindowMini.brlyt",Kind::Mini,false},
            {"BackButton","BackButton.brlyt",Kind::Back,false}
        };
        const Known* match=nullptr;
        for (const auto& k:known) if (archiveName&&!std::strcmp(archiveName,k.archive)) match=&k;
        const Ui::ResBlockSet empty{nullptr,nullptr,nullptr};
        if (!match||!pInto||!pHolder||!pHolder->mArchive||pHolder->mLayoutRes.mCount!=1) return empty;
        auto* entry=pHolder->mLayoutRes.getFileInfo(0u);
        if (!entry||!entry->mName||std::strcmp(entry->mName,match->file)||!entry->mData||entry->mResource!=entry->mData||
            !entry->mSize||pHolder->mArchive->getResSize(entry->mData)!=entry->mSize) return empty;
        Plan plan;
        if (inspect(match->kind,entry->mData,entry->mSize,plan)!=Result::Ok) return empty;
        if ((match->font&&!pHolder->GetFont("MessageFont26.brfnt"))||!pHolder->PreparePlainTpl("Color.tpl")) return empty;
        auto* owner=NebulaArena::findFromRoot(pInto);
        if (!owner) return empty;
        NebulaArena::CurrentScope scope(owner);
        void* native=pInto->ArenaAlloc(entry->mSize);
        if (!native||normalize(match->kind,entry->mData,entry->mSize,native,entry->mSize)!=Result::Ok||
            NebulaArena::findFromRoot(native)!=owner||entry->mResource!=entry->mData) return empty;
        nebula_log("GALAXY_SETTINGS_KIT_CLONE profile=%s bytes=%u destination_owner=1 raw_preserved=1\\n",archiveName,entry->mSize);
        return Ui::ResBlockSet{static_cast<const UiLayoutHeader*>(native),pHolder,nullptr};
#else
        (void)archiveName; (void)pInto;
        if (pHolder == nullptr || pHolder->mLayoutRes.mCount == 0) {'''
end='''        return Ui::ResBlockSet{pLayout, pHolder, nullptr};
    }
}  // namespace''';end_new='''        return Ui::ResBlockSet{pLayout, pHolder, nullptr};
#endif
    }
}  // namespace'''
changes=[(inc,inc_new),(anchor,new),(end,end_new),('    mBlocks = blocksOf(pHolder);','    mBlocks = blocksOf(pHolder,pArchive,pInto);'),('        mGameOpened = true;\n        mBlocks = blocksOf(MR::createAndAddGameLayoutHolder(pArchive));','''#if defined(NEBULA_XBOX360) && defined(GALAXY_NATIVE_GAME_SYSTEM_SETTINGS_TEST)
        return false; // diagnostic profile has no unchecked game archive fallback
#else
        mGameOpened = true;
        mBlocks = blocksOf(MR::createAndAddGameLayoutHolder(pArchive),pArchive,pInto);'''),('        nebula_log("%s: a mod\'s copy has no usable layout; the game\'s own is used\\n", pArchive);\n    }','        nebula_log("%s: a mod\'s copy has no usable layout; the game\'s own is used\\n", pArchive);\n#endif\n    }'),('        if (!mGameOpened) {\n            mGameOpened = true;\n            mGame = blocksOf(MR::createAndAddGameLayoutHolder(mpArchive));','''#if defined(NEBULA_XBOX360) && defined(GALAXY_NATIVE_GAME_SYSTEM_SETTINGS_TEST)
        return nullptr; // exact profile, never an unvalidated missing-pane fallback
#else
        if (!mGameOpened) {
            mGameOpened = true;
            mGame = blocksOf(MR::createAndAddGameLayoutHolder(mpArchive),mpArchive,mpInto);'''),('        nebula_log("%s: a mod\'s copy has no pane %s of its kind; the game\'s own is used\\n", mpArchive, pName);\n    }','        nebula_log("%s: a mod\'s copy has no pane %s of its kind; the game\'s own is used\\n", mpArchive, pName);\n#endif\n    }')]
def one(text,x,y):
 if text.count(x)!=1:raise ValueError('Settings PaneKit stage anchor mismatch '+x[:80])
 return text.replace(x,y,1)
for x,y in reversed(changes):
 if y in s:s=one(s,y,x)
if hashlib.sha256(s.encode()).hexdigest()!='66acfde047571f9a7268cae1fc22dfc1101c7c0d930802b4e54928dd45744c26':raise ValueError('Wrong pinned PaneKit source')
for x,y in changes:s=one(s,x,y)
file.write_text(s);shutil.copyfile(a.header,base/'include/Game/Ui/SettingsKits360.hpp');print('GALAXY_SETTINGS_PANEKIT_STAGE PASS bounded destination-owned clone')
