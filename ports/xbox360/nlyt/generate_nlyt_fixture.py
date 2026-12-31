#!/usr/bin/env python3
"""Fixture NLYT v3 originale sintetica: solo Pane/Bounding, gruppi e collisione hash."""
import argparse
import hashlib
import struct
from pathlib import Path

NONE=0xffff
# parent/name/kind/base/alpha/visible/influenced/location/user/translate/rotate/scale/size
PANES=[
    (None,"root",0,4,200,1,1,0,b"ROOT1234",(10.,-5.,2.),(0.,0.,0.),(1.,1.),(320.,180.)),
    (0,"panel",0,4,128,1,1,0,b"BRANCH01",(-12.5,20.25,-1.),(0.,0.,0.),(2.,.5),(24.,48.)),
    (1,"hit",4,0,64,1,0,0,b"BOUND_01",(3.,4.,0.),(0.,0.,0.),(1.,1.),(16.,8.)),
    (0,"panel",0,8,255,1,0,1,b"BRANCH02",(7.,1.5,0.),(0.,0.,0.),(1.,1.),(20.,40.)),
    (0,"marker",0,4,50,0,0,0,b"INVIS_01",(1.,2.,3.),(0.,0.,0.),(1.,1.),(9.,11.)),
]
GROUPS=[("g_primary",[1,2,4]),("g_empty",[])]


def fnv(s: str)->int:
    h=0x811c9dc5
    for b in s.encode("utf-8"):
        h=((h^b)*0x01000193)&0xffffffff
    return h


def hash_table(names):
    slots=max(4,1<<max(0,(2*len(names)-1).bit_length()))
    t=[0]*slots;seen=set()
    for i,name in enumerate(names):
        if name in seen:
            continue
        seen.add(name);slot=fnv(name)&(slots-1)
        while t[slot]:
            slot=(slot+1)&(slots-1)
        t[slot]=i+1
    return t


def align(out,n):
    out.extend(b"\0"*((-len(out))%n))


def append(out,data):
    align(out,4);at=len(out);out.extend(data);return at


def generate():
    # Writer originale write_layout: header 92B, payload (nessuno), pane
    # table allineata16, material table allineata16, names/group/hash/pool 4.
    out=bytearray(92);pool=bytearray();offsets={}
    def name(s):
        if s not in offsets:
            offsets[s]=len(pool);pool.extend(s.encode("utf-8")+b"\0")
        return offsets[s]
    n=len(PANES)
    first=[NONE]*n;next_sibling=[NONE]*n;last=[None]*n
    for i,p in enumerate(PANES):
        parent=p[0]
        if parent is not None:
            if last[parent] is None:first[parent]=i
            else:next_sibling[last[parent]]=i
            last[parent]=i
    end=[0]*n
    for i in range(n-1,-1,-1):
        end[i]=i+1;c=first[i]
        while c!=NONE:
            end[i]=max(end[i],end[c]);c=next_sibling[c]
    same=[NONE]*n;last_name={}
    for i,p in enumerate(PANES):
        if p[1] in last_name:same[last_name[p[1]]]=i
        last_name[p[1]]=i
    align(out,16);panes_at=len(out)
    for i,p in enumerate(PANES):
        parent,nm,kind,base,alpha,visible,influenced,location,user,trans,rot,scale,size=p
        rec=struct.pack("<5H6BI8s10fI",NONE if parent is None else parent,first[i],next_sibling[i],end[i],same[i],
                        kind,base,alpha,visible,influenced,location,name(nm),user,*trans,*rot,*scale,*size,0)
        assert len(rec)==72
        out.extend(rec)
    align(out,16);materials_at=len(out)
    textures_at=append(out,b"");fonts_at=append(out,b"")
    group_records=[]
    for nm,members in GROUPS:
        at=append(out,struct.pack("<"+"H"*len(members),*members))
        group_records.append(struct.pack("<III",name(nm),len(members),at))
    groups_at=append(out,b"".join(group_records))
    tables=[hash_table([p[1] for p in PANES]),hash_table([]),hash_table([p[0] for p in GROUPS])]
    table_offsets=[append(out,struct.pack("<"+"I"*len(t),*t)) for t in tables]
    pool_at=append(out,pool);align(out,4)
    head=struct.pack("<II Iff"+"I"*18,0x54594c4e,3,3,320.,180.,
        n,panes_at,0,materials_at,0,textures_at,0,fonts_at,len(GROUPS),groups_at,pool_at,len(pool),
        len(tables[0]),table_offsets[0],len(tables[1]),table_offsets[1],len(tables[2]),table_offsets[2])
    assert len(head)==92
    out[:92]=head
    return bytes(out)


