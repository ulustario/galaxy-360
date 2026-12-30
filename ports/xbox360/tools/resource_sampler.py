#!/usr/bin/env python3
"""Campionatore Linux opt-in: log Actions live + TSV, senza ps/cmdline.
Uso: python3 resource_sampler.py --tsv "$RUNNER_TEMP/build-resources.tsv" -- cmake --build out -j4
Il comando mantiene stdout/stderr e codice di uscita. Default 12 secondi.
"""
import argparse
import csv
from datetime import datetime, timezone
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

PROC=Path("/proc")
CGROOT=Path("/sys/fs/cgroup")
MIB=1024**2
PHYSICAL=re.compile(r"^(?:sd|vd|xvd|hd)[a-z]+$|^nvme[0-9]+n[0-9]+$|^mmcblk[0-9]+$")
COLUMNS=(
    "utc","elapsed_s","cpu_busy_pct","cpu_iowait_pct","host_cpu_count","affinity_cpu_count",
    "cgroup_cpu_cores","cgroup_quota_cores","mem_total_mib","mem_available_mib",
    "cgroup_mem_mib","cgroup_mem_limit_mib","group_rss_mib","group_processes",
    "disk_read_mib_s","disk_write_mib_s","cgroup_read_mib_s","cgroup_write_mib_s",
    "load1","load5","load15","work_free_mib","shm_free_mib","sample_ms")
def read(path):
    try:return path.read_text(encoding="ascii",errors="replace")
    except OSError:return ""
def number(value):
    try:return int(value.strip())
    except (ValueError,TypeError):return None
def cpu_fields(text):
    rows=text.splitlines()
    if not rows:return None
    cols=rows[0].split()
    if len(cols)<6 or cols[0]!="cpu":return None
    try:
        # guest/guest_nice sono gia' compresi in user/nice.
        ticks=list(map(int,cols[1:9]))
        return sum(ticks),ticks[3],ticks[4]
    except (ValueError,IndexError):return None
def cpu_percent(a,b):
    if not a or not b:return None,None
    d=tuple(y-x for x,y in zip(a,b))
    if d[0]<=0 or min(d)<0:return None,None
    return max(0.0,(d[0]-d[1]-d[2])*100/d[0]),d[2]*100/d[0]
def mem_fields(text):
    result={}
    for line in text.splitlines():
        p=line.split()
        if len(p)>=2 and p[0].endswith(":"):
            v=number(p[1])
            if v is not None:result[p[0][:-1]]=v*1024 # meminfo in kB
    return result
def block_fields(text):
    result={}
    for line in text.splitlines():
        p=line.split()
        if len(p)<10 or not PHYSICAL.fullmatch(p[2]):continue
        try:result[p[2]]=(int(p[5])*512,int(p[9])*512)
        except ValueError:pass
    return result
def cgroup_v2():
    # Mount namespace puo' esporre la cgroup direttamente alla root.
    for line in read(PROC/"self"/"cgroup").splitlines():
        parts=line.split(":",2)
        if len(parts)==3 and parts[0]=="0" and not parts[1]:
            rel=parts[2].lstrip("/")
            path=CGROOT/rel
            if (path/"cpu.stat").is_file():return path
    if (CGROOT/"cpu.stat").is_file():return CGROOT
    return None
def cg_cpu(text):
    for line in text.splitlines():
        p=line.split()
        if len(p)==2 and p[0]=="usage_usec":return number(p[1])
    return None
def cg_quota(text):
    p=text.split()
    if len(p)!=2:return None
    q,t=number(p[0]),number(p[1])
    return q/t if q is not None and t and q>0 else None
def cg_io(text):
    result={}
    for line in text.splitlines():
        p=line.split()
        if not p:continue
        d={}
        for kv in p[1:]:
            k,sep,v=kv.partition("=")
            if sep:d[k]=number(v)
        if d.get("rbytes") is not None and d.get("wbytes") is not None:
            result[p[0]]=(d["rbytes"],d["wbytes"])
    return result
def rates(a,b,seconds):
    if not a or not b or seconds<=0:return None,None
    common=a.keys()&b.keys()
    vals=[(b[k][0]-a[k][0],b[k][1]-a[k][1]) for k in common
          if b[k][0]>=a[k][0] and b[k][1]>=a[k][1]]
    if not vals:return None,None
    return tuple(sum(v[i] for v in vals)/MIB/seconds for i in (0,1))
def parse_pid_stat(text):
    # Dopo l'ultimo ')' iniziano campo 3 (state), poi PPID, PGRP...
    # Il nome tra parentesi non viene conservato né emesso.
    tail=text.rpartition(") ")[2].split()
    try:return int(tail[2]),max(0,int(tail[21])) # PGRP e RSS in pagine
    except (IndexError,ValueError):return None
