#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Independent exact synthetic pointer structural and endian oracles."""
import argparse,hashlib,struct as s
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--fixture-dir',type=Path,required=True);p.add_argument('--blur',type=Path,required=True);p.add_argument('--out-dir',type=Path,required=True);a=p.parse_args();a.out_dir.mkdir(parents=True,exist_ok=True)
profiles={
 'DPDPointer':(804,'0b86a6dc5974eb9a62d402c095bafa3ad753ebba450dda8a2ea507ed4e53d24b',['RootPointer','StarPointer','StarFrame','Star','HandPointer','HandArrow','PicNozzle'],[65535,0,1,1,0,4,0],[2,3]),
 'DPDPointerSub':(640,'6371ab5c07abbc3ea67475be54cb44df5dbffc38f598e9e8929e13f65c1315f1',['RootPointer','StarPointer','StarFrame','Star','HandPointer'],[65535,0,1,1,0],[2,3]),
 'CommandStream':(612,'b5ee756f3cac18f7123ee220ee74ec1f186ab6d03dfe18cac724af22b76f98da',['RootCommand','CommandStream','PicRibbon','Arrow','PicArrow'],[65535,0,1,1,3],[]),
 'DPDPointerNumber':(308,'cb45ce7b03570a62b6bce64a2be397bf071fbd4c3ee8cadfd86f87d365b9a8bc',['NumberRoot','Number'],[65535,0],[]),
 'PointerGuidance':(692,'6c71e6966628a097acacefa95890359bd26671bc972e2d04ebf7c71b2069bd65',['GuideRoot','NPointerGuide','PointerFrame1','Guide1','PointerFrame2','Guide2'],[65535,0,0,2,0,4],[]),
}
arrays=[]
def store(name,b,o):
 arrays.extend([(name,b),(name+'_be',o)]);suffix='.brlan' if name=='Position' else '.bti' if name=='Blur' else '.brlyt';(a.out_dir/(name+suffix)).write_bytes(b);(a.out_dir/(name+suffix+'.be')).write_bytes(o)
def swap(out,data,at,fmt):s.pack_into('>'+fmt,out,at,*s.unpack_from('<'+fmt,data,at))
for name,(n,digest,names,parents,group) in profiles.items():
 b=bytes.fromhex((a.fixture_dir/(name+'.hex')).read_text());assert len(b)==n and hashlib.sha256(b).hexdigest()==digest
 h=s.unpack_from('<23I',b);assert h[0:3]==(0x54594c4e,3,3) and h[5]==len(names) and h[7]==h[9]==h[11]==0 and h[13]==bool(group)
 assert s.unpack_from('<2f',b,12)==(608.,456.)
 o=bytearray(b);swap(o,b,0,'23I')
 def nm(off):
  st=h[15]+off;return b[st:b.index(0,st,h[15]+h[16])].decode('ascii')
 actual=[];actual_parents=[]
 for i in range(h[5]):
  at=h[6]+72*i;row=s.unpack_from('<5H6BI8s10fI',b,at);actual.append(nm(row[11]));actual_parents.append(row[0]);assert row[5]==0 and row[-1]==0
  swap(o,b,at,'5H');swap(o,b,at+16,'I');swap(o,b,at+28,'11I')
 assert actual==names and actual_parents==parents
 for i in range(h[13]):
  at=h[14]+12*i;g,count,off=s.unpack_from('<III',b,at);assert nm(g)=='GroupRing' and list(s.unpack_from('<'+'H'*count,b,off))==group
  swap(o,b,at,'III');swap(o,b,off,'H'*count)
 for slots,off in ((h[17],h[18]),(h[19],h[20]),(h[21],h[22])):swap(o,b,off,'I'*slots)
 store(name,b,o);print(f'GALAXY_POINTER_FIXTURE {name} bytes={n} panes={len(names)} groups={int(bool(group))} be_sha={hashlib.sha256(o).hexdigest()}')
b=bytes.fromhex((a.fixture_dir/'Position.hex').read_text());assert len(b)==128 and hashlib.sha256(b).hexdigest()=='6f037c5d57716621c058ef62aaface5f7d3bbfbcce567b6f44fff72ae5d534c7';assert s.unpack_from('<10I',b)==(0x4e414c4e,3,20,0,0,116,1,100,116,11)
assert s.unpack_from('<9f',b,40)==(0.,0.,1.,10.,10.,1.,20.,20.,1.) and b[76:80]==bytes(4) and s.unpack_from('<9I',b,80)==(3,40,0x524c5041,1,76,0,0,1,88) and b[116:127]==b'NumberRoot\0'
o=bytearray(b);swap(o,b,0,'19I');swap(o,b,80,'9I');store('Position',b,o);print('GALAXY_POINTER_FIXTURE Position bytes=128 be_sha='+hashlib.sha256(o).hexdigest())
b=a.blur.read_bytes();assert len(b)==144 and hashlib.sha256(b).hexdigest()=='78b2a74f6d4e79c97dd5ffab74d7a43c7c39d3535f795024410c4f720033baf8'
o=bytearray(b);swap(o,b,0,'9I');swap(o,b,72,'5I');swap(o,b,96,'2Q');assert hashlib.sha256(o).hexdigest()=='c4a3a9ddaa01ff2f5599e717d024f969d9c3f44e84f5da8c2317cde9e288a513';store('Blur',b,o)
(a.out_dir/'pointer_fixture.hpp').write_text('#pragma once\n#include <cstdint>\nnamespace galaxy::x360::pointer_fixture {\n'+''.join('alignas(32) inline constexpr unsigned char '+name+'[]={\n'+''.join(','.join(str(x) for x in data[i:i+24])+',\n' for i in range(0,len(data),24))+'};\n' for name,data in arrays)+'}\n')
