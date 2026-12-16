// Everything in the air. _Layer 0 hugs the ground under aircraft (cloud shadows, dust sheets, fog banks);
// _Layer 1 sits in front of the lens (rain, flying salt, near fog). One full-screen triangle pair each.
Shader "Ebbfall/Weather"
{
    Properties { _Layer ("Layer", Float) = 0 _Flash ("Flash", Float) = 0 }
    SubShader
    {
        Tags { "Queue" = "Transparent" "RenderType" = "Transparent" "RenderPipeline" = "UniversalPipeline" }
        Cull Off ZWrite Off ZTest Always Blend One OneMinusSrcAlpha
        Pass
        {
            Tags { "LightMode" = "Universal2D" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ USE_SHAPE_LIGHT_TYPE_0
            #pragma multi_compile _ USE_SHAPE_LIGHT_TYPE_1
            #include "EbbCommon.hlsl"
            CBUFFER_START(UnityPerMaterial) float _Layer, _Flash; CBUFFER_END
            float4 _EbbWind;    // unit direction xy, speed, rain lean

            EbbQuad vert(EbbQuadIn v)
            {
                EbbQuad o; o.positionCS = float4(v.positionOS.xy, UNITY_NEAR_CLIP_VALUE, 1); float4 w = mul(UNITY_MATRIX_I_VP, float4(v.positionOS.xy, 0.5, 1)); o.world = w.xy / w.w;
                float4 s = ComputeScreenPos(o.positionCS); o.screenUV = s.xy / s.w; return o;
            }
            void Over(inout half4 dst, half3 c, half a) { a = saturate(a); dst = half4(c * a + dst.rgb * (1 - a), a + dst.a * (1 - a)); }

            // One sheet of rain: stretched cells, each holding at most one falling streak.
            float Rain(float2 p, float2 cell, float speed, float seed, float t)
            {
                p.x += p.y * _EbbWind.w; float2 q = p / cell; float col = floor(q.x); float2 h = EbbHash22(float2(col, seed)); q.y += t * speed * (0.85 + 0.3 * h.x) / cell.y + h.y * 37; float row = floor(q.y); float2 k = EbbHash22(float2(col, row) + seed * 3.1);
                float2 f = float2(frac(q.x) - 0.2 - 0.6 * k.x, frac(q.y)); return exp(-f.x * f.x * 260) * smoothstep(0.0, 0.12, f.y) * smoothstep(0.55, 0.18, f.y) * step(k.y, 0.62);
            }

            half4 frag(EbbQuad i) : SV_Target
            {
                float2 p = i.world; float t = _EbbClock.x, rain = _EbbWeather.x, dust = _EbbWeather.y, fog = _EbbWeather.z, sun = _EbbWeather.w; float2 w = _EbbWind.xy, scroll = _EbbClock.yz; half4 o = 0; half3 light = EbbLight(i.screenUV);
                float2 q = float2(dot(p, w), dot(p, float2(-w.y, w.x))); float s = dot(scroll, w);
                UNITY_BRANCH if (_Layer < 0.5)
                {
                    // Cloud shadows drift slower than the dust: they are a long way up.
                    float2 cp = p * 0.0105 - scroll * 0.0062; float cl = EbbNoise(cp).r * 0.7 + EbbNoise(cp * 2.3 + 0.31).r * 0.3; Over(o, half3(0.015, 0.03, 0.055), smoothstep(0.50, 0.74, cl) * 0.34 * sun * (1 - fog * 0.6));
                    UNITY_BRANCH if (dust > 0.01)
                    {
                        float a = EbbNoise(float2(q.x * 0.010 - s * 0.030, q.y * 0.032 + t * 0.002)).r, b = EbbNoise(float2(q.x * 0.027 - s * 0.085, q.y * 0.094 - t * 0.004) + a * 0.06).r, c = EbbNoise(float2(q.x * 0.06 - s * 0.21, q.y * 0.27) + b * 0.08).r;
                        float land = lerp(1, 0.35, saturate((_EbbWater.x - EbbField(p).r) * 4) * (1 - saturate(dust * 1.4 - 0.4)));
                        float sheet = smoothstep(0.60 - dust * 0.30, 1.00 - dust * 0.14, a * 0.50 + b * 0.36 + c * 0.24); Over(o, half3(0.36, 0.255, 0.155) * light, saturate(dust - 0.45) * 0.62);      // a storm dims the ground first, so the bright sheets read as wind
                        Over(o, lerp(half3(0.70, 0.575, 0.40), half3(0.80, 0.685, 0.50), c) * light, sheet * (0.06 + 0.64 * dust * dust) * saturate(dust * 5) * land);
                    }
                    UNITY_BRANCH if (fog > 0.01)
                    {
                        float a = EbbNoise(p * 0.0135 - scroll * 0.004 + t * 0.0006).r, b = EbbNoise(p * 0.036 - scroll * 0.011 + a * 0.12).r; float bank = smoothstep(0.78 - fog * 0.62, 1.08 - fog * 0.35, a * 0.68 + b * 0.36);
                        Over(o, half3(0.60, 0.66, 0.68) * light, bank * (0.28 + 0.46 * fog) + fog * 0.10);
                    }
                }
                else
                {
                    UNITY_BRANCH if (fog > 0.15) { float a = EbbNoise(p * 0.017 - scroll * 0.009 + 0.5).r; float2 v = i.screenUV * 2 - 1; Over(o, half3(0.62, 0.68, 0.70) * light, smoothstep(0.5, 0.95, a) * fog * 0.35 * (0.35 + 0.65 * saturate(dot(v, v)))); }
                    UNITY_BRANCH if (dust > 0.42)
                    {
                        float k = saturate((dust - 0.42) * 1.9); float2 v = i.screenUV * 2 - 1;
                        float g = EbbNoise(float2(q.x * 0.021 - s * 0.19, q.y * 0.40)).a * EbbNoise(float2(q.x * 0.013 - s * 0.14 + 0.5, q.y * 0.23)).a; float gust = EbbNoise(float2(q.x * 0.013 - s * 0.05, q.y * 0.03)).r;
                        Over(o, half3(0.98, 0.91, 0.78) * light, smoothstep(0.55, 0.95, g) * k * (0.10 + 0.6 * smoothstep(0.3, 0.8, gust))); Over(o, half3(0.50, 0.375, 0.24) * light, k * gust * (0.06 + 0.50 * saturate(dot(v, v) * 0.75)));
                    }
                    UNITY_BRANCH if (rain > 0.01)
                    {
                        float r = Rain(p, float2(0.36, 2.3), 30, 1, t) * 0.45 + Rain(p * 0.8 + 3, float2(0.34, 3.0), 36, 2, t) * 0.65; UNITY_BRANCH if (rain > 0.45) r += Rain(p * 0.6 + 9, float2(0.40, 4.0), 44, 3, t) * 0.9;
                        // Squalls: the rain comes over in curtains, thick and pale, with clearer air between them.
                        float2 sq = float2(q.x * 0.016 - s * 0.020 - t * 0.055, q.y * 0.0055 + t * 0.004); float curtain = smoothstep(0.36, 0.70, EbbNoise(sq).r * 0.68 + EbbNoise(sq * 2.7 + 0.4).r * 0.32); r *= 0.55 + 0.95 * curtain;
                        Over(o, half3(0.52, 0.60, 0.66) * (0.25 + 0.75 * light), curtain * rain * rain * 0.20);
                        Over(o, half3(0.70, 0.78, 0.84) * (0.35 + 0.65 * light), saturate(r) * (0.10 + 0.26 * rain)); Over(o, half3(0.30, 0.36, 0.42) * light, rain * 0.10 * EbbNoise(float2(p.x * 0.02 - s * 0.03, p.y * 0.012 + t * 0.05)).r);
                    }
                    o.rgb += _Flash * half3(0.75, 0.85, 1.0);
                }
                return o;
            }
            ENDHLSL
        }
    }
}
