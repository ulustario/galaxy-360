#!/usr/bin/env python3
"""Corregge il solo overload ambiguo nel sorgente Nebula destinato a GCC PPC."""
from pathlib import Path
import argparse

SOURCE = Path("native/petari/src/Game/AudioLib/AudSystem.cpp")
OLD = "pRemixArchive->getResource(static_cast< u16 >(0))"
NEW = "pRemixArchive->getResource(static_cast< u32 >(0))"


def transform(source: str) -> str:
    # AssetFolder::getResource(const char*) e getResource(u32) sono overload
    # distinti: lo zero u16 non disambigua il puntatore in GCC.
    # u32 seleziona l'indice zero, preservando il comportamento originale.
    if source.count(NEW) == 1 and OLD not in source:
        return source
    if source.count(OLD) != 1 or NEW in source:
        raise ValueError(f"{SOURCE}: anchor upstream cambiato; verificare il sorgente")
    return source.replace(OLD, NEW, 1)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stage", type=Path, required=True,
                   help="Checkout derivato per Xbox 360, non sorgenti upstream")
    p.add_argument("--check", action="store_true", help="Verifica anchor senza scrivere")
    a = p.parse_args()
    path = a.stage / SOURCE
    src = path.read_text(encoding="utf-8")
    out = transform(src)
    if not a.check and out != src:
        path.write_text(out, encoding="utf-8")
    print("GALAXY360_AUDSYSTEM_GCC_OVERLOAD_" + ("CHECK" if a.check else "STAGED"))


if __name__ == "__main__":
    main()
