#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
import argparse,hashlib,struct
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--fixture',required=True,type=Path);p.add_argument('--out-dir',required=True,type=Path);a=p.parse_args()
x=bytes.fromhex(a.fixture.read_text());assert len(x)==144 and hashlib.sha256(x).hexdigest()=="78b2a74f6d4e79c97dd5ffab74d7a43c7c39d3535f795024410c4f720033baf8"
o=bytearray(x)
for i in list(range(0,36,4))+list(range(72,89,4)):struct.pack_into('>I',o,i,struct.unpack_from('<I',x,i)[0])
for i in (96,104):struct.pack_into('>Q',o,i,struct.unpack_from('<Q',x,i)[0])
assert hashlib.sha256(o).hexdigest()=="c4a3a9ddaa01ff2f5599e717d024f969d9c3f44e84f5da8c2317cde9e288a513"
assert x[128:]==bytes((17,34,51,68,85,102,119,136,153,170,187,204,221,238,255,0))
a.out_dir.mkdir(parents=True,exist_ok=True)
(a.out_dir/'synthetic.nbti').write_bytes(x);(a.out_dir/'synthetic.nbti.be').write_bytes(o)
(a.out_dir/'synthetic_nbti.hpp').write_text('#pragma once\n#include <cstdint>\n'+''.join('alignas(32) constexpr uint8_t synthetic_nbti'+suffix+'[]={'+','.join(str(q) for q in data)+'};\n' for suffix,data in [('',x),('_be',o)]))
