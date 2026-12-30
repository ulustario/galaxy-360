// SPDX-License-Identifier: GPL-3.0-only
// Rigid material subset: the CPU selected the original Nebula eye rows.
#ifndef GALAXY_TEX_MODULATE
#define GALAXY_TEX_MODULATE 0
#endif
[[vk::binding(0,0)]] cbuffer VertexBlock {
    float4 projection0,projection1,projection2,projection3;
    float4 eye0,eye1,eye2;
    float4 material;
};
struct VertexIn {
    [[vk::location(0)]] float4 pos : POSITION;
#if GALAXY_TEX_MODULATE
    [[vk::location(1)]] float4 colour : COLOR0;
    [[vk::location(2)]] float4 uv : TEXCOORD0;
#endif
};
struct Varyings {
    float4 pos : SV_Position;
    [[vk::location(0)]] float4 colour : COLOR0;
#if GALAXY_TEX_MODULATE
    [[vk::location(1)]] float2 uv : TEXCOORD0;
#endif
};
Varyings main(VertexIn v) {
    Varyings o;
    const float4 p=float4(v.pos.xyz,1);
    const float4 eye=float4(dot(eye0,p),dot(eye1,p),dot(eye2,p),1);
    o.pos=float4(dot(projection0,eye),dot(projection1,eye),dot(projection2,eye),dot(projection3,eye));
#if GALAXY_TEX_MODULATE
    o.colour=float4(v.colour.rgb,material.x);
    o.uv=v.uv.xy;
#else
    o.colour=material;
#endif
    return o;
}
