"""Rimappa solo gli import libm di un oggetto Petari selezionato, mai l'intero link."""
import argparse, subprocess

MATH = frozenset("""trunc floor round sin cos tan atan atan2 asin acos pow
sinf cosf tanf atanf atan2f asinf acosf powf floorf ceilf fmodf lround sincos sincosf""".split())
# Niente long double: ABI e funzioni non presenti nel modulo fissato.
def imports(nm,path):
    out=subprocess.check_output([nm,"-P","-g",path],text=True)
    undef=set(); defined=set()
    for line in out.splitlines():
        p=line.split()
        if len(p)<2:continue
        if p[1] in ("U","w","v"):undef.add(p[0])
        else:defined.add(p[0])
    return undef,defined

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--nm",required=True);p.add_argument("--objcopy",required=True)
    p.add_argument("source");p.add_argument("output")
    a=p.parse_args()
    before,defined=imports(a.nm,a.source)
    if defined & MATH:
        raise SystemExit("Selected Petari object unexpectedly defines standard libm: "+str(defined&MATH))
    # Varianti ABI non supportate, da esaminare anziché inoltrare silenziosamente.
    unsupported={s for s in before if s.startswith("__sincos") or s in {n+"l" for n in MATH}}
    if unsupported:
        raise SystemExit("Unreviewed libm ABI imports: "+str(sorted(unsupported)))
    selected=sorted(before&MATH)
    cmd=[a.objcopy]
    for sym in selected:cmd+=["--redefine-sym",sym+"=galaxy_nebula_"+sym]
    subprocess.check_call(cmd+[a.source,a.output])
    after,defs=imports(a.nm,a.output)
    expected=(before-set(selected))|{"galaxy_nebula_"+s for s in selected}
    if expected!=after or defs!=defined:
        raise SystemExit("Unexpected symbol delta: "+str((after^expected)|(defs^defined)))
    print("GALAXY PETARI MATH IMPORTS:",",".join(selected) or "(none)")
if __name__=="__main__":main()