def validate_fixture(data):
    # Oracle indipendente sui byte noti; NON è un parser generale NLYT.
    h=struct.unpack_from("<IIIff18I",data)
    assert h[:6]==(0x54594c4e,3,3,320.,180.,5)
    panes,mat_count,mat_at,tex_count,tex_at,font_count,font_at,gcount,gat,pool,poolbytes,slots,table,mslots,mtable,gslots,gtable=h[6:]
    assert panes%16==mat_at%16==0 and (mat_count,tex_count,font_count,gcount)==(0,0,0,2)
    assert tex_at==font_at==mat_at and all(x%4==0 for x in (gat,pool,table,mtable,gtable))
    assert pool+poolbytes<=len(data) and (slots,mslots,gslots)==(16,4,4)
    names=[];links=[]
    for i in range(5):
        row=struct.unpack_from("<5H6BI8s10fI",data,panes+72*i)
        links.append(row[:5]);name_at=pool+row[11];stop=data.index(0,name_at,pool+poolbytes);names.append(data[name_at:stop].decode())
        assert row[-1]==0
    assert names==["root","panel","hit","panel","marker"]
    assert links==[(NONE,1,NONE,5,NONE),(0,2,3,3,3),(1,NONE,NONE,3,NONE),(0,NONE,4,4,NONE),(0,NONE,NONE,5,NONE)]
    t=struct.unpack_from("<16I",data,table)
    assert fnv("root")&15==fnv("panel")&15==5 and t[5]==1 and t[6]==2 and t[7]==5 and t[10]==3
    assert all(v==0 for v in struct.unpack_from("<4I",data,mtable))
    g0=struct.unpack_from("<III",data,gat);g1=struct.unpack_from("<III",data,gat+12)
    assert g0[1]==3 and struct.unpack_from("<3H",data,g0[2])==(1,2,4) and g1[1]==0
    assert data[pool+g0[0]:pool+g0[0]+10]==b"g_primary\0"
    assert data[pool+g1[0]:pool+g1[0]+8]==b"g_empty\0"


def expected_big_endian(data):
    # Oracle di byteswap indipendente in Python per il solo schema fixture.
    h=struct.unpack_from("<23I",data);result=bytearray(data)
    def swap(at,fmt):
        value=struct.unpack_from("<"+fmt,data,at)
        struct.pack_into(">"+fmt,result,at,*value)
    swap(0,"23I")
    for n in range(5):
        at=h[6]+n*72
        swap(at,"5H");swap(at+16,"I");swap(at+28,"11I")
    for n in range(2):
        at=h[14]+n*12
        _,count,offset=struct.unpack_from("<III",data,at)
        swap(at,"III")
        for j in range(count):swap(offset+j*2,"H")
    for slots,offset in ((h[17],h[18]),(h[19],h[20]),(h[21],h[22])):
        swap(offset,str(slots)+"I")
    return bytes(result)


def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path);p.add_argument("--header",type=Path);p.add_argument("--selftest",action="store_true");a=p.parse_args()
    data=generate();validate_fixture(data)
    if a.out:a.out.write_bytes(data)
    if a.header:
        def array(name,blob):
            rows=["    "+", ".join(f"0x{v:02x}" for v in blob[i:i+16])+"," for i in range(0,len(blob),16)]
            return f"alignas(16) inline constexpr uint8_t {name}[]{{\n"+"\n".join(rows)+"\n};\n"
        a.header.write_text("#pragma once\n#include <cstdint>\n"+array("synthetic_nlyt",data)+array("synthetic_nlyt_be",expected_big_endian(data)))
    if a.selftest:print(f"GALAXY_NLYT_FIXTURE PASS panes=5 groups=2 hash_collision=1 duplicate_name=1 bytes={len(data)} sha256={hashlib.sha256(data).hexdigest()}")

if __name__=="__main__":main()
