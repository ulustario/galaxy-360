#!/usr/bin/env python3
"""Run native save read fault regression on actual staged public source."""
from pathlib import Path
import argparse
import shutil
import subprocess
import tempfile

ROOT=Path(__file__).resolve().parents[1]
PIN="4f40d958b58e6d96e5063c68abd56e605c601869"

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tree",required=True,type=Path)
    args=parser.parse_args()
    tree=args.tree.resolve(strict=True)
    if subprocess.check_output(["git","-C",str(tree),"rev-parse","HEAD"],text=True).strip()!=PIN:
        raise ValueError("Unexpected Nebula pin")
    src=tree/"runtime/src/save_files.cpp"
    if "const int opened=::open(path.c_str(), O_RDONLY);" not in src.read_text():
        raise ValueError("Native owned-descriptor reader not staged")
    compiler=shutil.which("g++")
    if not compiler or "powerpc" in subprocess.check_output([compiler,"-dumpmachine"],text=True):
        raise ValueError("Need host GNU C++ compiler, not target")
    with tempfile.TemporaryDirectory(prefix="galaxy-native-save-read-") as work:
        d=Path(work); fixture=d/"fixture";fixture.mkdir()
        executable=d/"native_save_read_test"
        subprocess.run([compiler,"-std=c++20","-DNEBULA_XBOX360=1","-UNDEBUG","-Wall","-Wextra","-Werror",
            "-I"+str(tree/"runtime/include"),str(ROOT/"tests/native_save_read_test.cpp"),str(src),
            str(tree/"runtime/src/atomic_file.cpp"),"-Wl,--wrap=open,--wrap=fstat,--wrap=read,--wrap=close",
            "-o",str(executable)],check=True)
        result=subprocess.run([str(executable),str(fixture)],check=True,capture_output=True,text=True,timeout=30)
        print(result.stdout,end="")
        if "GALAXY_NATIVE_SAVE_READ_HOST PASS:" not in result.stdout or list(fixture.iterdir()):
            raise ValueError("Regression marker or owned fixture cleanup failed")

if __name__=="__main__":
    main()
