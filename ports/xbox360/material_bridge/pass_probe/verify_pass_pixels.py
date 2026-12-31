#!/usr/bin/env python3
"""Oracolo indipendente dei due capture e della vista finale (RGBA completo)."""
from argparse import ArgumentParser
from pathlib import Path

SIDE=64
N=SIDE*SIDE
RGBAS=((0,0,0,0),(25,59,117,165),(212,65,41,201))
HEADER=b"P6\n192 64\n255\n"


def verify(raw: bytes, ppm: bytes) -> None:
    if len(raw)!=3*N*4:
        raise ValueError(f"raw size {len(raw)} != {3*N*4}")
    if not ppm.startswith(HEADER) or len(ppm)!=len(HEADER)+3*N*3:
        raise ValueError("PPM header/dimensions/length")
    rgb=ppm[len(HEADER):]
    for i, rgba in enumerate(RGBAS):
        expected=(rgba[2],rgba[1],rgba[0],rgba[3])
        for y in range(SIDE):
            for x in range(SIDE):
                at=(i*N+y*SIDE+x)*4
                actual=raw[at:at+4]
                if any(abs(a-b)>1 for a,b in zip(actual,expected)):
                    raise ValueError(f"BGRA mismatch snapshot={i} x={x} y={y}: {tuple(actual)} != {expected}")
                p=((y*SIDE*3)+(i*SIDE+x))*3
                if rgb[p:p+3]!=actual[2::-1]:
                    raise ValueError(f"PPM not same readback snapshot={i} x={x} y={y}")


def selftest() -> None:
    # I byte costruiti in memoria sono soltanto un test dell'oracolo,
    # non sono mai salvati/spacciati come output dell'emulatore.
    raw=b"".join(bytes((b,g,r,a))*N for r,g,b,a in RGBAS)
    ppm=HEADER+b"".join(bytes(rgb[:3])*SIDE for _ in range(SIDE) for rgb in RGBAS)
    verify(raw,ppm)
    for at in (0,3,N*4+10,2*N*4+10):
        bad=bytearray(raw)
        bad[at]=(bad[at]+17)%256
        try:
            verify(bytes(bad),ppm)
        except ValueError:
            pass
        else:
            raise AssertionError(f"mutation accepted at {at}")
    try:
        verify(raw,ppm[:-1])
    except ValueError:
        pass
    else:
        raise AssertionError("truncation accepted")
    print("GALAXY_GAME_FRAME_ORACLE_SELFTEST PASS negative=5")


def main():
    parser=ArgumentParser()
    parser.add_argument("--raw",type=Path)
    parser.add_argument("--ppm",type=Path)
    parser.add_argument("--selftest",action="store_true")
    args=parser.parse_args()
    if args.selftest:
        selftest()
    else:
        if not args.raw or not args.ppm:
            parser.error("--raw and --ppm required")
        verify(args.raw.read_bytes(),args.ppm.read_bytes())
        print("GALAXY_GAME_FRAME_ORACLE PASS pixels=12288 captures=2 show=1 alpha=12288 errors=0")


if __name__=="__main__":
    main()
