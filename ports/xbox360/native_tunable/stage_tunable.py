"""Staging del solo attributo di allineamento ELF (sorgente Nebula fissato)."""
import argparse
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("upstream",type=Path);p.add_argument("output",type=Path)
args=p.parse_args()
raw=args.upstream.read_bytes()
old=b'#define NEBULA_TUNABLE_SECTION __attribute__((section("nebtun")))'
new=b'#define NEBULA_TUNABLE_SECTION __attribute__((section("nebtun"), aligned(alignof(::nebula::Tunable))))'
if raw.count(old)!=1:
    raise SystemExit("Tunable ELF alignment anchor changed")
args.output.parent.mkdir(parents=True,exist_ok=True)
args.output.write_bytes(raw.replace(old,new,1))
