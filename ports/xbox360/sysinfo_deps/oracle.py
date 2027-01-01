#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Independent exact numeric-endian oracle for invented icon and messages."""
from pathlib import Path
import struct as s,hashlib,argparse
p=argparse.ArgumentParser();p.add_argument('--fixture-dir',type=Path,required=True);p.add_argument('--out-dir',type=Path,required=True);a=p.parse_args();a.out_dir.mkdir(exist_ok=True,parents=True)
arrays=[]
def get(name,size,expected):
 global b,o
 b=bytes.fromhex((a.fixture_dir/(name+'.hex')).read_text());assert len(b)==size and hashlib.sha256(b).hexdigest()==expected;o=bytearray(b)
def sw(at,fmt):s.pack_into('>'+fmt,o,at,*s.unpack_from('<'+fmt,b,at))
def put(name):
 arrays.extend([(name,b),(name+'_be',o)]);print(f'{name} bytes={len(b)} le={hashlib.sha256(b).hexdigest()} be={hashlib.sha256(o).hexdigest()}')
get('IconAButton',416,'49cda03ce66ae2d17d81ca5ac74581fd20fa4d069cd1e0114c7d7e00ce478037')
h=s.unpack_from('<23I',b);assert h[:3]==(0x54594c4e,3,3) and h[5]==3 and h[7]==h[9]==h[11]==h[13]==0;sw(0,'23I')
names=[];parents=[]
for i in range(3):
 at=h[6]+72*i;r=s.unpack_from('<5H6BI8s10fI',b,at);st=h[15]+r[11];names.append(b[st:b.index(0,st,h[15]+h[16])]);parents.append(r[0]);assert r[5]==r[-1]==0;sw(at,'5H');sw(at+16,'I');sw(at+28,'11I')
assert names==[b'IconRoot',b'IconAButton',b'PicPlate'] and parents==[65535,0,1] and s.unpack_from('<2f',b,12)==(608.,456.)
for slots,off in ((h[17],h[18]),(h[19],h[20]),(h[21],h[22])):sw(off,'I'*slots)
put('IconAButton')
get('Appear',128,'fcd776b4f7f03215e8ff639db4754e5adaf50c293a7ec44cc0272c2efccc5e2e')
assert s.unpack_from('<10I',b)==(0x4e414c4e,3,20,0,0,116,1,100,116,9)
assert s.unpack_from('<9f',b,40)==(0.,0.,1.,10.,10.,1.,20.,0.,1.) and b[76:80]==bytes(4) and s.unpack_from('<9I',b,80)==(3,40,0x524c5041,1,76,0,0,1,88) and b[116:125]==b'IconRoot\0';sw(0,'19I');sw(80,'9I');put('Appear')
get('GameMessage',192,'933c43d46febd2de00faddd53fc16c56c6976ad891a4132bc255b96dce2ba551')
h=s.unpack_from('<11I',b,4);assert h==(4,48,17,96,3,132,3,180,0,0,0);sw(4,'11I')
for i,(off,camera,first) in enumerate([(0,0x4321,0x47),(8,0x1234,0x5a),(13,0,0x41),(15,0,0x3f)]):
 at=48+12*i;assert s.unpack_from('<IH',b,at)==(off,camera) and s.unpack_from('<H',b,96+2*off)[0]==first;sw(at,'IH')
assert s.unpack_from('<17H',b,96)==(0x47,0x1a,0x20a,0x3456,0,0x1234,0x3a9,0,0x5a,0xd83d,0xde80,0,0,0x41,0,0x3f,0);sw(96,'17H')
for i in range(3):sw(132+i*16+4,'III')
sw(180,'III');put('GameMessage')
get('GameMessageId',256,'41f7dbcba237cd495e64d3f4d962d5ab82fb68835513f7d128ff8f1742bd4654')
h=s.unpack_from('<7I',b,4);assert h[:4]==(4,6,104,200);sw(4,'7I')
for i in range(6):sw(32+i*12,'II')
for i,(sid,index) in enumerate([(b'Gamma',0),(b'System_Save00_No',2),(b'System_Save00_Yes',3),(b'Zeta',1)]):
 at=104+i*24;off,ix=s.unpack_from('<II',b,at);st=200+off;assert ix==index and b[st:b.index(0,st,200+h[4])]==sid;sw(at,'6I')
put('GameMessageId')
(a.out_dir/'sysinfo_fixture.hpp').write_text('#pragma once\nnamespace galaxy::x360::sysinfo_fixture {\n'+''.join('alignas(32) inline constexpr unsigned char '+n+'[]={\n'+''.join(','.join(str(x) for x in d[i:i+24])+',\n' for i in range(0,len(d),24))+'};\n' for n,d in arrays)+'}\n')
