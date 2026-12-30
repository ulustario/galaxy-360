#!/usr/bin/env python3
"""Identita' riproducibile del compilatore PPC XSDK per ccache.
Non chiama ccache su sorgenti e non carica asset; scrive solo config e fingerprint.
"""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys

PIN="6fc921789543ca47eb869419dfef9fac35912999"
TRIPLE="powerpc-xsdk-elf"
SCHEMA="galaxy-ppc-cell-preprocessed-v1"
NEBULA_PIN="4f40d958b58e6d96e5063c68abd56e605c601869"

def command(*args):
    return subprocess.check_output([str(a) for a in args],stderr=subprocess.DEVNULL).decode(errors="replace").strip()
def file_digest(path):
    h=hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()
def within(root,p):
    p=p.resolve(strict=True)
    if not p.is_relative_to(root):raise ValueError("Compiler subprocess outside pinned toolchain")
    if not p.is_file():raise ValueError("Missing compiler subprocess")
    return p
def component(root,driver,name):
    resolved=command(driver,"-print-prog-name="+name)
    # GCC puo' rispondere con un basename quando usa execvp/PATH.
    # Accetta solo il programma effettivamente risolto nell'ambiente attuale
    # e dentro il prefisso XSDK; mai as/cc1 host, mai aggiungere PATH qui.
    p=Path(resolved)
    if not p.is_absolute():
        if p.name!=resolved:raise ValueError(f"Ambiguous GCC component {name}")
        found=shutil.which(resolved)
        if not found:raise ValueError(f"GCC component {name} not found")
        p=Path(found)
    return within(root,p)
def os_release():
    release={}
    try:
        for line in Path("/etc/os-release").read_text().splitlines():
            k,sep,v=line.partition("=")
            if sep and k in ("ID","VERSION_ID"):release[k]=v.strip('"')
    except OSError:pass
    return release
def identity(tc,sdk,ccache):
    tc=tc.resolve(strict=True)
    if command("git","-C",sdk,"rev-parse","HEAD")!=PIN:
        raise ValueError("Unexpected XSDK pin")
    gcc=within(tc,tc/"bin"/(TRIPLE+"-gcc"))
    gpp=within(tc,tc/"bin"/(TRIPLE+"-g++"))
    if command(gcc,"-dumpmachine")!=TRIPLE or command(gpp,"-dumpmachine")!=TRIPLE:
        raise ValueError("Unexpected target compiler")
    paths={"gcc":gcc,"g++":gpp,"cc1":component(tc,gcc,"cc1"),
           "cc1plus":component(tc,gpp,"cc1plus"),"as":component(tc,gcc,"as")}
    version=command(ccache,"--version").splitlines()[0]
    if not version.startswith("ccache version 4."):
        raise ValueError("Require validated ccache 4.x policy")
    return {
        "schema":SCHEMA,"sdk_pin":PIN,"source_pin":NEBULA_PIN,"triple":TRIPLE,
        "host_os":os_release(),"host_arch":platform.machine(),
        "gcc_version":command(gcc,"-dumpfullversion","-dumpversion"),
        "gxx_version":command(gpp,"-dumpfullversion","-dumpversion"),
        "ccache_version":version,
        "components":{k:file_digest(p) for k,p in paths.items()},
        "ccache_sha256":file_digest(ccache),
        "gcc_specs_sha256":hashlib.sha256(command(gcc,"-dumpspecs").encode()).hexdigest(),
        "gxx_specs_sha256":hashlib.sha256(command(gpp,"-dumpspecs").encode()).hexdigest()
    }
def safe_path(p):
    p=str(p.resolve())
    if "\n" in p or "\r" in p or ":" in p or "$" in p:raise ValueError("Unsafe path in ccache config")
    return p
def config(cache,temp,identity_file):
    return f"""# Isolato: non leggere config dentro il cache artifact ripristinato.
cache_dir = {safe_path(cache)}
temporary_dir = {safe_path(temp)}
max_size = 384Mi
compiler_check = content
direct_mode = false
compression = true
compression_level = 1
hard_link = false
file_clone = false
hash_dir = true
sloppiness =
remote_storage =
remote_only = false
stats = true
extra_files_to_hash = {safe_path(identity_file)}
"""
def serialize(data):
    return (json.dumps(data,sort_keys=True,separators=(",",":"))+"\n").encode()
def self_test():
    assert serialize({"b":1,"a":"x"})==b'{"a":"x","b":1}\n'
    c=config(Path("/tmp/ccache-data"),Path("/tmp/ccache-temp"),Path("/tmp/id"))
    assert "direct_mode = false" in c and "compiler_check = content" in c
    assert "max_size = 384Mi" in c and "remote_storage =\n" in c
    try:safe_path(Path("/tmp/bad\npath"))
    except ValueError:pass
    else:raise AssertionError("newline accepted")
    print("CCACHE_IDENTITY_SELF_TEST_PASS")
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--toolchain",type=Path)
    p.add_argument("--sdk",type=Path)
    p.add_argument("--ccache",type=Path)
    p.add_argument("--cache-dir",type=Path)
    p.add_argument("--controls-dir",type=Path,help="Directory separata da quella salvata come cache")
    p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test:self_test();return 0
    if not all((a.toolchain,a.sdk,a.cache_dir,a.controls_dir)):p.error("missing toolchain/sdk/cache/controls")
    cp=a.ccache or shutil.which("ccache")
    if not cp:
        print("CCACHE_UNAVAILABLE: ccache not installed",file=sys.stderr);return 2
    cp=Path(cp).resolve(strict=True)
    cache=a.cache_dir.resolve()
    controls=a.controls_dir.resolve()
    if controls==cache or controls.is_relative_to(cache) or cache.is_relative_to(controls):
        p.error("cache and controls must be separate, non-nested directories")
    data=identity(a.toolchain,a.sdk,cp)
    raw=serialize(data)
    digest=hashlib.sha256(raw).hexdigest()
    controls.mkdir(parents=True,exist_ok=True)
    (controls/"tmp").mkdir(exist_ok=True)
    (controls/"identity.json").write_bytes(raw)
    (controls/"ccache.conf").write_text(config(cache,controls/"tmp",controls/"identity.json"),encoding="utf-8")
    print(digest) # only digest, suitable for GITHUB_OUTPUT cache key
    return 0
if __name__=="__main__":
    sys.exit(main())
