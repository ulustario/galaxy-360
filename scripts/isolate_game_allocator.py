#!/usr/bin/env python3
"""Isola gli operatori new/delete del solo archive gioco Nebula (ELF Itanium ABI).
Nessun --wrap globale, nessuna modifica al CRT host o SDK.
"""
import argparse
from collections import Counter
from pathlib import Path
import subprocess
import tempfile
import os
import re


def run(tool, *args):
    p=subprocess.run([tool,*map(str,args)], text=True, capture_output=True)
    if p.returncode:
        raise ValueError(f'{tool}: {p.stderr.strip()}')
    return p.stdout


def elf_members(path, host_audit=False):
    # Legge archive a membri normali, non thin/bitcode; non dipende da nomi
    # univoci (il gioco ha molte TU con stesso basename).
    data=Path(path).read_bytes()
    if not data.startswith(b'!<arch>\n'):
        raise ValueError('serve un archive GNU/BSD normale, non thin o LLVM bitcode')
    pos=8;count=0
    while pos<len(data):
        if len(data)-pos<60 or data[pos+58:pos+60]!=b'`\n':
            raise ValueError('header membro ar non valido')
        name=data[pos:pos+16].rstrip(b' ')
        size=int(data[pos+48:pos+58].decode('ascii').strip())
        start=pos+60;end=start+size
        if size<0 or end>len(data):raise ValueError('membro ar troncato')
        blob=data[start:end]
        if name.startswith(b'#1/'):
            n=int(name[3:]);name=blob[:n].rstrip(b'\0');blob=blob[n:]
        if name not in (b'/',b'//',b'/SYM64/',b'__.SYMDEF',b'__.SYMDEF SORTED'):
            # Un ELF relocabile PPC32 big-endian. Host audit esplicito solo per il gate.
            if len(blob)<20 or blob[:4]!=b'\x7fELF' or blob[5] not in (1,2):
                raise ValueError(f'membro non ELF relocabile: {name!r}')
            order='little' if blob[5]==1 else 'big'
            typ=int.from_bytes(blob[16:18],order);machine=int.from_bytes(blob[18:20],order)
            if typ!=1 or (not host_audit and (blob[4],blob[5],machine)!=(1,2,20)):
                raise ValueError(f'ABI membro non compatibile: {name!r}')
            # Anche LTO fat ELF non e' sicuro da rinominare: il compilatore
            # rigenererebbe la symbol table da IR con i nomi originali.
            if b'.gnu.lto_' in blob or b'.llvmbc' in blob or b'.llvm.lto' in blob or b'__LLVM' in blob:
                raise ValueError('LTO/bitcode non supportato: compilare archive gioco senza LTO')
            count+=1
        pos=end+(size&1)
    if pos!=len(data) or not count:raise ValueError('archive vuoto o padding invalido')
    return count


def symbols(nm, archive):
    defs=Counter();refs=Counter()
    for line in run(nm,'-g','--format=posix',archive).splitlines():
        words=line.split()
        if len(words)<2 or len(words[1])!=1 or line.endswith(':'):continue
        sym,kind=words[0],words[1]
        # U = unresolved; weak undefined symbols w/v non hanno value.
        if kind=='U' or (kind in ('w','v') and len(words)==2):refs[sym]+=1
        else:defs[(sym,kind)]+=1
    return defs,refs


def allocation_name(name):
    return name.startswith(('_Znw','_Zna','_Zdl','_Zda'))


def isolate(src,dst,nm,objcopy,ranlib,host_audit=False):
    src=Path(src).resolve();dst=Path(dst).resolve()
    if src==dst:raise ValueError('input e output devono essere distinti')
    members=elf_members(src,host_audit)
    defs,refs=symbols(nm,src)
    defined={s for s,k in defs};used=defined|set(refs)
    # size_t in PPC32 e' di norma unsigned int (j); host LP64 usa m.
    # Determinarlo dalle definizioni, non riscrivere archetipi inesistenti.
    scalar=[m for m in ('j','m') if '_Znw'+m in defined]
    if len(scalar)!=1:raise ValueError('ABI operator new(size_t) ambiguo o mancante')
    m=scalar[0]
    names={f'_Znw{m}':'new',f'_Znw{m}i':'new_align',f'_Znw{m}P11NebulaArena':'new_arena',
           f'_Znw{m}P11NebulaArenai':'new_arena_align',f'_Zna{m}':'new_array',f'_Zna{m}i':'new_array_align',
           f'_Zna{m}P11NebulaArenai':'new_array_arena_align','_ZdlPv':'delete','_ZdaPv':'delete_array'}
    mapping={old:'__galaxy_game_alloc_'+new for old,new in names.items()}
    # Standard placement new/delete (non allocano) rimangono invariati.
    placement={f'_Znw{m}Pv',f'_Zna{m}Pv','_ZdlPvS_','_ZdaPvS_'}
    extra=sorted(s for s in used if allocation_name(s) and s not in mapping and s not in placement)
    if extra:raise ValueError('operatori non supportati (sized/aligned/nothrow o ABI inattesa): '+', '.join(extra))
    for old,new in mapping.items():
        if new in used:raise ValueError('nome sostituto gia presente: '+new)
        variants=[(k,n) for (s,k),n in defs.items() if s==old]
        if variants!=[('T',1)]:raise ValueError(f'{old} deve avere una unica definizione strong T: {variants}')
    # Una sola operazione per archive rinomina sia definizioni sia riferimenti
    # in ogni membro. L'originale resta intatto anche in caso di errore.
    dst.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='galaxy-alloc-',dir=dst.parent) as temp:
        t=Path(temp);rename=t/'symbols.txt';rename.write_text(''.join(f'{a} {b}\n' for a,b in mapping.items()))
        out=t/'isolated.a';run(objcopy,'--redefine-syms',rename,src,out);run(ranlib,out)
        if elf_members(out,host_audit)!=members:raise ValueError('numero membri archive modificato')
        afterdefs,afterrefs=symbols(nm,out)
        wantdefs=Counter();wantrefs=Counter()
        for (s,k),n in defs.items():wantdefs[(mapping.get(s,s),k)]+=n
        for s,n in refs.items():wantrefs[mapping.get(s,s)]+=n
        if afterdefs!=wantdefs or afterrefs!=wantrefs:
            raise ValueError('nm audit fallito: simboli oltre i nove mapping modificati o riferimenti non rinominati')
        os.replace(out,dst)
    print(f'GALAXY_GAME_ALLOC_ISOLATION PASS: {members} ELF members, {len(mapping)} owned definitions, '+
          f'{sum(refs[s] for s in mapping)} game references renamed, other global symbols unchanged')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--nm',required=True);p.add_argument('--objcopy',required=True);p.add_argument('--ranlib',required=True)
    p.add_argument('--host-audit',action='store_true',help='Test ELF host only, never for target package')
    a=p.parse_args()
    try:isolate(a.input,a.output,a.nm,a.objcopy,a.ranlib,a.host_audit)
    except (ValueError,OSError) as exc:raise SystemExit('GALAXY_GAME_ALLOC_ISOLATION FAIL: '+str(exc))
