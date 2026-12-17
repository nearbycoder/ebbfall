#ifndef EBB_COMMON_INCLUDED
#define EBB_COMMON_INCLUDED
// Shared by every battlefield shader. World.Visuals.cs fills these globals once per frame.

#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

#define EBB_HEIGHT_TO_Y 0.7002
// Direction towards the sun along the ground is up-left; a thing 1 unit tall throws a 0.9 unit shadow.
#define EBB_SUN_GROUND float2(-0.722, 0.692)
#define EBB_SUN normalize(float3(-0.722 * 0.9, 0.692 * 0.9, 1.0))

TEXTURE2D(_EbbNoise); SAMPLER(sampler_EbbNoise);   // r soft, g caustics, b foam, a grain
TEXTURE2D(_EbbField); SAMPLER(sampler_EbbField);   // r height, gb gradient, a position up a cliff face
TEXTURE2D(_EbbShade); SAMPLER(sampler_EbbShade);   // r sunlight, g occlusion, b cliff, a deck

float4 _EbbMap;          // 1/width, 1/height, width, height (zero when no map is loaded)
float4 _EbbWater;        // level, signed rate (units/s), surge 0..1, chop 0..1
float4 _EbbClock;        // seconds, wind-scroll x, wind-scroll y, quality 0..2
float4 _EbbWeather;      // rain, dust, fog, sun strength
half4 _EbbWaterShallow, _EbbWaterDeep;

// ---- 2D lights. Only the two unmasked blend styles are used, which also keeps us inside WebGL's 16 samplers.
#if USE_SHAPE_LIGHT_TYPE_0
TEXTURE2D(_ShapeLightTexture0); SAMPLER(sampler_ShapeLightTexture0);
#endif
#if USE_SHAPE_LIGHT_TYPE_1
TEXTURE2D(_ShapeLightTexture1); SAMPLER(sampler_ShapeLightTexture1);
#endif
half3 EbbLight(float2 screenUV)
{
    half3 l = 0;
#if USE_SHAPE_LIGHT_TYPE_0
    l += SAMPLE_TEXTURE2D_LOD(_ShapeLightTexture0, sampler_ShapeLightTexture0, screenUV, 0).rgb;
#else
    l += 1;
#endif
#if USE_SHAPE_LIGHT_TYPE_1
    l += SAMPLE_TEXTURE2D_LOD(_ShapeLightTexture1, sampler_ShapeLightTexture1, screenUV, 0).rgb;
#endif
    return l;
}

// Pale seabed throws light back up, so shaded walls facing us are never black. Opens the dark tones and leaves the bright ones alone.
#include "EbbFill.hlsl"

float4 EbbNoise(float2 p) { return SAMPLE_TEXTURE2D(_EbbNoise, sampler_EbbNoise, p); }
float4 EbbField(float2 world) { return SAMPLE_TEXTURE2D_LOD(_EbbField, sampler_EbbField, world * _EbbMap.xy, 0); }
// The same through a cubic filter (four taps). Up close the plain one shows its texels as little stairs wherever a cliff face is steep.
float4 EbbFieldSmooth(float2 world)
{
    float2 size; _EbbField.GetDimensions(size.x, size.y); float2 p = world * _EbbMap.xy * size - 0.5, i = floor(p), f = p - i, f2 = f * f, f3 = f2 * f;
    float2 w0 = (1 - f) * (1 - f) * (1 - f) / 6, w1 = (4 - 6 * f2 + 3 * f3) / 6, w3 = f3 / 6, g0 = w0 + w1, g1 = 1 - g0, a = (i - 0.5 + w1 / g0) / size, b = (i + 1.5 + w3 / g1) / size;
    #define EBB_TAP(x, y) SAMPLE_TEXTURE2D_LOD(_EbbField, sampler_EbbField, float2(x, y), 0)
    return (EBB_TAP(a.x, a.y) * g0.x + EBB_TAP(b.x, a.y) * g1.x) * g0.y + (EBB_TAP(a.x, b.y) * g0.x + EBB_TAP(b.x, b.y) * g1.x) * g1.y;
}
float4 EbbShade(float2 world) { return SAMPLE_TEXTURE2D_LOD(_EbbShade, sampler_EbbShade, world * _EbbMap.xy, 0); }

float2 EbbHash22(float2 p) { float3 q = frac(p.xyx * float3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yzx + 33.33); return frac((q.xx + q.yz) * q.zy); }

// How much the sea has swallowed something standing at `groundHeight + height`: 0 dry .. 1 gone.
// Used by props, decals and anything else that should drown with the land.
float EbbSubmerged(float absoluteHeight) { return _EbbMap.z > 0 ? saturate(1 - exp(-max(0, _EbbWater.x - absoluteHeight) * 1.7)) : 0; }

// Raindrop rings: one drop per cell per cycle. Returns xy slope and z brightness.
float3 EbbRipples(float2 p, float t)
{
    float3 r = 0;
    UNITY_UNROLL for (int k = 0; k < 2; k++)
    {
        float2 q = p * (k == 0 ? 1.35 : 2.1) + k * 7.3, c = floor(q); float2 h = EbbHash22(c + k * 19.0);
        float life = frac(t * (1.1 + h.x * 0.7) + h.y); float2 h2 = EbbHash22(c + floor(t * (1.1 + h.x * 0.7) + h.y) * 3.7 + k * 5.0);
        float2 d = frac(q) - 0.25 - 0.5 * h2; float len = length(d), ring = life * 0.34;
        float w = exp(-pow((len - ring) * 26.0, 2.0)) * (1 - life) * step(h2.x, 0.75);
        r.xy += d / max(len, 1e-3) * w; r.z += w;
    }
    return r;
}

struct EbbQuad { float4 positionCS : SV_POSITION; float2 world : TEXCOORD0; float2 screenUV : TEXCOORD1; };
struct EbbQuadIn { float3 positionOS : POSITION; };
EbbQuad EbbQuadVertex(EbbQuadIn v)
{
    EbbQuad o; float3 w = TransformObjectToWorld(v.positionOS); o.positionCS = TransformWorldToHClip(w); o.world = w.xy;
    float4 s = ComputeScreenPos(o.positionCS); o.screenUV = s.xy / s.w; return o;
}
#endif
