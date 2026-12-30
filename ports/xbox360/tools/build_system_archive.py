#!/usr/bin/env python3
"""Compile-only pinned System group, independently from guest fixtures."""
import argparse
import pathlib
import re
import subprocess
import sys
import json

ROOT = pathlib.Path(__file__).resolve().parents[3]
PIN = "4f40d958b58e6d96e5063c68abd56e605c601869"
PREFIXES = ("native/petari/src/Game/System/", "native/petari/include/",
            "native/include/", "native/math/include/")
EXTRAS = {"native/math/src/nebula_libc.c", "native/math/src/nebula_libm.c",
          "runtime/src/render/materials/nebula_limits.hlsli"}

def run(*args, **kw):
    return subprocess.run([str(a) for a in args], check=True, **kw)

def output(*args):
    return run(*args, capture_output=True, text=True).stdout

def select(metadata):
    selected = set()
    for line in metadata.splitlines():
        details, name = line.split("\t", 1)
        mode, kind, _ = details.split()
        if name.startswith(PREFIXES) or name in EXTRAS:
            if (kind != "blob" or mode not in {"100644", "100755"}
                or pathlib.PurePosixPath(name).suffix not in {".c", ".cpp", ".h", ".hpp", ".inc", ".hlsli"}
                or not re.fullmatch(r"[A-Za-z0-9_./-]+", name)
                or ".." in pathlib.PurePosixPath(name).parts):
                raise ValueError(f"Unexpected non-source entry: {name}")
            selected.add(name)
    if len(selected) != 1743 or not EXTRAS <= selected:
        raise ValueError(f"Pinned System87 sparse tree inventory changed: {len(selected)}")
    if sum(p.startswith(PREFIXES[0]) and p.endswith((".c",".cpp")) for p in selected) != 87:
        raise ValueError("Pinned System source count changed")
    return selected

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--work", type=pathlib.Path, required=True)
    parser.add_argument("--xsdk", type=pathlib.Path, required=True)
    parser.add_argument("--toolchain", type=pathlib.Path, required=True)
    a = parser.parse_args()
    work = a.work.resolve()
    work.mkdir(parents=True, exist_ok=False)
    source = work / "source"
    build = work / "build"
    run("git", "clone", "--filter=blob:none", "--no-checkout", "--depth=1",
        "https://github.com/keepvaibin/nebula.git", source)
    run("git", "-C", source, "fetch", "--depth=1", "--filter=blob:none", "origin", PIN)
    selected = select(output("git", "-C", source, "ls-tree", "-r", PIN,
        *[p.rstrip("/") for p in PREFIXES], *sorted(EXTRAS)))
    run("git", "-C", source, "config", "core.sparseCheckout", "true")
    run("git", "-C", source, "config", "core.sparseCheckoutCone", "false")
    (source / ".git/info/sparse-checkout").write_text("".join("/"+p+"\n" for p in sorted(selected)))
    run("git", "-C", source, "checkout", "--detach", PIN)
    if output("git", "-C", source, "rev-parse", "HEAD").strip() != PIN:
        raise ValueError("Unexpected source revision")
    actual = {p.relative_to(source).as_posix() for p in source.rglob("*")
              if p.is_file() and ".git" not in p.relative_to(source).parts}
    if actual != selected or any((source / p).is_symlink() for p in selected):
        raise ValueError(f"Sparse code checkout differs: {actual ^ selected}")
    print(f"GALAXY_SYSTEM_SPARSE PASS: {len(actual)} exact pinned code-only files", flush=True)
    # Host CRT test before private target stage; no host result is PPC evidence.
    run(sys.executable, ROOT/"scripts/test_game_crt_isolation.py", "--tree", source)
    run(sys.executable, ROOT/"scripts/stage_arena_memory_x360.py", "--tree", source, "--arena-only")
    tunable = source/"native/petari/include/Game/Util/Tunable.hpp"
    run(sys.executable, ROOT/"ports/xbox360/native_tunable/stage_tunable.py", tunable, tunable)
    run("cmake", "-S", ROOT/"ports/xbox360/game_archive", "-B", build, "-G", "Ninja",
        f"-DGALAXY_NEBULA_TREE={source}", "-DGALAXY_GAME_GROUP=System",
        f"-DCMAKE_TOOLCHAIN_FILE={a.xsdk.resolve()/'cmake/xsdk.cmake'}",
        f"-DXSDK_TOOLCHAIN={a.toolchain.resolve()}", "-DCMAKE_BUILD_TYPE=Release")
    run("cmake", "--build", build, "--target", "galaxy_raw_game", "--parallel", "4")
    archive = build/"libgalaxy_raw_game.a"
    toolbin = a.toolchain.resolve()/"bin"
    members = output(toolbin/"powerpc-xsdk-elf-ar", "t", archive).splitlines()
    inventory = json.loads((build/"game_inventory.json").read_text())
    expected = sorted(pathlib.PurePosixPath(p).name+".o" for p in inventory["selected"])
    if inventory["pin"] != PIN or inventory["selected_group"] != "System" or len(members) != 87 or sorted(members) != expected:
        raise ValueError("Archive members don't match original System inventory")
    arch = output(toolbin/"powerpc-xsdk-elf-objdump", "-f", archive)
    architectures = re.findall(r"^architecture:\s*([^,]+),", arch, re.M)
    if len(architectures) != 87 or not all(p.startswith("powerpc") for p in architectures):
        raise ValueError(f"Non-PowerPC archive members: {architectures}")
    print(f"GALAXY_GAME_SYSTEM_PPC_COMPILE PASS: 87 original archive members, PowerPC, {archive.stat().st_size} bytes; not linked or run", flush=True)

if __name__ == "__main__":
    main()
