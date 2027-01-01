#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Independent exact numeric-endian scenario table oracle, invented rows only."""
from pathlib import Path
import argparse,hashlib,struct as s
p=argparse.ArgumentParser();p.add_argument('--fixture-dir',type=Path,required=True);p.add_argument('--out-dir',type=Path,required=True);a=p.parse_args();a.out_dir.mkdir(exist_ok=True,parents=True)
profiles={
 'GalaxyInfoTable':(128,'3d6c83044f8b9e0cdd899d5194bff4d06094dc3de8d1768a52e67051d71f54f4',['name','PowerStarNum','GrandGalaxyNo'],[['DiagnosticBeta',4,2],['DiagnosticAlpha',1,1]]),
}
for i,(g,hs,hz) in enumerate([('DiagnosticAlpha','bfeeb7e25d5f0ae69114cc463e7e89a007d071624468e953cf11a5b2e62fbdd0','c3d1fe07fab63323f54ce4a71cbaffd511d347f6da2249e49898606701293407'),('DiagnosticBeta','27e132999ccdc15ac3790d6e8ea2cc178420a26c701a871584cdef4052f67bab','89b92abbf213c05311d9e269a8be87b9bb5e95cbac984fd7b0f95bc2d9c6b1b4'),('DiagnosticGamma','f4562b0319452d317486ef3e9856b8b022eb2c2d525b827a4c0b5ae4d2f5f8b7','5851f65858e8f6c5d933ec2f8a8b8ba3a58406265df9303e0022ae6c962d1177')],1):
 profiles[g+'Scenario']=(192,hs,['ScenarioNo','IsHidden','PowerStarId',g+'ZoneA',g+'ZoneB','ProbeName'],[[1,0,i*10+1,1,2,'A'],[2,0,0,4,8,''],[3,1,i*10+3,16,32,'B']]);profiles[g+'ZoneList']=(96,hz,['ZoneName'],[[g+'ZoneA'],[g+'ZoneB']])
def hsh(n):
 h=0
 for c in n.encode('ascii'):h=(31*h+c)&0xffffffff
 return h
arrays=[]
for name,(n,digest,fields,rows) in profiles.items():
 b=bytes.fromhex((a.fixture_dir/(name+'.hex')).read_text());assert len(b)==n and hashlib.sha256(b).hexdigest()==digest and b[:4]==b'NTBL'
 nr,nc,ra,ta,ts,z1,z2=s.unpack_from('<7I',b,4);assert (nr,nc)==(len(rows),len(fields)) and ra==32+12*nc and ta==ra+4*nr*nc and not(z1 or z2) and b[ta]==0 and b[ta+ts-1]==0 and not any(b[ta+ts:]);o=bytearray(b)
 def sw(at,fmt):s.pack_into('>'+fmt,o,at,*s.unpack_from('<'+fmt,b,at))
 sw(4,'7I')
 for i,f in enumerate(fields):
  at=32+12*i;hh,mask,k,width,res=s.unpack_from('<IIBBH',b,at);assert hh==hsh(f) and mask==0xffffffff and width==32 and not res and k==(3 if isinstance(rows[0][i],str) else 0);sw(at,'II')
 for i,row in enumerate(rows):
  at=ra+4*i*nc;vals=s.unpack_from('<'+'I'*nc,b,at)
  for v,e in zip(vals,row):
   if isinstance(e,str):assert ta+v<ta+ts and b[ta+v:b.index(0,ta+v,ta+ts)]==e.encode('ascii')
   else:assert v==e
  sw(at,'I'*nc)
 arrays.extend([(name,b),(name+'_be',o)]);print(f'{name} bytes={n} rows={nr} be={hashlib.sha256(o).hexdigest()}')
(a.out_dir/'scenario_fixture.hpp').write_text('#pragma once\nnamespace galaxy::x360::scenario_fixture {\n'+''.join('alignas(32) inline constexpr unsigned char '+n+'[]={\n'+''.join(','.join(str(x) for x in d[i:i+24])+',\n' for i in range(0,len(d),24))+'};\n' for n,d in arrays)+'}\n')
