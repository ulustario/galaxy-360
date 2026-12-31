#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
import argparse,hashlib,struct
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--fixture',type=Path,required=True);p.add_argument('--out-dir',type=Path,required=True);a=p.parse_args()
b=bytes.fromhex(a.fixture.read_text());assert len(b)==232 and hashlib.sha256(b).hexdigest()=="6b3c976596564bbaca28435befb24a08e97765df82505b3cae02f495743e89a0"
o=bytearray(b)
def sw(at,n):
 for i in range(n):struct.pack_into('>I',o,at+i*4,struct.unpack_from('<I',b,at+i*4)[0])
sw(0,10);sw(40,15);sw(104,2);sw(116,2);sw(124,3)
for at in (136,144,152):sw(at,1);struct.pack_into('>H',o,at+4,struct.unpack_from('<H',b,at+4)[0])
sw(164,2);sw(172,3);sw(184,8)
assert hashlib.sha256(o).hexdigest()=="6e66d16597339d2a59f284ca76bb821c01bfca775270abc08643cd7f82cb43f0"
a.out_dir.mkdir(parents=True,exist_ok=True)
(a.out_dir/'synthetic.nlan').write_bytes(b);(a.out_dir/'synthetic.nlan.be').write_bytes(o)
(a.out_dir/'NlanFixture.hpp').write_text('#pragma once\n#include <cstdint>\n'+''.join('static constexpr uint8_t synthetic_nlan'+suffix+'[] = {'+','.join(str(q) for q in data)+'};\n' for suffix,data in [('',b),('_be',o)]))
