#!/usr/bin/env python3
"""Isola le definizioni C private del gioco e gli import libm nel solo archive gioco.
Usare soltanto con l'archive completo che contiene nebula_libc.c e libm privata
gia' compilata. Il CRT/newlib dell'host non viene modificato."""
import argparse
from collections import Counter
from pathlib import Path
import tempfile
import os
from isolate_game_allocator import elf_members,symbols,run

# Definizioni strong effettive di native/math/src/nebula_libc.c al pin 4f40d958.
CRT=frozenset("""atoi memcmp memcpy memmove memset strcat strchr strcmp strcpy
strlen strncmp strncpy strrchr strstr strtol strtoul wcslen""".split())
# Stessa ABI approvata da ports/xbox360/petari_math/remap_math_imports.py.
MATH=frozenset("""trunc floor round sin cos tan atan atan2 asin acos pow
sinf cosf tanf atanf atan2f asinf acosf powf floorf ceilf fmodf lround sincos sincosf""".split())

def isolate(src,dst,nm,objcopy,ranlib,host_audit=False):
    src=Path(src).resolve();dst=Path(dst).resolve()
    if src==dst:raise ValueError('input/output distinti')
    members=elf_members(src,host_audit)
    defs,refs=symbols(nm,src)
    used={s for s,_ in defs}|set(refs)
    mapping={s:'__galaxy_game_crt_'+s for s in CRT}
    for old,new in mapping.items():
        if new in used or [(kind,n) for (s,kind),n in defs.items() if s==old]!=[('T',1)]:
            raise ValueError(f'CRT game: definizione unica strong richiesta, senza collisione: {old}')
    # Le wrapper matematiche hanno gia' i nomi privati. Non toccare
    # i simboli standard dell'host, e rifiutare definizioni math non isolate.
    for name in MATH:
        prefix='galaxy_nebula_'+name
        if any(s==name for s,_ in defs):
            raise ValueError(f'libm raw definita nel game archive: {name}')
        if [(kind,n) for (s,kind),n in defs.items() if s==prefix]!=[('T',1)]:
            raise ValueError(f'libm privata richiesta: {prefix}')
        if name in refs:mapping[name]=prefix
    unsupported={s for s in refs if s.startswith('__sincos') or s in {n+"l" for n in MATH}}
    if unsupported:raise ValueError('ABI libm import non verificata: '+', '.join(sorted(unsupported)))
    dst.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='galaxy-crt-',dir=dst.parent) as temp:
        t=Path(temp);rename=t/'symbols.txt'
        rename.write_text(''.join(f'{a} {b}\n' for a,b in sorted(mapping.items())))
        out=t/'isolated.a';run(objcopy,'--redefine-syms',rename,src,out);run(ranlib,out)
        if elf_members(out,host_audit)!=members:raise ValueError('numero membri archive modificato')
        afterdefs,afterrefs=symbols(nm,out)
        wantdefs=Counter();wantrefs=Counter()
        for (s,k),n in defs.items():wantdefs[(mapping.get(s,s),k)]+=n
        for s,n in refs.items():wantrefs[mapping.get(s,s)]+=n
        if afterdefs!=wantdefs or afterrefs!=wantrefs:
            raise ValueError('delta nm inatteso dopo isolamento CRT/libm')
        os.replace(out,dst)
    print(f'GALAXY_GAME_CRT_ISOLATION PASS: {members} members, {len(CRT)} game CRT definitions, '
          f'{len(mapping)-len(CRT)} libm import names, {sum(refs[s] for s in mapping)} references renamed')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('input',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--nm',required=True);p.add_argument('--objcopy',required=True);p.add_argument('--ranlib',required=True)
    p.add_argument('--host-audit',action='store_true')
    a=p.parse_args()
    try:isolate(a.input,a.output,a.nm,a.objcopy,a.ranlib,a.host_audit)
    except (ValueError,OSError) as exc:raise SystemExit('GALAXY_GAME_CRT_ISOLATION FAIL: '+str(exc))
