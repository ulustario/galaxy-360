#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
import argparse,hashlib,shutil
from pathlib import Path
FILES=[('include/Game/Ui/Layout.hpp', 'ed3ee37ba9bc8aea59cb70c1f45d9d0fcff69f7957716853002c11214445497f'), ('src/Game/Ui/Layout.cpp', 'daba64ed95d5984368c26eeb4fd4e7087e0ae465909648a0fca02339fcb9b0a8')]
METHOD='        bool BuildPictureSized(const void*, u32 bytes, ::LayoutHolder*);'
METHOD_NEW='        bool BuildPictureSized(const void*, u32 bytes, ::LayoutHolder*);\n        AnimTransform* CreatePlainAnimSized(const void*, u32 bytes);'
INC='#include "Game/Ui/NlytPicture360.hpp"'
INC_NEW=INC+'\n#include "Game/Ui/NlanPlain360.hpp"'
ANCHOR='    AnimTransform* Layout::CreateAnimTransform() {'
NEW='#if defined(NEBULA_XBOX360)\n    AnimTransform* Layout::CreatePlainAnimSized(const void* raw, u32 bytes) {\n        // Sottoinsieme verificato: curve di traslazione dei pane e visibilità.\n        if (!mpRootPane || !galaxy_nlan::validate(raw, bytes)) return nullptr;\n        const auto* file = static_cast<const u8*>(raw);\n        galaxy_nlan::Plain p{file, bytes, nullptr, false};\n        for (u32 i = 0; i < p.read(24); ++i) {\n            const char* name = reinterpret_cast<const char*>(file + p.read(32) + p.read(p.read(28) + 16*i));\n            if (!FindPane(name)) return nullptr;\n        }\n        void* native = ArenaAlloc(bytes);\n        const u16 endian = 0x0102;\n        const bool big = *reinterpret_cast<const u8*>(&endian) == 1;\n        if (!native || !galaxy_nlan::clone(raw, bytes, native, bytes, big)) return nullptr;\n        return CreateAnimTransform(native, nullptr);\n    }\n#endif\n\n'+ANCHOR
def one(s,a,b):
 if s.count(a)!=1:raise ValueError('NLAN stage anchor mismatch')
 return s.replace(a,b,1)
def stage(root,header):
 base=root/'native/petari'
 for (name,digest),changes in zip(FILES,(((METHOD,METHOD_NEW),),((INC,INC_NEW),(ANCHOR,NEW)))):
  p=base/name;s=p.read_text()
  for a,b in changes:
   if b in s:s=one(s,b,a)
  if hashlib.sha256(s.encode()).hexdigest()!=digest:raise ValueError('Expected exact previously staged picture source: '+name)
  for a,b in changes:s=one(s,a,b)
  p.write_text(s)
 shutil.copyfile(header,base/'include/Game/Ui/NlanPlain360.hpp')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--tree',type=Path,required=True);p.add_argument('--header',type=Path,required=True);a=p.parse_args();stage(a.tree,a.header)
