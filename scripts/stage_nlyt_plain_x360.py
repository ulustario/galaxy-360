#!/usr/bin/env python3
"""Stage isolated size-aware plain NLYT gate; the general Layout::Build remains untouched."""
import argparse
import hashlib
from pathlib import Path
import shutil

H="native/petari/include/Game/Ui/Layout.hpp"
C="native/petari/src/Game/Ui/Layout.cpp"
HASHES={
    H:"f283eab99e2dc6d7b62d556ea56ecf53a3af79d4509edf1605149558bb3f1fc4",
    C:"25994f9dc32301a0daacab02af36cf836c98d7a29340ee31e0b34cad0253978b",
}
HANCHOR="        virtual bool Build(const void*, ResourceAccessor*);"
HADD=HANCHOR+"""
#if defined(NEBULA_XBOX360)
        // Prima prova verificata, solo Pane/Bounding e gruppi. Non
        // sostituisce il percorso generale dei materiali/picture/animazioni.
        bool BuildPlainSized(const void*, u32 bytes, ResourceAccessor*);
#endif"""
CANCHOR='\n    AnimTransform* Layout::CreateAnimTransform() {'
CADD="""
#if defined(NEBULA_XBOX360)
    bool Layout::BuildPlainSized(const void* raw, u32 bytes, ResourceAccessor* accessor) {
        // Il validatore non alloca né scrive. Nessuno stato del Layout
        // viene modificato finché tutto il sottoinsieme e i limiti sono validi.
        if (mpRootPane || mArenaObjects || mArenaBlocks) return false;
        galaxy360::nlyt::PlainLayout plan;
        if (galaxy360::nlyt::inspect(raw, bytes, plan) != galaxy360::nlyt::Result::Ok) return false;
        void* native = ArenaAlloc(bytes);
        if (!native) return false;
        if (galaxy360::nlyt::normalize(raw, bytes, native, bytes) != galaxy360::nlyt::Result::Ok) return false;
        // I blocchi privati conservano la copia fino al distruttore del
        // Layout. L'originale vede solo i campi in ordine nativo.
        return Build(native, accessor);
    }
#endif
"""+CANCHOR
INCLUDE='#include "Game/Ui/Layout.hpp"'
INCLUDE_ADD=INCLUDE+'\n#if defined(NEBULA_XBOX360)\n#include "Game/Ui/NlytPlain360.hpp"\n#endif'

def sha(s): return hashlib.sha256(s.encode()).hexdigest()
def replace_exact(s,old,new):
    if s.count(old)!=1:raise ValueError("Original NLYT anchor changed")
    return s.replace(old,new,1)
def stage(root,header):
    # Verifica sia la prima applicazione sia l'idempotenza: rimuovere solo
    # aggiunte esatte deve ricreare l'intero sorgente fissato.
    h=(root/H).read_text();c=(root/C).read_text()
    if HADD in h:h=replace_exact(h,HADD,HANCHOR)
    if CADD in c:c=replace_exact(c,CADD,CANCHOR)
    if INCLUDE_ADD in c:c=replace_exact(c,INCLUDE_ADD,INCLUDE)
    if sha(h)!=HASHES[H] or sha(c)!=HASHES[C]:raise ValueError("NLYT original Layout source hash mismatch")
    (root/H).write_text(replace_exact(h,HANCHOR,HADD))
    (root/C).write_text(replace_exact(replace_exact(c,INCLUDE,INCLUDE_ADD),CANCHOR,CADD))
    shutil.copyfile(header,root/"native/petari/include/Game/Ui/NlytPlain360.hpp")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--tree",type=Path,required=True)
    p.add_argument("--header",type=Path,required=True);a=p.parse_args();stage(a.tree,a.header)
