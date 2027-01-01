#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Bounded mixed profile, after TextWindow and IconAButton source stages."""
from pathlib import Path
import argparse,hashlib,shutil
p=argparse.ArgumentParser();p.add_argument('--tree',type=Path,required=True);p.add_argument('--header',type=Path,required=True);a=p.parse_args();base=a.tree/'native/petari'
def stage(name,digest,changes):
 f=base/name;s=f.read_text()
 def one(text,x,y):
  if text.count(x)!=1:raise ValueError('SysInfo stage anchor mismatch: '+name+' '+x[:80])
  return text.replace(x,y,1)
 for x,y in reversed(changes):
  if y in s:s=one(s,y,x)
 if hashlib.sha256(s.encode()).hexdigest()!=digest:raise ValueError('Wrong preceding pinned source '+name)
 for x,y in changes:s=one(s,x,y)
 f.write_text(s)
method='        bool BuildTextWindowSized(const void*, u32 bytes, ::LayoutHolder*);'
stage('include/Game/Ui/Layout.hpp','15b959b80c9d1240b00ff1979c2857704a942583a1449d54f28549bc3b2b4b62',[(method,method+'\n        bool BuildSysInfoSized(const void*, u32 bytes, ::LayoutHolder*);')])
inc='#include "Game/Ui/NlytTextWindow360.hpp"';anchor='''#endif

#if defined(NEBULA_XBOX360)
    AnimTransform* Layout::CreatePlainAnimSized''';new='''    bool Layout::BuildSysInfoSized(const void* raw, u32 bytes, ::LayoutHolder* holder) {
        if (mpRootPane || mArenaObjects || mArenaBlocks || !holder) return false;
        if (galaxy360::sysinfo::inspect(raw, bytes) != galaxy360::picture::Result::Ok) return false;
        if (!holder->GetFont("MessageFont26.brfnt") || !holder->PreparePlainTpl("Color.tpl")) return false;
        void* native = ArenaAlloc(bytes);
        if (!native || galaxy360::sysinfo::normalize(raw, bytes, native, bytes) != galaxy360::picture::Result::Ok) return false;
        return Build(native, holder);
    }
'''+anchor
stage('src/Game/Ui/Layout.cpp','a3d3e651e9c7a00681d296c0d7b67d308028959cc1836cbea36df65562315363',[(inc,inc+'\n#include "Game/Ui/SysInfoWindow360.hpp"'),(anchor,new)])
profile='        ,{"IconAButton",416,3,0,1}';body='''    // Il secondo u32 di GetResource('blyt',...,size) è la versione, non i byte.
    if (!nlytBytes || !mLayout->BuildPlainSized(pLayoutRes, nlytBytes, mLayoutHolder) || !mLayout->mpGroupContainer)
        NEBULA_PANIC("Invalid plain checkpoint NLYT");''';changed='''    // Il secondo u32 di GetResource('blyt',...,size) è la versione, non i byte.
#if defined(GALAXY_NATIVE_GAME_SYSTEM_SYSINFO_TEST)
    const bool sysInfoProfile=profile&&!strcmp(profile->name,"SysInfoWindow");
    const bool built=nlytBytes&&(sysInfoProfile?mLayout->BuildSysInfoSized(pLayoutRes,nlytBytes,mLayoutHolder):mLayout->BuildPlainSized(pLayoutRes,nlytBytes,mLayoutHolder));
#else
    const bool built=nlytBytes&&mLayout->BuildPlainSized(pLayoutRes,nlytBytes,mLayoutHolder);
#endif
    if (!built || !mLayout->mpGroupContainer) NEBULA_PANIC("Invalid bounded checkpoint NLYT");'''
stage('src/Game/Screen/LayoutManager.cpp','27bf3cd35d23a3165c822ac297ce83935b39eeef0f68ad952741954c56fd1af0',[(profile,profile+'\n        ,{"SysInfoWindow",2468,13,0,0}'),(body,changed)])
shutil.copyfile(a.header,base/'include/Game/Ui/SysInfoWindow360.hpp');print('GALAXY_SYSINFO_WINDOW_STAGE PASS exact preceding TextWindow and IconAButton source')
