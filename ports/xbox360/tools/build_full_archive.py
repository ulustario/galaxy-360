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

HOST_PREFIXES=("runtime/include/","tools/test_driver/")
HOST_EXTRAS={"native/host/host_main.cpp","runtime/src/crash_text_table.inc",
             "runtime/src/texture_object_kinds.inc"} | {
    f"runtime/src/{name}.cpp" for name in ("mod_plugins","luma","mods","texture_categories",
      "dolphin_pack","mod_xml","atomic_file","save_files","crash_report","discord_presence",
      "mii_import","mii_formats","pointer_control")}

def select(metadata, native_host=False):
    prefixes=PREFIXES+(HOST_PREFIXES if native_host else ())
    extras=EXTRAS | (HOST_EXTRAS if native_host else set())
    selected = set()
    for line in metadata.splitlines():
        details, name = line.split("\t", 1)
        mode, kind, _ = details.split()
        if name.startswith(prefixes) or name in extras:
            if (kind != "blob" or mode not in {"100644", "100755"}
                or pathlib.PurePosixPath(name).suffix not in {".c", ".cpp", ".h", ".hpp", ".inc", ".hlsli"}
                or not re.fullmatch(r"[A-Za-z0-9_./-]+", name)
                or ".." in pathlib.PurePosixPath(name).parts):
                raise ValueError(f"Unexpected non-source entry: {name}")
            selected.add(name)
    if len(selected) != (3442 if native_host else 3254) or not extras <= selected:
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
    parser.add_argument("--native-host", action="store_true", help="Also build actual common host missing-data gate")
    a = parser.parse_args()
    work = a.work.resolve()
    work.mkdir(parents=True, exist_ok=False)
    source = work / "source"
    build = work / "build"
    run("git", "clone", "--filter=blob:none", "--no-checkout", "--depth=1",
        "https://github.com/keepvaibin/nebula.git", source)
    run("git", "-C", source, "fetch", "--depth=1", "--filter=blob:none", "origin", PIN)
    prefixes=PREFIXES+(HOST_PREFIXES if a.native_host else ())
    extras=EXTRAS | (HOST_EXTRAS if a.native_host else set())
    selected = select(output("git", "-C", source, "ls-tree", "-r", PIN,
        *[p.rstrip("/") for p in prefixes], *sorted(extras)),a.native_host)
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
    if a.native_host:
        run(sys.executable, ROOT/"scripts/stage_host_services_x360.py", "--tree", source)
    run("cmake", "-S", ROOT/"ports/xbox360/game_archive", "-B", build, "-G", "Ninja",
        f"-DGALAXY_NEBULA_TREE={source}", "-DGALAXY_GAME_GROUP=all", f"-DV4X_ROOT={a.v4x.resolve()}",
        f"-DCMAKE_TOOLCHAIN_FILE={a.xsdk.resolve()/'cmake/xsdk.cmake'}",
        f"-DXSDK_TOOLCHAIN={a.toolchain.resolve()}", "-DCMAKE_BUILD_TYPE=Release",
        f"-DCMAKE_NM={a.toolchain.resolve()}/bin/powerpc-xsdk-elf-nm",
        f"-DCMAKE_OBJCOPY={a.toolchain.resolve()}/bin/powerpc-xsdk-elf-objcopy",
        f"-DGALAXY_NATIVE_HOST_GATE={'ON' if a.native_host else 'OFF'}")
    run("cmake", "--build", build, "--target", "galaxy_raw_game", "--parallel", "4", "--", "-k", "0")
    archive = build/"libgalaxy_raw_game.a"
    toolbin = a.toolchain.resolve()/"bin"
    members = output(toolbin/"powerpc-xsdk-elf-ar", "t", archive).splitlines()
    inventory = json.loads((build/"game_inventory.json").read_text())
    expected = sorted(pathlib.PurePosixPath(p).name+".o" for p in inventory["selected"])
    if inventory["pin"] != PIN or inventory["selected_group"] != "all" or len(members) != 1600 or sorted(members) != sorted(expected + ["nebula_libc.c.o","native_math.c.o","native_libm.c.o","sincos_private.cpp.o"]):
        raise ValueError("Archive members don't match original Game inventory plus four providers")
    arch = output(toolbin/"powerpc-xsdk-elf-objdump", "-f", archive)
    architectures = re.findall(r"^architecture:\s*([^,]+),", arch, re.M)
    if len(architectures) != 1600 or not all(p.startswith("powerpc") for p in architectures):
        raise ValueError(f"Non-PowerPC archive members: {architectures}")
    print(f"GALAXY_FULL_GAME_PPC_COMPILE PASS: 1596 original Game + 4 provider members, PowerPC, {archive.stat().st_size} bytes", flush=True)

    finished = []
    failed = []
    gate_specs = [
        ("full-game-attach", "galaxy_full_game_attach_test", "GALAXY_FULL_GAME_ATTACH_PPC PASS"),
        ("real-frame-site", "galaxy_real_frame_site_test", "GALAXY_REAL_FRAME_SITE PASS"),
    ]
    if a.native_host:
        gate_specs.append(("native-host-missing-data","galaxy_native_host_missing_data_test","GALAXY_NATIVE_HOST_MISSING_DATA PASS"))
    for gate, target, marker in gate_specs:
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
