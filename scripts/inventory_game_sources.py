#!/usr/bin/env python3
"""Inventario esatto del codice Nebula pinned. Solo metadata git e sorgenti selezionati."""
import argparse,collections,hashlib,json
from pathlib import Path
import subprocess

PIN='4f40d958b58e6d96e5063c68abd56e605c601869'
BOOTSTRAP=tuple('native/petari/src/Game/System/'+n for n in (
    'NebulaModule.c','NebulaFormat.c','NebulaArena.cpp','GameSystem.cpp',
    'GameAssets.cpp','NebulaFrameClock.cpp','NebulaMods.cpp'))
def inventory(tree,group):
    head=subprocess.check_output(['git','-C',str(tree),'rev-parse','HEAD'],text=True).strip()
    if head!=PIN:raise ValueError('revisione Nebula diversa dal pin')
    paths=subprocess.check_output(['git','-C',str(tree),'ls-tree','-r','--name-only',head,'native/petari/src/Game'],text=True).splitlines()
    sources=sorted(p for p in paths if p.endswith(('.c','.cpp')))
    cpp=sum(p.endswith('.cpp') for p in sources);c=len(sources)-cpp
    if (cpp,c)!=(1594,2):raise ValueError(f'inventario Game inatteso: C++ {cpp}, C {c}')
    components=collections.Counter(p.split('/')[4] for p in sources)
    if group=='all':selected=sources
    elif group=='bootstrap':selected=list(BOOTSTRAP)
    elif group in components:selected=[p for p in sources if p.split('/')[4]==group]
    else:raise ValueError(f'gruppo non valido: {group}')
    if not set(selected)<=set(sources):raise ValueError('gruppo non corrisponde al pin')
    missing=[p for p in selected if not (tree/p).is_file()]
    if missing:raise ValueError('checkout sparse incompleto: '+', '.join(missing[:8]))
    return dict(pin=head,game_cpp=cpp,game_c=c,game_total=len(sources),
        stock_non_windows_total=len(sources)+3,components=dict(sorted(components.items())),
        selected_group=group,selected_count=len(selected),selected=selected,
        inventory_sha256=hashlib.sha256(('\n'.join(sources)+'\n').encode()).hexdigest())
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--tree',type=Path,required=True)
    p.add_argument('--group',default='bootstrap')
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--cmake',type=Path,required=True)
    a=p.parse_args()
    d=inventory(a.tree.resolve(),a.group)
    a.out.write_text(json.dumps(d,indent=2)+'\n')
    a.cmake.write_text('set(GALAXY_PINNED_GAME_SOURCES\n'+''.join('    "'+p+'"\n' for p in d['selected'])+')\n')
    print(f"GALAXY_GAME_INVENTORY PASS: pin={PIN}, Game1596 (1594 C++/2 C), group={a.group} count={d['selected_count']}")
