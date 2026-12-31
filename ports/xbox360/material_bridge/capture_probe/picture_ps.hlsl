// SPDX-License-Identifier: GPL-3.0-only
// Sottinsieme count=1 del vero j2d_picture.hlsl; il consumer rifiuta altri count.
// Params.y è la maschera alpha: 0 forza alpha=1, 1 usa quello della texture.
[[vk::binding(1,0)]] cbuffer PixelBlock { float4 konst_color,konst_alpha,black,white,params; };
[[vk::combinedImageSampler]] [[vk::binding(2,0)]] Texture2D texture0;
[[vk::combinedImageSampler]] [[vk::binding(2,0)]] SamplerState sampler0;
struct Input { float4 pos:SV_Position; [[vk::location(0)]] float4 color:COLOR0; [[vk::location(1)]] float2 uv:TEXCOORD0; };
float4 main(Input i):SV_Target {
    const float4 t0=texture0.Sample(sampler0,i.uv);
    float4 c=float4(t0.rgb,params.y!=0.0?t0.a:1.0);
    c=saturate(lerp(black,white,c))*i.color;
    // round(a*255)<=0; gli alpha normalizzati sono non negativi.
    if(c.a*255.0<=0.5)discard;
    return c;
}
