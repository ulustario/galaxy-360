#!/usr/bin/env python3
"""Independent region-based RGB oracle for the original material render fixture."""
from pathlib import Path
import sys
def verify(path):
    header=b"P6\n64 64\n255\n"
    ppm=Path(path).read_bytes()
    if not ppm.startswith(header) or len(ppm)!=len(header)+64*64*3:
        raise ValueError("Malformed material PPM")
    expected=bytearray(bytes((0,0,255))*4096)
    def rect(x0,y0,x1,y1,rgb):
        for y in range(y0,y1):
            for x in range(x0,x1):
                at=(y*64+x)*3
                expected[at:at+3]=bytes(rgb)
    # Flat red wins reverse depth; far green never appears.
    rect(8,8,24,24,(255,0,0))
    rect(32,8,44,20,(255,128,255))  # opaque white * vertex
    # (44,8)-(56,20) remains background: alpha discard.
    rect(32,20,44,32,(255,0,0))
    rect(44,20,56,32,(255,128,0))
    # Constant alpha path keeps all four quadrants, including transparent source.
    rect(32,40,44,48,(255,128,255))
    rect(44,40,56,48,(0,128,0))
    rect(32,48,44,56,(255,0,0))
    rect(44,48,56,56,(255,128,0))
    received=ppm[len(header):]
    errors=sum(any(abs(a-b)>1 for a,b in zip(received[i:i+3],expected[i:i+3])) for i in range(0,len(expected),3))
    print(f"GALAXY_MATERIAL_HOST_PPM checked=4096 errors={errors}")
    return errors==0
if __name__=="__main__":
    sys.exit(0 if verify(sys.argv[1]) else 1)
