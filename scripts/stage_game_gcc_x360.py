#!/usr/bin/env python3
"""Correzioni esatte GCC dei gruppi MapObj e Screen (pin Nebula)."""
from pathlib import Path
import argparse

def stage_mapobj(tree):
    # MapObj: corrispondenza esatta dell'indice.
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
def stage_screen(tree):
    # GalaxyMap.cpp contiene specializzazioni vuote dopo l'uso implicito del
    # distruttore nel costruttore. Il generico in Array.hpp e' gia' identico:
    # eliminare le specializzazioni ridondanti preserva la distruzione membri.
    array=tree/'native/petari/include/Game/Util/Array.hpp'
    if '    Vector< T >::~Vector() {\n    }' not in array.read_text():
        raise ValueError('distruttore Vector generico inatteso')
    p=tree/'native/petari/src/Game/Screen/GalaxyMap.cpp'
    s=p.read_text()
    marker='// GALAXY_GCC_VECTOR_DTOR: istanziazione del distruttore generico identico.'
    if marker not in s:
        for cls in ('GalaxyMapIcon','GalaxyMapCometIcon','GalaxyMapDomeIcon','GalaxyMapTicoIcon'):
            old=f'template <>\ninline MR::Vector< MR::AssignableArray< {cls}* > >::~Vector() {{\n}}\n'
            if s.count(old)!=1:raise ValueError(f'anchor Vector {cls} inatteso')
            s=s.replace(old,'',1)
        s=s.replace('void GalaxyMap::init(',marker+'\nvoid GalaxyMap::init(',1)
        p.write_text(s)
    print('GALAXY_GAME_GCC_GALAXYMAP_STAGE PASS')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--tree',type=Path,required=True)
    p.add_argument('--group',choices=('all','MapObj','Screen'),default='all')
    a=p.parse_args();tree=a.tree.resolve()
    if a.group in ('all','MapObj'):stage_mapobj(tree)
    if a.group in ('all','Screen'):stage_screen(tree)
