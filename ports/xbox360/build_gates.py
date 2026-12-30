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
    if not resolved.is_relative_to(ROOT/"ports/xbox360"):
        raise ValueError(f"Gate path outside ports/xbox360: {path}")
    return resolved

def build(gate):
    name=gate["id"]
    target=gate["target"]
    src=contained(gate["source"])
    runner=contained(gate["script"])
    if not src.is_dir() or not (src/"CMakeLists.txt").is_file() or not runner.is_file():
        raise ValueError(f"Missing gate source/runner: {name}")
    work=TEMP/f"galaxy-build-{name}"
    prefix=TEMP/"xsdk-gcc"
    with (LOGS/f"{name}.log").open("w",encoding="utf-8") as log:
        commands=[
            ["cmake","-S",str(src),"-B",str(work),"-G","Ninja",
             f"-DCMAKE_TOOLCHAIN_FILE={TEMP/'xsdk/cmake/xsdk.cmake'}",
             f"-DXSDK_TOOLCHAIN={prefix}",f"-DV4X_ROOT={TEMP/'v4x'}","-DCMAKE_BUILD_TYPE=Release"],
            ["cmake","--build",str(work),"--target",target],
        ]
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
    return {"id":name,"xex":file.name,"script":gate["script"]}

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    LOGS.mkdir(parents=True,exist_ok=True)
    gates=json.loads(MANIFEST.read_text())
    seen=set()
    for gate in gates:
        if set(gate)!={"id","source","target","script"}:
            raise ValueError(f"Malformed gate: {gate}")
        if (not re.fullmatch(r"[a-z0-9][a-z0-9_-]*",gate["id"]) or
            not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_-]*",gate["target"]) or
            gate["id"] in seen):
            raise ValueError(f"Invalid or duplicate gate ID: {gate}")
        seen.add(gate["id"])
    finished=[]
    failed=[]
    for gate in gates:
        try:
            finished.append(build(gate))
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
