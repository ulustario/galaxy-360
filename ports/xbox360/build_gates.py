#!/usr/bin/env python3
"""Build standalone synthetic XEX gates with one pinned toolchain.

New gates append id/source/target/script to gates.json. Each CMake project
uses xsdk_add_xex(target), and runner script accepts -Xex -Archive -Output.
A failed gate does not stop builds/tests of the other independent gates.
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

ROOT=pathlib.Path(__file__).resolve().parents[2]
TEMP=pathlib.Path(os.environ["RUNNER_TEMP"])
MANIFEST=ROOT/"ports/xbox360/gates.json"
OUT=TEMP/"galaxy-gate-xex"
LOGS=TEMP/"galaxy-gate-logs"

def contained(path):
    resolved=(ROOT/path).resolve()
    if not (resolved.is_relative_to(ROOT/"ports/xbox360") or resolved.is_relative_to(ROOT/"tools")):
        raise ValueError(f"Gate path outside ports/xbox360 or tools: {path}")
    return resolved

NEBULA_SHA="4f40d958b58e6d96e5063c68abd56e605c601869"
NEBULA=TEMP/"galaxy-nebula-code"
def prepare_nebula(paths):
    # Partial clone + exact sparse file patterns. Never check out a full
    # upstream tree, assets, media, submodules or cooked game data.
    suffixes={".c",".cc",".cpp",".h",".hh",".hpp",".inl",".rs",".cmake",".hlsli"}
    for item in paths:
        path=pathlib.PurePosixPath(item)
        if (path.is_absolute() or ".." in path.parts or path.parts[0] not in {"native","runtime","crates","tools"} or
            not re.fullmatch(r"[A-Za-z0-9_./-]+",item) or
            (path.suffix not in suffixes and path.name!="CMakeLists.txt" and item!="runtime/include/galaxy/store_version.inc")):
            raise ValueError(f"Nebula dependency not an exact source file: {item}")
    subprocess.run(["git","clone","--filter=blob:none","--no-checkout","--depth=1",
                    "https://github.com/keepvaibin/nebula.git",str(NEBULA)],check=True)
    subprocess.run(["git","-C",str(NEBULA),"fetch","--depth=1","--filter=blob:none","origin",NEBULA_SHA],check=True)
    subprocess.run(["git","-C",str(NEBULA),"config","core.sparseCheckout","true"],check=True)
    subprocess.run(["git","-C",str(NEBULA),"config","core.sparseCheckoutCone","false"],check=True)
    info=NEBULA/".git/info"
    info.mkdir(parents=True,exist_ok=True)
    (info/"sparse-checkout").write_text("".join("/"+p+"\n" for p in sorted(paths)))
    subprocess.run(["git","-C",str(NEBULA),"checkout","--detach",NEBULA_SHA],check=True)
    actual=subprocess.check_output(["git","-C",str(NEBULA),"rev-parse","HEAD"],text=True).strip()
    if actual!=NEBULA_SHA:
        raise ValueError(f"Wrong Nebula revision: {actual}")
    seen={str(p.relative_to(NEBULA)).replace(os.sep,"/") for p in NEBULA.rglob("*")
          if p.is_file() and ".git" not in p.relative_to(NEBULA).parts}
    if seen!=set(paths) or any((NEBULA/p).is_symlink() for p in paths):
        raise ValueError(f"Nebula sparse checkout differs from requested source files: {seen^set(paths)}")
    print("Nebula pinned code-only checkout:",actual,len(seen),"files")
ASSET_STORE_HEADERS={"runtime/include/galaxy/asset_store.h","runtime/include/galaxy/store_version.inc"}
GAME_ALLOCATOR_FILES={"native/petari/src/Game/System/NebulaArena.cpp","native/petari/include/Game/System/NebulaArena.hpp","native/petari/include/Game/System/NebulaList.hpp","native/include/nebula_game_api.h","native/include/nebula_types.h","native/include/nebula_frame_list.h","native/include/nebula_limits.h","runtime/src/render/materials/nebula_limits.hlsli"}

def stage_native_asset_store(log):
    # La fixture usa solo l'header originale; non modificare il checkout pinned
    # condiviso con matematica e materiale. Non applicare le patch generali.
    stage=TEMP/"galaxy-native-asset-store-stage"
    (stage/"runtime/src").mkdir(parents=True,exist_ok=False)
    for rel in ASSET_STORE_HEADERS:
        dest=stage/rel
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(NEBULA/rel,dest)
    subprocess.run([sys.executable,str(ROOT/"scripts/stage_asset_store_x360.py"),
                    "--tree",str(stage),"--repo",str(ROOT),"--header-only"],
                    stdout=log,stderr=subprocess.STDOUT,check=True)
    return stage

def build(gate,nebula_ready):
    name=gate["id"]
    target=gate["target"]
    src=contained(gate["source"])
    runner=contained(gate["script"])
    if not src.is_dir() or not (src/"CMakeLists.txt").is_file() or not runner.is_file():
        raise ValueError(f"Missing gate source/runner: {name}")
    if gate.get("nebula_paths") and not nebula_ready:
        raise ValueError("Pinned Nebula code dependency unavailable")
    work=TEMP/f"galaxy-build-{name}"
    prefix=TEMP/"xsdk-gcc"
    with (LOGS/f"{name}.log").open("w",encoding="utf-8") as log:
        commands=[
            ["cmake","-S",str(src),"-B",str(work),"-G","Ninja",
             f"-DCMAKE_TOOLCHAIN_FILE={TEMP/'xsdk/cmake/xsdk.cmake'}",
             f"-DXSDK_TOOLCHAIN={prefix}",f"-DV4X_ROOT={TEMP/'v4x'}","-DCMAKE_BUILD_TYPE=Release"],
            ["cmake","--build",str(work),"--target",target],
        ]
        if gate.get("stage")=="native-asset-store":
            commands[0].append(f"-DGALAXY_NEBULA_TREE={stage_native_asset_store(log)}")
        elif gate.get("stage")=="game-allocator":
            # The allocator stage owns a private copy of exactly eight files.
            commands[0].append(f"-DGALAXY_NEBULA_TREE={NEBULA}")
        elif gate.get("nebula_paths"):
            commands[0].append(f"-DNEBULA_SOURCE={NEBULA}")
        if gate.get("stage")=="material-render":
            pack=TEMP/"galaxy-material-bundle"
            if not (pack/"galaxy_material_bundle.c").is_file() or not (pack/"material_manifest.json").is_file() or not (pack/"bundle_verified.txt").is_file():
                raise ValueError("Verified native material shader pack unavailable")
            manifest=json.loads((pack/"material_manifest.json").read_text())
            if manifest.get("spirv_only") is not False or len(manifest.get("shaders",[]))!=4 or any(not row.get("xenos_sha256") for row in manifest["shaders"]):
                raise ValueError("Material shader pack not native/complete")
            commands[0].append(f"-DGALAXY_MATERIAL_PACK={pack}")
        if gate.get("stage")=="audio-provider":
            sdl=os.environ.get("GALAXY_SDL3_DIR")
            if not sdl or not (pathlib.Path(sdl)/"SDL3Config.cmake").is_file():
                raise ValueError("Verified pinned target SDL3 unavailable")
            commands[0].append(f"-DSDL3_DIR={sdl}")
        if name in {"petari-math","game-math-util","kcollision"}:
            commands[0] += [f"-DCMAKE_NM={prefix}/bin/powerpc-xsdk-elf-nm",
                            f"-DCMAKE_OBJCOPY={prefix}/bin/powerpc-xsdk-elf-objcopy"]
        for cmd in commands:
            log.write(" ".join(cmd)+"\n")
            log.flush()
            subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True)
    file=work/f"{target}.xex"
    with file.open("rb") as stream:
        if stream.read(4)!=b"XEX2":
            raise ValueError("Invalid XEX2 magic")
    if file.stat().st_size<=4:
        raise ValueError("Empty XEX")
    dest=OUT/name
    dest.mkdir(parents=True,exist_ok=False)
    shutil.copyfile(file,dest/file.name)
    print(f"{name}: XEX2 {file.stat().st_size} bytes")
    return {"id":name,"xex":file.name,"script":gate["script"],"markers":gate.get("markers",[]),
            "apu":gate.get("apu",False),"timeout":gate.get("timeout",120)}

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    LOGS.mkdir(parents=True,exist_ok=True)
    gates=json.loads(MANIFEST.read_text())
    seen=set()
    for gate in gates:
        required={"id","source","target","script"}
        if not required<=set(gate) or set(gate)-required-{"markers","nebula_paths","apu","timeout","stage"}:
            raise ValueError(f"Malformed gate: {gate}")
        if (not re.fullmatch(r"[a-z0-9][a-z0-9_-]*",gate["id"]) or
            not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_-]*",gate["target"]) or
            gate["id"] in seen):
            raise ValueError(f"Invalid or duplicate gate ID: {gate}")
        if not isinstance(gate.get("markers",[]),list) or any(not isinstance(m,str) or not m for m in gate.get("markers",[])):
            raise ValueError("Invalid markers")
        if not isinstance(gate.get("nebula_paths",[]),list):raise ValueError("Invalid Nebula paths")
        if gate.get("stage") not in {None,"native-asset-store","material-render","audio-provider","game-allocator"}:raise ValueError("Unknown gate staging")
        if gate.get("stage")=="native-asset-store" and (gate["id"]!="native-asset-store" or set(gate.get("nebula_paths",[]))!=ASSET_STORE_HEADERS):
            raise ValueError("Native AssetStore stage requires exact pinned headers")
        if gate.get("stage")=="material-render" and gate["id"]!="material-render":
            raise ValueError("Material shader pack is only for material-render gate")
        if gate.get("stage")=="game-allocator" and (gate["id"]!="game-allocator" or set(gate.get("nebula_paths",[]))!=GAME_ALLOCATOR_FILES):
            raise ValueError("Native game allocator requires exact pinned raw sources")
        if gate.get("stage")=="audio-provider" and (gate["id"]!="audio-provider" or gate.get("apu") is not True):
            raise ValueError("Native SDL audio stage requires audio-provider and APU")
        if not isinstance(gate.get("apu",False),bool) or not isinstance(gate.get("timeout",120),int) or not 1<=gate.get("timeout",120)<=480:
            raise ValueError("Invalid guest options")
        seen.add(gate["id"])
    paths={p for gate in gates for p in gate.get("nebula_paths",[])}
    nebula_ready=not paths
    if paths:
        try:
            prepare_nebula(paths);nebula_ready=True
        except (OSError,ValueError,subprocess.CalledProcessError) as error:
            print("Nebula dependency failed:",error,file=sys.stderr)
    finished=[]
    failed=[]
    for gate in gates:
        try:
            finished.append(build(gate,nebula_ready))
        except (OSError,ValueError,subprocess.CalledProcessError) as error:
            name=gate["id"]
            failed.append(name)
            print(f"{name}: FAIL: {error}",file=sys.stderr)
            logfile=LOGS/f"{name}.log"
            if logfile.exists():
                print("\n".join(logfile.read_text(errors="replace").splitlines()[-40:]),file=sys.stderr)
    with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf-8") as output:
        output.write("matrix="+json.dumps({"include":finished},separators=(",",":"))+"\n")
    print("Successful:",[g["id"] for g in finished],"failed:",failed)
    return 1 if failed or not finished else 0
if __name__=="__main__":
    sys.exit(main())
