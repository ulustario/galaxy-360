#!/usr/bin/env python3
"""Correzione overload GCC del gruppo MapObj (pin Nebula)."""
from pathlib import Path
import argparse

def stage(tree):
    p=tree/'native/petari/src/Game/MapObj/SpringWaterFloaterSpot.cpp'
    s=p.read_text()
    old='Joint* joint = MR::getJoint(this, static_cast< u16 >(0));'
    new='Joint* joint = MR::getJoint(this, static_cast< u32 >(0));'
    # JointUtil.hpp dichiara getJoint(LiveActor*, u32) e (LiveActor*, const char*).
    # In GCC lo zero di tipo u16 resta candidato null pointer; u32 e' la
    # corrispondenza esatta dell'indice numerico originale.
    if s.count(old)==1 and new not in s:p.write_text(s.replace(old,new,1))
    elif s.count(new)!=1 or old in s:raise ValueError('anchor overload SpringWaterFloaterSpot inatteso')
    print('GALAXY_GAME_GCC_MAPOBJ_STAGE PASS')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--tree',type=Path,required=True)
    stage(p.parse_args().tree.resolve())
