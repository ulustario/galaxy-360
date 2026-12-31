// SPDX-License-Identifier: GPL-3.0-only
// Equivalente del vertex 43 dopo espansione CPU delle tre righe per istanza.
[[vk::binding(0,0)]] cbuffer VertexBlock { float4 projection0,projection1,projection2,projection3; float4 eye0,eye1,eye2; };
struct Input { [[vk::location(0)]] float4 pos:POSITION; [[vk::location(1)]] float4 color:COLOR0; [[vk::location(2)]] float4 uv:TEXCOORD0; };
struct Output { float4 pos:SV_Position; [[vk::location(0)]] float4 color:COLOR0; [[vk::location(1)]] float2 uv:TEXCOORD0; };
Output main(Input v) {
    Output o; float4 p=float4(v.pos.xyz,1); float4 eye=float4(dot(eye0,p),dot(eye1,p),dot(eye2,p),1);
    o.pos=float4(dot(projection0,eye),dot(projection1,eye),dot(projection2,eye),dot(projection3,eye));
    o.color=v.color; o.uv=v.uv.xy; return o;
}
