#!/usr/bin/env python3
"""Preserva i record SoundRing da 64 byte sul target PowerPC32."""
from pathlib import Path
import argparse

SOURCE = Path("native/petari/include/Game/Sound/SoundCommand.hpp")
OLD = "alignas(void*) u8 mBytes[cPayloadBytes];"
NEW = "alignas(8) u8 mBytes[cPayloadBytes];"
SIZE = 'static_assert(sizeof(SoundCommand) == 64, "a command is one cache line");'
OFFSET = 'static_assert(__builtin_offsetof(SoundCommand, mBytes) == 16, "command payload offset");'
CHUNK = 'static_assert(sizeof(Chunk) == 64 * (cChunkCommands + 1), "the link on its own line, each command on one line");'


def transform(source: str) -> str:
    # LP64: 8 byte campi + 8 byte puntatore + 48 byte payload = 64.
    # PPC32: puntatore 4 byte; allineare payload a 8 conserva offset 16,
    # capacità 48 e stride 64. Chunk resta allineato e allocato a 64.
    if source.count(SIZE) != 1 or source.count(CHUNK) != 1:
        raise ValueError(f"{SOURCE}: layout upstream cambiato")
    if source.count(NEW) == 1 and source.count(OFFSET) == 1 and OLD not in source:
        return source
    if source.count(OLD) != 1 or NEW in source or OFFSET in source:
        raise ValueError(f"{SOURCE}: anchor upstream cambiato")
    return source.replace(OLD, NEW, 1).replace(SIZE, SIZE + "\n" + OFFSET, 1)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stage", type=Path, required=True,
                   help="Checkout derivato per Xbox 360, non sorgenti upstream")
    p.add_argument("--check", action="store_true", help="Verifica anchor senza scrivere")
    a = p.parse_args()
    path = a.stage / SOURCE
    source = path.read_text(encoding="utf-8")
    out = transform(source)
    if not a.check and out != source:
        path.write_text(out, encoding="utf-8")
    print("GALAXY360_SOUND_COMMAND_LAYOUT_" + ("CHECK" if a.check else "STAGED"))


if __name__ == "__main__":
    main()
