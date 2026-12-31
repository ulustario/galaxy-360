#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Specialize only real cooker-generated one-picture forms' ABI for Xenos.
Keep all color/UV operations verbatim; original hash identity stays separate.
"""
import argparse
import hashlib
from pathlib import Path
EXPECTED={
 ('0','vs'):'61658a4519744fb02614f57264424df4b8075074ac52cdd662e959c35087fc5f',
 ('0','ps'):'e5114fb94ca53b2d8ffa68ce809cacecb6c1a1f2a5877a2636dd7f434bcb5fc2',
 ('1','vs'):'1798f5bac2648e4d308bd4b5b079cbba01c4650faa686ec74a0fb15c5894079d',
 ('1','ps'):'4325e6badd14557acd93191e906bf6c2c94ed49b195521baf035b1f28fb02f4e'}
ABI='''// Only singleton picture layout forms; CPU verifies matrix index0,
// instance1 and exact rows/texture/input contract before submission.
#define VARYINGS_MOTION
#define PLACE_OUT(o,p) o.pos = p.clip
#define PER_SAMPLE
#define NATIVE_STAGE(n,value)
#define PROGRAM_RETURN(c) return native_out_of(c)
struct NativeOut { float4 color : SV_Target0; };
NativeOut native_out_of(float4 c) { NativeOut o; o.color=c; return o; }
// Exact low8 functions from pinned original program.hlsli.
float low8(float x) { return x - floor(x * 255.0 / 256.0) * 256.0 / 255.0; }
float3 low8(float3 x) { return x - floor(x * 255.0 / 256.0) * 256.0 / 255.0; }
float4 low8(float4 x) { return x - floor(x * 255.0 / 256.0) * 256.0 / 255.0; }
#if GALAXY_VERTEX
[[vk::binding(0,0)]] cbuffer GalaxyPlace {
    float4 projection0,projection1,projection2,projection3;
    float4 eye0,eye1,eye2;
};
struct Place {float4 clip;};
// Same original row_times_point and projection, selected by actual CPU
// compose_rows/instance handling. No approximation and no motion variant.
Place native_place(float3 pos,uint draw_matrix,uint instance) {
    const float4 p=float4(pos,1.0);
    const float4 eye=float4(dot(eye0,p),dot(eye1,p),dot(eye2,p),1.0);
    Place place;place.clip=float4(dot(projection0,eye),dot(projection1,eye),dot(projection2,eye),dot(projection3,eye));return place;
}
#else
// Same single original TEX(0)/SAMP(0) result, combined by Vulkan ABI.
[[vk::combinedImageSampler]] [[vk::binding(3,0)]] Texture2D texture0;
[[vk::combinedImageSampler]] [[vk::binding(3,0)]] SamplerState sampler0;
#define TEX(n) texture0
#define SAMP(n) sampler0
#endif
'''
def one(s,a,b):
    if s.count(a)!=1:raise ValueError('Unexpected generated HLSL ABI anchor: '+a)
    return s.replace(a,b,1)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--cooked',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--verify-remap',type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'picture_singleton.hlsli').write_text(ABI)
    for (i,stage),digest in EXPECTED.items():
        src=a.cooked/f'form{i}.{stage}.hlsl';raw=src.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError('Unknown actual cooker output')
        # Forms2/3 are byte-identical actual generator variants; prove this too.
        hashes={('0','vs'):0x6a6515b720571d3d,('0','ps'):0x7230324e0d89e0a6,('1','vs'):0x1d68dfd5b18dffb7,('1','ps'):0xf6590e19fef03d5d}
        if int.from_bytes(hashlib.sha1(raw.replace(b'\r',b'')).digest()[:8],'little')!=hashes[i,stage]:raise ValueError('Original cooker text identity mismatch')
        if a.verify_remap and (a.verify_remap/f'form{int(i)+2}.{stage}.hlsl').read_bytes()!=raw:raise ValueError('Unsupported distinct remap form')
        s=raw.decode();s=one(s,'#include "program.hlsli"',f'#define GALAXY_VERTEX {1 if stage=="vs" else 0}\n#include "picture_singleton.hlsli"')
        if stage=='vs':
            s=one(s,'cbuffer MaterialVertex : register(b1)','[[vk::binding(1,0)]] cbuffer MaterialVertex')
            s=one(s,'    float3 pos : POSITION;','    [[vk::location(0)]] float3 pos : POSITION;')
            s=one(s,'    uint draw_matrix : BLENDINDICES;','    [[vk::location(3)]] uint draw_matrix : BLENDINDICES;')
            s=one(s,'    float2 uv0 : TEXCOORD0;','    [[vk::location(2)]] float2 uv0 : TEXCOORD0;')
            if i=='1':s=one(s,'    float4 color0 : COLOR0;','    [[vk::location(1)]] float4 color0 : COLOR0;')
        else:s=one(s,'cbuffer MaterialPixel : register(b2)','[[vk::binding(2,0)]] cbuffer MaterialPixel')
        if i=='1':s=one(s,'    PER_SAMPLE float4 color : COLOR0;','    [[vk::location(0)]] PER_SAMPLE float4 color : COLOR0;')
        s=one(s,'    PER_SAMPLE float2 uv0 : TEXCOORD0;','    [[vk::location(1)]] PER_SAMPLE float2 uv0 : TEXCOORD0;')
        # Body after program entry is byte-for-byte unchanged (including low8,
        # texture remap, raster modulation and saturation). No alternate shader.
        entry='Varyings program_vs(' if stage=='vs' else 'NativeOut program_ps('
        if s[s.index(entry):]!=raw.decode()[raw.decode().index(entry):]:raise ValueError('Actual generated operation body changed')
        (a.out/f'form{i}.{stage}.hlsl').write_text(s)
if __name__=='__main__':main()