def group_rss(pgid):
    rss=0;count=0
    try:
        for path in PROC.iterdir():
            if not path.name.isdigit():continue
            val=parse_pid_stat(read(path/"stat"))
            if val and val[0]==pgid:
                rss+=val[1];count+=1
    except OSError:return None,None
    return rss*os.sysconf("SC_PAGE_SIZE"),count
def free_bytes(path):
    try:
        stat=os.statvfs(path)
        return stat.f_bavail*stat.f_frsize
    except OSError:return None
def mib(n):return n/MIB if n is not None else None
def affinity():
    try:return len(os.sched_getaffinity(0))
    except (AttributeError,OSError):return os.cpu_count()
def collect(pgid,cgroup,work):
    start=time.monotonic()
    cpu=read(PROC/"stat")
    mem=mem_fields(read(PROC/"meminfo"))
    disk=block_fields(read(PROC/"diskstats"))
    rss,count=group_rss(pgid)
    try:loads=os.getloadavg()
    except OSError:loads=(None,None,None)
    cg_usage=cg_cpu(read(cgroup/"cpu.stat")) if cgroup else None
    cg_max=cg_quota(read(cgroup/"cpu.max")) if cgroup else None
    cg_mem=number(read(cgroup/"memory.current")) if cgroup else None
    cg_lim=number(read(cgroup/"memory.max")) if cgroup else None
    cg_disk=cg_io(read(cgroup/"io.stat")) if cgroup else {}
    row={
        "time":start,"cpu":cpu_fields(cpu),"cg_cpu":cg_usage,"disk":disk,"cg_disk":cg_disk,
        "utc":datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "host_cpu_count":sum(1 for line in cpu.splitlines() if re.match(r"^cpu[0-9]+\s",line)) or None,
        "affinity_cpu_count":affinity(),"cgroup_quota_cores":cg_max,
        "mem_total_mib":mib(mem.get("MemTotal")),"mem_available_mib":mib(mem.get("MemAvailable")),
        "cgroup_mem_mib":mib(cg_mem),"cgroup_mem_limit_mib":mib(cg_lim),
        "group_rss_mib":mib(rss),"group_processes":count,
        "load1":loads[0],"load5":loads[1],"load15":loads[2],
        "work_free_mib":mib(free_bytes(work)),"shm_free_mib":mib(free_bytes("/dev/shm"))
    }
    row["sample_ms"]=(time.monotonic()-start)*1000
    return row
def diff(now,prev,start):
    now["elapsed_s"]=max(0.0,now["time"]-start)
    now["cpu_busy_pct"],now["cpu_iowait_pct"]=cpu_percent(prev["cpu"],now["cpu"]) if prev else (None,None)
    seconds=now["time"]-prev["time"] if prev else 0.0
    now["cgroup_cpu_cores"]=None
    if prev and seconds>0 and now["cg_cpu"] is not None and prev["cg_cpu"] is not None and now["cg_cpu"]>=prev["cg_cpu"]:
        now["cgroup_cpu_cores"]=(now["cg_cpu"]-prev["cg_cpu"])/1e6/seconds
    now["disk_read_mib_s"],now["disk_write_mib_s"]=rates(prev["disk"],now["disk"],seconds) if prev else (None,None)
    now["cgroup_read_mib_s"],now["cgroup_write_mib_s"]=rates(prev["cg_disk"],now["cg_disk"],seconds) if prev else (None,None)
    return now
def fmt(v):
    if v is None:return "NA"
    if isinstance(v,float):return f"{v:.2f}"
    return str(v)
def emit(row,writer,handle):
    keys=[
        ("elapsed_s","elapsed_s"),("cpu_busy_pct","CPU%"),("cpu_iowait_pct","iowait%"),
        ("host_cpu_count","CPU_n"),("affinity_cpu_count","CPU_affinity"),
        ("cgroup_cpu_cores","CG_cpu_cores"),("cgroup_quota_cores","CG_quota_cores"),
        ("mem_total_mib","RAM_total_MiB"),("mem_available_mib","RAM_avail_MiB"),("cgroup_mem_mib","CG_RAM_MiB"),
        ("cgroup_mem_limit_mib","CG_limit_MiB"),("group_rss_mib","build_RSS_MiB"),
        ("group_processes","build_procs"),("disk_read_mib_s","disk_R_MiB/s"),
        ("disk_write_mib_s","disk_W_MiB/s"),("cgroup_read_mib_s","CG_R_MiB/s"),
        ("cgroup_write_mib_s","CG_W_MiB/s"),("load1","load1"),("work_free_mib","work_free_MiB"),
        ("shm_free_mib","shm_free_MiB"),("sample_ms","sample_ms")]
    print("RESOURCE",row["utc"]," ".join(f"{label}={fmt(row.get(key))}" for key,label in keys),
          file=sys.stderr,flush=True)
    if writer:
        writer.writerow([fmt(row.get(c)) for c in COLUMNS]);handle.flush()
