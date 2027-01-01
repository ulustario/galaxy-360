#!/usr/bin/env python3
"""Independent BE/layout oracle for synthetic structural system profiles."""
from pathlib import Path
import argparse,hashlib,struct as s
p=argparse.ArgumentParser();p.add_argument('--fixture-dir',type=Path,required=True);p.add_argument('--out-dir',type=Path,required=True);a=p.parse_args()
a.out_dir.mkdir(parents=True,exist_ok=True)
profiles=(
 ('BatteryInfo','battery',420,'f908c4489e1141ca7cc785a6df233241dd793cbac3837090d3226ff3c1f94f29','4454c3bb459ad7e298ab4941127f542c63dfd87825fb1927e850c7dfa6037a6f', ['BatteryRoot','WinBattery1','WinBattery2'],[65535,0,0]),
 ('WipeRing','wipe',304,'00da40bd13c861a2e5b0cd75b91c10fb1b984e10c126d7ac42e9521e10cafba2','8de33e39b2c323d5a659a40b7c0edf4b34036ec7330f6ea4ba50001202c2f2e7',['WipeRoot','Ring'],[65535,0]),
)
def arr(n,d):return 'alignas(32) inline constexpr unsigned char '+n+'[]={\n'+''.join(','.join(str(x) for x in d[i:i+24])+',\n' for i in range(0,len(d),24))+'};\n'
for name,base,n,digest,be,names,parents in profiles:
 b=bytes.fromhex((a.fixture_dir/(name+'.hex')).read_text());assert len(b)==n and hashlib.sha256(b).hexdigest()==digest
 h=s.unpack_from('<23I',b)
 assert h[:3]==(0x54594c4e,3,3) and h[5]==len(names) and h[7]==h[9]==h[11]==h[13]==0
 assert s.unpack_from('<2f',b,12)==(608.,456.)
 o=bytearray(b)
 def swap(at,fmt):s.pack_into('>'+fmt,o,at,*s.unpack_from('<'+fmt,b,at))
 swap(0,'23I'); actual=[];ap=[]
 for i in range(len(names)):
  at=h[6]+72*i;row=s.unpack_from('<5H6BI8s10fI',b,at);st=h[15]+row[11]
  actual.append(b[st:b.index(0,st,h[15]+h[16])].decode());ap.append(row[0]);assert row[5]==0 and row[-1]==0
  swap(at,'5H');swap(at+16,'I');swap(at+28,'11I')
 assert actual==names and ap==parents
 for count,off in ((h[17],h[18]),(h[19],h[20]),(h[21],h[22])):swap(off,'I'*count)
 assert hashlib.sha256(o).hexdigest()==be
 (a.out_dir/(name+'.brlyt')).write_bytes(b);(a.out_dir/(name+'.brlyt.be')).write_bytes(o)
 (a.out_dir/(base+'_fixture.hpp')).write_text('#pragma once\nnamespace galaxy::x360::'+base+'_fixture {\n'+arr(name,b)+arr(name+'_be',o)+'}\n')
 print('GALAXY_SYSTEM_PROFILE '+name+' PASS bytes='+str(n)+' be_sha='+be)
