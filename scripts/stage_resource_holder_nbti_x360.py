#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
import argparse,hashlib,shutil
from pathlib import Path
SHA='a9a748a93e32223ce0ce7e97a7fbf541f09968ebc3e7e9f8690f3f1806e4b882'
INC='#include <nebula_game_api.h>'
INC_NEW=INC+'\n#if defined(NEBULA_XBOX360)\n#include "Game/Render/NbtiPlain360.hpp"\n#endif'
ANCHOR='        // Found by its file name, extension and all.\n        return mFileInfoTable->add(pName, new ResTIMG(ResTIMG::fromNative(*static_cast< const NebulaTextureInfo* >(pData))), false);'
NEW='        // Found by its file name, extension and all.\n#if defined(NEBULA_XBOX360)\n        {\n            // Il record LE dell\'AssetFolder è immutabile. La sua lunghezza\n            // reale viene verificata prima di una copia privata dell\'arena.\n            if (!mArena || !mArchive || !rItem.mSize || mArchive->getResSize(pData) != rItem.mSize ||\n                galaxy360::nbti::inspect(pData, rItem.mSize) != galaxy360::nbti::Result::Ok)\n                NEBULA_PANIC("Invalid or unsupported standalone NBTI texture");\n            void* native = mArena->alloc(rItem.mSize, 32);\n            if (!native || galaxy360::nbti::normalize(pData, rItem.mSize, native, rItem.mSize) != galaxy360::nbti::Result::Ok)\n                NEBULA_PANIC("Cannot prepare native NBTI texture");\n            return mFileInfoTable->add(pName, new ResTIMG(ResTIMG::fromNative(*static_cast<const NebulaTextureInfo*>(native))), false);\n        }\n#else\n        return mFileInfoTable->add(pName, new ResTIMG(ResTIMG::fromNative(*static_cast< const NebulaTextureInfo* >(pData))), false);\n#endif'
def one(s,a,b):
 if s.count(a)!=1:raise ValueError('Original ResourceHolder anchor mismatch')
 return s.replace(a,b,1)
def stage(root,header):
 base=root/'native/petari';p=base/'src/Game/System/ResourceHolder.cpp';s=p.read_text()
 for a,b in ((INC,INC_NEW),(ANCHOR,NEW)):
  if b in s:s=one(s,b,a)
 if hashlib.sha256(s.encode()).hexdigest()!=SHA:raise ValueError('Expected exact original ResourceHolder source')
 for a,b in ((INC,INC_NEW),(ANCHOR,NEW)):s=one(s,a,b)
 p.write_text(s);shutil.copyfile(header,base/'include/Game/Render/NbtiPlain360.hpp')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--tree',type=Path,required=True);p.add_argument('--header',type=Path,required=True);a=p.parse_args();stage(a.tree,a.header)