def self_test():
    assert cpu_fields("cpu 10 2 3 20 4 0 1 0 7 9\n")== (40,20,4)
    assert cpu_percent((100,40,5),(200,60,15))==(70.0,10.0)
    assert mem_fields("MemTotal: 1024 kB\nMemAvailable: 512 kB\n")["MemAvailable"]==512*1024
    stats="8 0 sda 1 0 4 0 2 0 8 0\n8 1 sda1 1 0 4 0 2 0 8 0\n"
    assert block_fields(stats)=={"sda":(2048,4096)}
    assert rates({"sda":(0,0)},{"sda":(MIB,2*MIB)},2)==(0.5,1.0)
    tail=["S","1","42"]+["0"]*18+["123"]
    assert parse_pid_stat("7 (name ) with ) characters) "+" ".join(tail))==(42,123)
    assert cg_cpu("usage_usec 100\n")==100 and cg_quota("200000 100000")==2.0
    assert cg_io("8:0 rbytes=1 wbytes=2 rios=0\n")=={"8:0":(1,2)}
    print("RESOURCE_SAMPLER_SELF_TEST_PASS")
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--interval",type=float,default=12.0)
    parser.add_argument("--tsv",help="file TSV opzionale; '-' usa stdout")
    parser.add_argument("--workspace",default=".")
    parser.add_argument("--self-test",action="store_true")
    parser.add_argument("command",nargs=argparse.REMAINDER)
    args=parser.parse_args()
    if args.self_test:self_test();return 0
    command=args.command
    if command and command[0]=="--":command=command[1:]
    if not command or not 1<=args.interval<=60:parser.error("comando necessario, interval da 1 a 60 secondi")
    handle=None;writer=None
    if args.tsv:
        try:
            handle=sys.stdout if args.tsv=="-" else open(args.tsv,"w",encoding="utf-8",newline="")
            writer=csv.writer(handle,delimiter="\t",lineterminator="\n")
            writer.writerow(COLUMNS);handle.flush()
        except OSError:
            print("RESOURCE warning: TSV unavailable; continuing with live log",file=sys.stderr,flush=True)
            handle=writer=None
    start=time.monotonic()
    cgroup=cgroup_v2()
    try:child=subprocess.Popen(command,start_new_session=True)
    except OSError as e:
        print("RESOURCE unable to start build:",type(e).__name__,file=sys.stderr)
        if handle is not None and handle is not sys.stdout:handle.close()
        return 127
    received=0;cancel_at=None
    def forward(sig,_):
        nonlocal received,cancel_at
        if not received:received=sig;cancel_at=time.monotonic()
        else:sig=signal.SIGKILL  # secondo segnale: stop immediato del solo gruppo build
        try:os.killpg(child.pid,sig)
        except ProcessLookupError:pass
    old={sig:signal.signal(sig,forward) for sig in (signal.SIGINT,signal.SIGTERM)}
    prev=None;peak=0.0;overhead=0.0;samples=0
    try:
        while True:
            row=diff(collect(child.pid,cgroup,args.workspace),prev,start)
            peak=max(peak,row["group_rss_mib"] or 0.0)
            overhead+=row["sample_ms"];samples+=1
            try:emit(row,writer,handle)
            except OSError:
                print("RESOURCE warning: TSV write failed; live sampling continues",file=sys.stderr,flush=True)
                writer=None
            prev=row
            if child.poll() is not None:break
            # Durante cancellazione non aspettare tutto l'intervallo di campionamento.
            # Il poll temporizzato non legge /proc: i campioni restano distanziati.
            deadline=time.monotonic()+args.interval
            while child.poll() is None and time.monotonic()<deadline:
                if cancel_at is not None and time.monotonic()-cancel_at>=5.0:
                    try:os.killpg(child.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                try:child.wait(timeout=max(0.01,min(0.5,deadline-time.monotonic())))
                except subprocess.TimeoutExpired:pass
        elapsed=time.monotonic()-start
        code=child.returncode
        if received:
            # Il processo leader puo' essere gia' uscito mentre un figlio ignora SIGTERM.
            try:os.killpg(child.pid,signal.SIGKILL)
            except ProcessLookupError:pass
        result=128+received if received else code if code>=0 else 128-code
        print(f"RESOURCE_SUMMARY elapsed_s={elapsed:.2f} samples={samples} "
              f"sampled_peak_RSS_MiB={peak:.2f} total_sample_ms={overhead:.2f} "
              f"sample_overhead_pct={overhead/max(elapsed*1000,1)*100:.3f} child_exit={code} exit={result}",
              file=sys.stderr,flush=True)
        return result
    finally:
        for sig,previous in old.items():signal.signal(sig,previous)
        if handle is not None and handle is not sys.stdout:handle.close()
if __name__=="__main__":
    sys.exit(main())
