#!/usr/bin/env python3
"""Stage exact diagnostic ErrorMessageWindow LayoutManager size boundary only."""
import argparse
import hashlib
from pathlib import Path

FILE="native/petari/src/Game/Screen/LayoutManager.cpp"
SHA="363f1a9cb344b0a1f5acc303020b8a9935c5539e48daf932c755d54955dfe2df"
INC='#include "Game/System/LayoutHolder.hpp"'
INC_NEW=INC+'\n#if defined(GALAXY_NATIVE_GAME_ERROR_WATCHER_TEST)\n#include "Game/System/AssetFolder.hpp"\n#include <nebula_module.h>\n#endif'
ANCHOR='''    mLayoutHolder = MR::createAndAddLayoutHolder(pArchiveName);

    MR::FormattedName layoutResName("%s.brlyt", pLayoutName);
    void* pLayoutRes = mLayoutHolder->GetResource('blyt', layoutResName.c_str(), nullptr);

    mLayout = new Ui::Layout();
    mLayout->Build(pLayoutRes, mLayoutHolder);'''
NEW='''    mLayoutHolder = MR::createAndAddLayoutHolder(pArchiveName);
#if defined(GALAXY_NATIVE_GAME_ERROR_WATCHER_TEST)
    // Questo checkpoint termina prima di qualsiasi altra finestra e non
    // è il lettore generale di NLYT/NLAN. Mai fallback a Build senza size.
    if (!mLayoutHolder || !mLayoutHolder->mArchive ||
        strcmp(pArchiveName, "ErrorMessageWindow") || strcmp(pLayoutName, "ErrorMessageWindow"))
        NEBULA_PANIC("Unexpected layout in plain ErrorMessageWindow checkpoint");
    if (mLayoutHolder->mAnimRes.mCount != 0)
        NEBULA_PANIC("Unvalidated NLAN in plain layout checkpoint");
#endif

    MR::FormattedName layoutResName("%s.brlyt", pLayoutName);
    void* pLayoutRes = mLayoutHolder->GetResource('blyt', layoutResName.c_str(), nullptr);

    mLayout = new Ui::Layout();
#if defined(GALAXY_NATIVE_GAME_ERROR_WATCHER_TEST)
    if (!pLayoutRes) NEBULA_PANIC("Missing ErrorMessageWindow NLYT");
    // GetResource('blyt',...,size) restituisce il secondo u32 (versione),
    // non i byte. Usare l'AssetFolder vero che detiene il record.
    const u32 nlytBytes = mLayoutHolder->mArchive->getResSize(pLayoutRes);
    if (!nlytBytes || !mLayout->BuildPlainSized(pLayoutRes, nlytBytes, mLayoutHolder) ||
        !mLayout->mpGroupContainer)
        NEBULA_PANIC("Invalid plain ErrorMessageWindow NLYT");
    nebula_log("GALAXY_LAYOUTMANAGER_PLAIN bytes=%u panes=%u groups=%u\n",
               nlytBytes, mLayout->GetOrder().mNum,
               static_cast<u32>(mLayout->mpGroupContainer->mGroupList.Size()));
#else
    mLayout->Build(pLayoutRes, mLayoutHolder);
#endif'''
# String literal contains a literal newline in Python triple quotes? Preserve C escape.
NEW=NEW.replace('groups=%u\n"',r'groups=%u\n"')
def one(s,a,b):
    if s.count(a)!=1:raise ValueError("LayoutManager anchor mismatch")
    return s.replace(a,b,1)
def stage(root):
    p=root/FILE;s=p.read_text()
    if NEW in s:s=one(s,NEW,ANCHOR)
    if INC_NEW in s:s=one(s,INC_NEW,INC)
    if hashlib.sha256(s.encode()).hexdigest()!=SHA:raise ValueError("Original LayoutManager source mismatch")
    p.write_text(one(one(s,INC,INC_NEW),ANCHOR,NEW))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--tree",type=Path,required=True);a=p.parse_args();stage(a.tree)
