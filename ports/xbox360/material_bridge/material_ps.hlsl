// SPDX-License-Identifier: GPL-3.0-only
// Material subset matching Nebula flat_color and tex_modulate semantics.
// The combined attribute makes one descriptor, not two overlapping bindings.
#ifndef GALAXY_TEX_MODULATE
#define GALAXY_TEX_MODULATE 0
#endif
#if GALAXY_TEX_MODULATE
[[vk::binding(1,0)]] cbuffer PixelBlock { float4 params; };
[[vk::combinedImageSampler]] [[vk::binding(2,0)]] Texture2D texture0;
[[vk::combinedImageSampler]] [[vk::binding(2,0)]] SamplerState sampler0;
#endif
struct Varyings {
    float4 pos : SV_Position;
    [[vk::location(0)]] float4 colour : COLOR0;
#if GALAXY_TEX_MODULATE
    [[vk::location(1)]] float2 uv : TEXCOORD0;
#endif
};
float4 main(Varyings i) : SV_Target {
#if GALAXY_TEX_MODULATE
    float4 t=texture0.Sample(sampler0,i.uv);
    float a=params.y!=0.0?i.colour.a:t.a*i.colour.a;
    // Original round(a*255)<=0: round-to-nearest-even includes the 0.5 tie.
    if(a*255.0<=0.5)discard;
    return saturate(float4(t.rgb*i.colour.rgb,a));
#else
    return saturate(i.colour);
#endif
}
