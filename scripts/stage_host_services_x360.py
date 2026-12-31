#!/usr/bin/env python3
"""Stage actual pinned common host services (no game data, no renderer substitute)."""
from pathlib import Path
import argparse
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
def once(text,old,new):
    if text.count(new)==1:return text
    if text.count(old)!=1:raise ValueError("Host native service anchor changed: "+repr(old[:80]))
    return text.replace(old,new,1)

def stage(tree):
    for script,args in (
        ("stage_arena_memory_x360.py",["--host-no-cmake"]),
        ("stage_asset_store_x360.py",["--header-only"]),
        ("stage_save_read_x360.py",[]),
        ("stage_launch_paths_x360.py",[]),
        ("stage_static_module_x360.py",[]),
    ):
        subprocess.run([sys.executable,str(ROOT/"scripts"/script),"--tree",str(tree),*args],check=True)
    file=tree/"native/host/host_main.cpp"
    text=file.read_text()
    text=once(text,'#include <pthread.h>','''#include <pthread.h>
#if defined(__XSDK__)
#include <xsdk/thread.h>
#endif''')
    text=once(text,'''void name_thread(const wchar_t* name) {
#if defined(_WIN32)''','''void name_thread(const wchar_t* name) {
#if defined(__XSDK__)
    // La SDK non espone pthread_setname_np. Registrare il nome diagnostico
    // e il vero hardware thread senza simulare la rinomina del kernel.
    std::fprintf(stderr, "[host-thread] %ls (PPC worker %u)\\n", name,
                 xsdk_thread_hardware_thread());
#elif defined(_WIN32)''')
    text=once(text,'''    const std::time_t fields = _mkgmtime(&local);
#else''','''    const std::time_t fields = _mkgmtime(&local);
#elif defined(__XSDK__)
    // Convertire i campi locali come UTC, esattamente come timegm. Niente
    // dipendenza dalla funzione non POSIX nella libc del target.
    using namespace std::chrono;
    int64_t fields=-1;
    if(localtime_r(&seconds,&local)){
        const year_month_day date{year{local.tm_year+1900},month{unsigned(local.tm_mon+1)},day{unsigned(local.tm_mday)}};
        if(date.ok())fields=duration_cast<std::chrono::seconds>(sys_days(date).time_since_epoch()).count()
            + int64_t(local.tm_hour)*3600 + local.tm_min*60 + local.tm_sec;
    }
#else''')
    file.write_text(text)
    print("GALAXY_NATIVE_HOST_SERVICES_STAGE PASS")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tree",required=True,type=Path)
    a=p.parse_args()
    stage(a.tree.resolve())
