#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import argparse,hashlib,shutil
FILES=(('include/Game/Ui/Layout.hpp','713d3ad6cfdb105a1e8edb28b8bfd5c4b3eb4bbd2597e4da19b702a55bb3a78f'),('src/Game/Ui/Layout.cpp','34d541efd6533741edc7faba91ca053ad14e940aa394089428e7b9cf6abdf697'))
METHOD='        bool BuildPictureSized(const void*, u32 bytes, ::LayoutHolder*);'
METHOD_NEW=METHOD+'\n        bool BuildTextWindowSized(const void*, u32 bytes, ::LayoutHolder*);'
INC='#include "Game/Ui/NlytPicture360.hpp"'
INC_NEW=INC+'\n#include "Game/Ui/NlytTextWindow360.hpp"'
ANCHOR='''#endif

#if defined(NEBULA_XBOX360)
    AnimTransform* Layout::CreatePlainAnimSized'''
NEW='''    bool Layout::BuildTextWindowSized(const void* raw, u32 bytes, ::LayoutHolder* holder) {
        if (mpRootPane || mArenaObjects || mArenaBlocks || !holder) return false;
        galaxy360::textwindow::Plan plan;
        if (galaxy360::textwindow::inspect(raw, bytes, plan) != galaxy360::picture::Result::Ok) return false;
        if (plan.kind == galaxy360::textwindow::Kind::Text) {
            if (!holder->GetFont("MessageFont26.brfnt")) return false;
        } else if (!holder->PreparePlainTpl("Color.tpl")) return false;
        void* native = ArenaAlloc(bytes);
        if (!native || galaxy360::textwindow::normalize(raw, bytes, native, bytes) != galaxy360::picture::Result::Ok) return false;
        return Build(native, holder);
    }
'''+ANCHOR
def one(s,a,b):
 if s.count(a)!=1:raise ValueError("TextBox/Window stage anchor mismatch")
 return s.replace(a,b,1)
def stage(root,header):
 base=root/'native/petari'
 for (name,digest),changes in zip(FILES,(((METHOD,METHOD_NEW),),((INC,INC_NEW),(ANCHOR,NEW)))):
  p=base/name;s=p.read_text()
  for a,b in changes:
   if b in s:s=one(s,b,a)
  if hashlib.sha256(s.encode()).hexdigest()!=digest:raise ValueError("Expected exact preceding NLAN/Picture source: "+name)
  for a,b in changes:s=one(s,a,b)
  p.write_text(s)
 shutil.copyfile(header,base/'include/Game/Ui/NlytTextWindow360.hpp')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--tree',type=Path,required=True);p.add_argument('--header',type=Path,required=True);a=p.parse_args();stage(a.tree,a.header)
