#!/usr/bin/env python3
"""Independent host-side verification of the synthetic GPU PPM."""
import pathlib
import sys
def verify(path):
    data = pathlib.Path(path).read_bytes()
    header = b"P6\n64 64\n255\n"
    if not data.startswith(header) or len(data) != len(header) + 64 * 64 * 3:
        raise ValueError("Malformed PPM or unexpected size")
    pixels = data[len(header):]
    errors = 0
    for y in range(64):
        for x in range(64):
            expected = bytes((255, 0, 0)) if 16 <= x < 48 and 32 <= y < 48 else bytes((0, 0, 255))
            offset = 3 * (y * 64 + x)
            errors += pixels[offset:offset+3] != expected
    print(f"GALAXY_GPU HOST_PPM checked=4096 errors={errors}")
    return not errors
if __name__ == "__main__":
    sys.exit(0 if verify(sys.argv[1]) else 1)
