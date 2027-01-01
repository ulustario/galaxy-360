#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Private bounded IconAButton dependency, no broader LayoutManager fallback."""
from pathlib import Path
import argparse
p=argparse.ArgumentParser();p.add_argument('--tree',type=Path,required=True);a=p.parse_args()
f=a.tree/'native/petari/src/Game/Screen/LayoutManager.cpp';s=f.read_text()
def replace(old,new):
 global s
 if s.count(old)!=1:raise ValueError('Icon profile anchor mismatch: '+old[:100])
 s=s.replace(old,new,1)
if 'GALAXY_LAYOUTMANAGER_ICON_APPEAR' not in s:
 replace(',{"WipeRing",304,2,0,0}\n#endif',',{"WipeRing",304,2,0,0}\n#endif\n#if defined(GALAXY_NATIVE_GAME_SYSTEM_SYSINFO_TEST)\n        ,{"IconAButton",416,3,0,1}\n#endif')
 replace('            if (!profile || profile->anims!=1 || i!=0 || !entry || !entry->mName || strcmp(entry->mName,"Position.brlan") ||','''#if defined(GALAXY_NATIVE_GAME_SYSTEM_SYSINFO_TEST)
            const bool iconProfile=profile&&!strcmp(profile->name,"IconAButton");
#else
            constexpr bool iconProfile=false;
#endif
            const char* expectedAnim=iconProfile?"Appear.brlan":"Position.brlan";
            if (!profile || profile->anims!=1 || i!=0 || !entry || !entry->mName || strcmp(entry->mName,expectedAnim) ||''')
 replace('            nebula_log("GALAXY_LAYOUTMANAGER_POSITION bytes=%u frames=%u native_clone=1 owner=1\\n",bytes,20u);','''            if(iconProfile)nebula_log("GALAXY_LAYOUTMANAGER_ICON_APPEAR bytes=%u frames=%u native_clone=1 owner=1\\n",bytes,20u);
            else nebula_log("GALAXY_LAYOUTMANAGER_POSITION bytes=%u frames=%u native_clone=1 owner=1\\n",bytes,20u);''')
 f.write_text(s)
print('GALAXY_LAYOUTMANAGER_ICON_STAGE PASS')
