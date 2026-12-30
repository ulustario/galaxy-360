#!/usr/bin/env python3
"""Compile the complete pinned game archive once, then two data-free XEX gates."""
import argparse
import pathlib
import re
import subprocess
import sys
import json
import os
import shutil
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parents[3]
PIN = "4f40d958b58e6d96e5063c68abd56e605c601869"
PREFIXES = ("native/petari/src/Game/", "native/petari/include/",
            "native/include/", "native/math/include/")
EXTRAS = {"native/math/src/nebula_libc.c", "native/math/src/nebula_libm.c", "native/math/src/nebula_math.c",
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
    if len(selected) != 3254 or not EXTRAS <= selected:
        raise ValueError(f"Pinned Game1596 sparse tree inventory changed: {len(selected)}")
    if sum(p.startswith(PREFIXES[0]) and p.endswith((".c",".cpp")) for p in selected) != 1596:
        raise ValueError("Pinned Game source count changed")
    return selected

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--work", type=pathlib.Path, required=True)
    parser.add_argument("--xsdk", type=pathlib.Path, required=True)
    parser.add_argument("--toolchain", type=pathlib.Path, required=True)
    parser.add_argument("--v4x", type=pathlib.Path, required=True)
    parser.add_argument("--output", type=pathlib.Path, required=True)
    parser.add_argument("--compiler-launcher", default="", help="Optional verified local C/C++ cache launcher; empty means direct compiler")
    a = parser.parse_args()
    if a.compiler_launcher:
        launcher=pathlib.Path(a.compiler_launcher)
        if not launcher.is_absolute() or not launcher.is_file() or not os.access(launcher,os.X_OK):
            raise ValueError('Compiler launcher not a verified executable path')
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
    print(f"GALAXY_FULL_SPARSE PASS: {len(actual)} exact pinned code-only files", flush=True)
    # Host CRT test before private target stage; no host result is PPC evidence.
    run(sys.executable, ROOT/"scripts/test_game_crt_isolation.py", "--tree", source)
    run(sys.executable, ROOT/"scripts/stage_arena_memory_x360.py", "--tree", source, "--arena-only")
    tunable = source/"native/petari/include/Game/Util/Tunable.hpp"
    run(sys.executable, ROOT/"ports/xbox360/native_tunable/stage_tunable.py", tunable, tunable)
    run(sys.executable, ROOT/"scripts/stage_sound_command_x360.py", "--stage", source)
    run(sys.executable, ROOT/"scripts/stage_game_audio_gcc_x360.py", "--stage", source)
    run(sys.executable, ROOT/"scripts/stage_game_gcc_x360.py", "--tree", source)
    run("cmake", "-S", ROOT/"ports/xbox360/game_archive", "-B", build, "-G", "Ninja",
        f"-DGALAXY_NEBULA_TREE={source}", "-DGALAXY_GAME_GROUP=all", f"-DV4X_ROOT={a.v4x.resolve()}",
        f"-DCMAKE_TOOLCHAIN_FILE={a.xsdk.resolve()/'cmake/xsdk.cmake'}",
        f"-DCMAKE_C_COMPILER_LAUNCHER={a.compiler_launcher}",
        f"-DCMAKE_CXX_COMPILER_LAUNCHER={a.compiler_launcher}",
        f"-DXSDK_TOOLCHAIN={a.toolchain.resolve()}", "-DCMAKE_BUILD_TYPE=Release",
        f"-DCMAKE_NM={a.toolchain.resolve()}/bin/powerpc-xsdk-elf-nm",
        f"-DCMAKE_OBJCOPY={a.toolchain.resolve()}/bin/powerpc-xsdk-elf-objcopy")
    run("cmake", "--build", build, "--target", "galaxy_raw_game", "--parallel", "4", "--", "-k", "0")
    archive = build/"libgalaxy_raw_game.a"
    toolbin = a.toolchain.resolve()/"bin"
    members = output(toolbin/"powerpc-xsdk-elf-ar", "t", archive).splitlines()
    inventory = json.loads((build/"game_inventory.json").read_text())
    # CMake Generic xsdk emette .obj (non .o). Non normalizzare o
    # scartare i duplicati: Material.cpp.obj compare due volte nel pin.
    (build/"game_archive_members.txt").write_text("\n".join(members)+"\n")
    expected = Counter(pathlib.PurePosixPath(p).name+".obj" for p in inventory["selected"])
    expected.update(["nebula_libc.c.obj","native_math.c.obj","native_libm.c.obj","sincos_private.cpp.obj"])
    actual = Counter(members)
    if (inventory["pin"] != PIN or inventory["selected_group"] != "all"
        or inventory["selected_count"] != 1596 or len(inventory["selected"]) != 1596
        or len(members) != 1600 or actual != expected):
        raise ValueError(f"Archive members don't match pinned Game + four providers: "
                         f"count={len(members)} missing={dict(expected-actual)} extra={dict(actual-expected)}")
    arch = output(toolbin/"powerpc-xsdk-elf-objdump", "-f", archive)
    (build/"game_archive_abi.txt").write_text(arch)
    architectures = re.findall(r"^architecture:\s*([^,]+),", arch, re.M)
    if len(architectures) != 1600 or not all(p.startswith("powerpc") for p in architectures):
        raise ValueError(f"Non-PowerPC archive members: {architectures}")
    # Reuse the production isolation check: each raw member is relocatable
    # ELF32 big-endian EM_PPC, non-LTO; not just a plausible basename.
    sys.path.insert(0,str(ROOT/"scripts"))
    from isolate_game_allocator import elf_members
    if elf_members(archive) != 1600:
        raise ValueError("PPC32 big-endian ELF member count differs")
    print(f"GALAXY_FULL_GAME_PPC_COMPILE PASS: 1596 original Game + 4 provider members, PowerPC, {archive.stat().st_size} bytes", flush=True)
    # Cache only successful compilation objects after exact member/ELF audit.
    # A later executable link may fail independently; it still fails the job.
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
        out.write("archive_verified=true\n")

    finished = []
    failed = []
    for gate, target, marker in (
        ("full-game-attach", "galaxy_full_game_attach_test", "GALAXY_FULL_GAME_ATTACH_PPC PASS"),
        ("real-frame-site", "galaxy_real_frame_site_test", "GALAXY_REAL_FRAME_SITE PASS"),
    ):
        try:
            run("cmake", "--build", build, "--target", target, "--parallel", "4")
            xex = build/(target+".xex")
            with xex.open("rb") as stream:
                if stream.read(4) != b"XEX2" or xex.stat().st_size <= 4:
                    raise ValueError(f"{target}: missing XEX2")
            dest = a.output/gate
            dest.mkdir(parents=True, exist_ok=False)
            shutil.copyfile(xex, dest/xex.name)
            finished.append(dict(id=gate, xex=xex.name, script="ports/xbox360/test_guest_cpu.ps1",
                markers=[marker], apu=False, timeout=180))
            print(f"{gate}: valid XEX2 {xex.stat().st_size} bytes", flush=True)
        except (OSError,ValueError,subprocess.CalledProcessError) as error:
            failed.append(gate)
            print(f"{gate} failed: {error}", file=sys.stderr)
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
        out.write("matrix="+json.dumps({"include":finished},separators=(",",":"))+"\n")
    return 1 if failed else 0

if __name__ == "__main__":
    sys.exit(main())
