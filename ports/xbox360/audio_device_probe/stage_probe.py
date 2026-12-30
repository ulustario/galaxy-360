#!/usr/bin/env python3
"""Stage solo l'ABI AudioDevice e il fallback NullAudioDevice reale di Nebula.
Il probe target non ha bisogno del mixer del gioco, ma non usa fallback fake.
"""
import argparse
from pathlib import Path
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"io"))
from stage_audio_lifecycle import transform

PIN="4f40d958b58e6d96e5063c68abd56e605c601869"

def sources(root):
    sha=subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()
    if sha!=PIN:raise RuntimeError("Unexpected Nebula pin")
    header=transform("runtime/include/galaxy/audio_device.h",
        (root/"runtime/include/galaxy/audio_device.h").read_text(encoding="utf-8"))
    native=transform("runtime/src/native_audio.cpp",
        (root/"runtime/src/native_audio.cpp").read_text(encoding="utf-8"))
    a="// A test's devices, one after another"
    b="struct NativeGameAudio::State {"
    if native.count(a)!=1 or native.count(b)!=1:raise RuntimeError("NullAudioDevice source changed")
    fragment=native[native.index(a):native.index(b)]
    if fragment.count("std::unique_ptr<AudioDevice> open_null_audio_device(")!=1:
        raise RuntimeError("NullAudioDevice factory changed")
    source="""// From pinned Nebula native_audio.cpp after target lifecycle staging.
// Actual null fallback, no duplicated mock or game mixer needed for this gate.
#include "galaxy/audio_device.h"
#include "galaxy/run_options.h"
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <iostream>
#include <sstream>
#include <thread>
#include <vector>
namespace galaxy::host {
namespace {
"""+fragment+"\n} // namespace galaxy::host\n"
    return header,source

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--out",type=Path)
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    header,source=sources(args.source)
    if not args.check:
        if not args.out:p.error("--out required")
        d=args.out/"include/galaxy";d.mkdir(parents=True,exist_ok=True)
        (d/"audio_device.h").write_text(header,encoding="utf-8")
        (args.out/"native_null_audio.cpp").write_text(source,encoding="utf-8")
    print("GALAXY360_AUDIO_TARGET_STAGING_PASS")

if __name__=="__main__":
    main()
