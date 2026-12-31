// SPDX-License-Identifier: GPL-3.0-only
// FONT_TEXT picture: il chiamante verifica i due parametri di modalita' zero.
[[vk::binding(1,0)]] cbuffer PixelBlock { float4 color_min,color_max,params; };
[[vk::combinedImageSampler]] [[vk::binding(2,0)]] Texture2D texture0;
[[vk::combinedImageSampler]] [[vk::binding(2,0)]] SamplerState sampler0;
struct Input { float4 pos:SV_Position; [[vk::location(0)]] float4 color:COLOR0; [[vk::location(1)]] float2 uv:TEXCOORD0; };
float4 main(Input i):SV_Target { return lerp(color_min,color_max,texture0.Sample(sampler0,i.uv))*i.color; }
