#!/usr/bin/env python3
"""Correzioni esatte GCC del codice Game (pin Nebula)."""
from pathlib import Path
import argparse

def stage_c_prelude(tree):
    # Le sole TU C originali, NebulaFormat.c e NebulaModule.c, non usano
    # char16_t/char32_t o conversioni mbrtoc*. Newlib xsdk non ha uchar.h.
    # Non inventare typedef/API: il ramo C++ (char16_t builtin) resta invariato.
    p=tree/'native/include/nebula_prelude.h'
    s=p.read_text()
    old='#include <math.h>\n#include <uchar.h>'
    new='''#include <math.h>
#if !defined(__XSDK__) || __has_include(<uchar.h>)
#include <uchar.h>
#endif'''
    if s.count(old)==1 and new not in s:p.write_text(s.replace(old,new,1))
    elif s.count(new)!=1 or old in s:raise ValueError('anchor prelude C inatteso')
    print('GALAXY_GAME_GCC_C_PRELUDE_STAGE PASS')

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

def stage_abstract_bases(tree):
    # Queste basi non vengono mai istanziate: tutte le forme/oggetti reali
    # ridefiniscono i metodi. Le dichiarazioni non-pure puntavano a corpi
    # inesistenti e GCC emette la vtable della base nel costruttore O0.
    # Esplicitare l'astrazione evita di inventare una implementazione vuota.
    changes=(
        ('native/petari/include/Game/AreaObj/AreaForm.hpp',
         ('virtual void init(const TableIter&);','virtual bool isInVolume(const Vec3f&) const;'),
         ('virtual void init(const TableIter&)=0;','virtual bool isInVolume(const Vec3f&) const=0;')),
        ('native/petari/include/Game/MapObj/SimpleBreakableObj.hpp',
         ('virtual void control() override;',),
         ('virtual void control() override=0;',))
    )
    for rel,olds,news in changes:
        p=tree/rel;s=p.read_text()
        # SimpleBreakableObj.hpp ha una seconda override concreta con la
        # stessa firma: applicare solo alla sottoclasse base delimitata.
        if rel.endswith('SimpleBreakableObj.hpp'):
            before,sep,after=s.partition('class SimpleBreakableObj : public SimpleBreakableObjBase')
            if not sep:raise ValueError('classe concreta SimpleBreakableObj assente')
            fragment=before
        else:
            fragment,sep,after=s,'',''
        for old,new in zip(olds,news):
            if fragment.count(old)==1 and new not in fragment:fragment=fragment.replace(old,new,1)
            elif fragment.count(new)!=1 or old in fragment:raise ValueError('anchor abstract base inatteso '+rel)
        out=fragment+sep+after
        if out!=s:p.write_text(out)
    print('GALAXY_GAME_GCC_ABSTRACT_BASES_STAGE PASS')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--tree',type=Path,required=True)
    p.add_argument('--group',choices=('all','MapObj','Screen','AreaObj'),default='all')
    a=p.parse_args();tree=a.tree.resolve()
    stage_c_prelude(tree)
    if a.group in ('all','MapObj'):stage_mapobj(tree)
    if a.group in ('all','Screen'):stage_screen(tree)
    if a.group in ('all','MapObj','AreaObj'):stage_abstract_bases(tree)
