#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Stage narrow size-backed TPL cache in the original pinned LayoutHolder."""
import argparse
import hashlib
import shutil
from pathlib import Path
FILES=(('include/Game/System/LayoutHolder.hpp','591eaf9a72b0497e82363219d7cd39372f26245403bb2413cb469bee3b430ce9'),('src/Game/System/LayoutHolder.cpp','9a61569c89bfa4b922c030221c88882dfd815c91458252f6d8273430e4d13e34'))
HEADER='    virtual Ui::Font* GetFont(const char*);'
HEADER_NEW=HEADER+'''\n#if defined(NEBULA_XBOX360)
    // Diagnostico: prepara il solo sottoinsieme TPL verificato; non cambia
    // il comportamento delle altre risorse o del normale GetResource.
    bool PreparePlainTpl(const char* name);
#endif'''
INC='#include <nebula_game_api.h>'
INC_NEW=INC+'''\n#if defined(NEBULA_XBOX360)
#include "Game/System/NebulaArena.hpp"
#include "Game/Ui/TplPlain360.hpp"
#endif'''
FUNC='Ui::Font* LayoutHolder::GetFont(const char* pName) {'
FUNC_NEW='''#if defined(NEBULA_XBOX360)
bool LayoutHolder::PreparePlainTpl(const char* name) {
    if (!name || !mArchive) return false;
    auto* entry = mResOther.findFileInfo(name);
    if (!entry || !entry->mName || MR::strcasecmp(entry->mName, name) ||
        !entry->mData || !entry->mResource || !entry->mSize ||
        mArchive->getResSize(entry->mData) != entry->mSize) return false;
    auto* owner = NebulaArena::findFromRoot(this);
    if (!owner) return false;
    galaxy360::tpl::Plan plan;
    if (galaxy360::tpl::inspect(entry->mData, entry->mSize, plan) != galaxy360::tpl::Result::Ok) return false;
    // mData è sempre la risorsa originale: mResource è l'unico puntatore
    // letto da ResTable/GetResource. Nessun aggiornamento o seconda conversione.
    if (entry->mResource != entry->mData) {
        return NebulaArena::findFromRoot(entry->mResource) == owner;
    }
    void* native = owner->alloc(entry->mSize, 32);
    if (!native) return false;
    if (galaxy360::tpl::normalize(entry->mData, entry->mSize, native, entry->mSize) != galaxy360::tpl::Result::Ok) {
        owner->free(native);
        return false;
    }
    entry->mResource = native;
    return true;
}
#endif

'''+FUNC

def one(s,a,b):
    if s.count(a)!=1:raise ValueError('LayoutHolder anchor mismatch')
    return s.replace(a,b,1)

def stage(root):
    root=root/'native/petari'
    for (name,digest),changes in zip(FILES,(((HEADER,HEADER_NEW),),((INC,INC_NEW),(FUNC,FUNC_NEW)))):
        p=root/name;s=p.read_text()
        for a,b in changes:
            if b in s:s=one(s,b,a)
        if hashlib.sha256(s.encode()).hexdigest()!=digest:raise ValueError('Original LayoutHolder source mismatch: '+name)
        for a,b in changes:s=one(s,a,b)
        p.write_text(s)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--tree',type=Path,required=True);p.add_argument('--header',type=Path,required=True);a=p.parse_args();stage(a.tree);shutil.copyfile(a.header,a.tree/'native/petari/include/Game/Ui/TplPlain360.hpp')
