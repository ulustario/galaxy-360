#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Stage original Layout sized Picture subset after pinned plain stage."""
import argparse
import hashlib
import shutil
from pathlib import Path
FILES=(('include/Game/Ui/Layout.hpp','caeb6bd5bc1dafa3c7fde8e6ab2e7fd6592e6420f84fc60cf2e2ebb71d3ab4a1'),('src/Game/Ui/Layout.cpp','1b444f84c2aa73736ba102baf0da52ddefe983487977a04bf51bcf777d371d29'))
HEADER='namespace Ui {'
HEADER_NEW='class LayoutHolder;\n\n'+HEADER
METHOD='        bool BuildPlainSized(const void*, u32 bytes, ResourceAccessor*);'
METHOD_NEW=METHOD+'''\n        // Bounded root + one Picture, material and texture; no animation.
        bool BuildPictureSized(const void*, u32 bytes, ::LayoutHolder*);'''
INC='#include "Game/Ui/NlytPlain360.hpp"'
INC_NEW=INC+'\n#include "Game/Ui/NlytPicture360.hpp"\n#include "Game/System/LayoutHolder.hpp"'
ANCHOR='''#endif

    AnimTransform* Layout::CreateAnimTransform() {'''
NEW='''    bool Layout::BuildPictureSized(const void* raw, u32 bytes, ::LayoutHolder* holder) {
        if (mpRootPane || mArenaObjects || mArenaBlocks || !holder) return false;
        galaxy360::picture::Plan plan;
        if (galaxy360::picture::inspect(raw, bytes, plan) != galaxy360::picture::Result::Ok) return false;
        const auto* file = static_cast<const u8*>(raw);
        const char* texture = reinterpret_cast<const char*>(file + plan.pool + galaxy360::picture::le32(file + plan.textures));
        // Texture is an actual asset and has an owner separate from the
        // private NLYT clone, retained for the whole layout's lifetime.
        if (!holder->PreparePlainTpl(texture)) return false;
        void* native = ArenaAlloc(bytes);
        if (!native || galaxy360::picture::normalize(raw, bytes, native, bytes) != galaxy360::picture::Result::Ok) return false;
        return Build(native, holder);
    }
'''+ANCHOR

def one(s,a,b):
    if s.count(a)!=1:raise ValueError('Layout Picture stage anchor mismatch')
    return s.replace(a,b,1)
def stage(root,header):
    base=root/'native/petari'
    for (name,digest),changes in zip(FILES,(((HEADER,HEADER_NEW),(METHOD,METHOD_NEW)),((INC,INC_NEW),(ANCHOR,NEW)))):
        p=base/name;s=p.read_text()
        for a,b in changes:
            if b in s:s=one(s,b,a)
        if hashlib.sha256(s.encode()).hexdigest()!=digest:raise ValueError('Expected exact previously staged plain layout source: '+name)
        for a,b in changes:s=one(s,a,b)
        p.write_text(s)
    shutil.copyfile(header,base/'include/Game/Ui/NlytPicture360.hpp')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--tree',type=Path,required=True);p.add_argument('--header',type=Path,required=True);a=p.parse_args();stage(a.tree,a.header)
