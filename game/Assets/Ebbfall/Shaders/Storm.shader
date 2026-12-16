// A salt storm with a face: a wall of rolling dust taller than anything on the map, lit along its crest, dark at the foot.
// Everything behind the front is inside it, where you can see about as far as your own lamps. Kit.Storm.cs drives it.
Shader "Ebbfall/Storm"
{
    Properties { _Front ("Normal xy, distance, churn", Vector) = (0.78, -0.62, 0, 0) _Eye ("Eye xy, clear radius, inside", Vector) = (0, 0, 10, 1) }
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
            CBUFFER_START(UnityPerMaterial) float4 _Front, _Eye; CBUFFER_END

            EbbQuad vert(EbbQuadIn v)
            {
                EbbQuad o; o.positionCS = float4(v.positionOS.xy, UNITY_NEAR_CLIP_VALUE, 1); float4 w = mul(UNITY_MATRIX_I_VP, float4(v.positionOS.xy, 0.5, 1)); o.world = w.xy / w.w;
                float4 s = ComputeScreenPos(o.positionCS); o.screenUV = s.xy / s.w; return o;
            }
            void Over(inout half4 dst, half3 c, half a) { a = saturate(a); dst = half4(c * a + dst.rgb * (1 - a), a + dst.a * (1 - a)); }
            float Soft(float2 p, float lod) { return SAMPLE_TEXTURE2D_LOD(_EbbNoise, sampler_EbbNoise, p, lod).r; }

            // The tallest of the balls that make up this bit of cloud: xy its normal, z how solid it is here. A ball swells up as the front reaches its middle.
            float3 Balls(float2 p, float cell, float seed, float drift, float front, float ramp)
            {
                float2 n = _Front.xy, off = n * drift, c0 = floor((p - off) / cell); float best = -1e3; float3 r = 0;
                UNITY_UNROLL for (int j = -1; j <= 1; j++) UNITY_UNROLL for (int i = -1; i <= 1; i++)
                {
                    float2 k = c0 + float2(i, j), h = EbbHash22(k + seed * float2(17, 31)), g = EbbHash22(k + seed * float2(5, -3) + float2(91, 47)), c = (k + 0.5 + (h - 0.5) * 0.85) * cell + off;
                    float grow = saturate((front + _Front.z - dot(c, n) - (g.y - 0.5) * ramp * 0.45) / ramp); if (grow < 0.04) continue;
                    float rad = cell * 1.06 * (0.82 + 0.32 * g.x) * sqrt(grow) * (1 + 0.07 * sin(_Front.w * (0.7 + h.x) + h.y * 6.28)); float2 d = (p - c) / rad; float d2 = dot(d, d); if (d2 >= 1) continue;
                    float top = sqrt(1 - d2) * rad + g.x * cell * 0.35 - c.y * 0.02 * cell; if (top > best) { best = top; r.xy = d; } r.z = max(r.z, 1 - d2);
                }
                return r;
            }

            half4 frag(EbbQuad i) : SV_Target
            {
                float2 p = i.world; float t = _Front.w; float2 n = _Front.xy, m = float2(-n.y, n.x); float s = dot(p, n) - _Front.z; half4 o = 0;
                if (s > 13) return 0; half3 light = EbbLight(i.screenUV); float2 q = float2(s, dot(p, m)); float deep = saturate(-(s + 13) / 11);
                UNITY_BRANCH if (deep < 1)
                {
                    // The ground goes dark before it arrives, and the foot of it runs ahead in skirts.
                    Over(o, half3(0.10, 0.065, 0.035), 0.50 * smoothstep(13, 1, s)); float skirt = EbbNoise(float2(q.x * 0.020 - t * 0.020, q.y * 0.045)).r * 0.6 + EbbNoise(float2(q.x * 0.055 - t * 0.045, q.y * 0.11 + 0.3)).r * 0.4; Over(o, half3(0.60, 0.46, 0.29) * light, smoothstep(0.40, 0.85, skirt + (1.5 - s) * 0.05) * 0.62 * smoothstep(10, 2, s));
                    float2 wide = float2(Soft(p * 0.03 + float2(t * 0.01, 0), 1.5), Soft(p * 0.03 + float2(0.5, -t * 0.012), 1.5)) - 0.5, fine = float2(EbbNoise(p * 0.11 + float2(t * 0.02, 0)).r, EbbNoise(p * 0.11 + float2(0.5, -t * 0.03)).r) - 0.5;
                    UNITY_UNROLL for (int k = 0; k < 3; k++)
                    {
                        // Cell, front, ramp, warp; the nearest bank is the lowest, the smallest and the fastest.
                        float4 b = k == 0 ? float4(3.4, 4.2, 6, 1.8) : k == 1 ? float4(5.5, -0.5, 7, 2.4) : float4(8.5, -8, 9, 3.2); float drift = t * (k == 0 ? 2.0 : k == 1 ? 1.3 : 0.7); if (s > b.y + 6) continue;
                        float2 x = p + wide * b.w + fine * 0.55; float3 big = Balls(x, b.x, k + 1, drift, b.y, b.z), small = Balls(x + fine * 0.4, b.x * 0.38, k + 7, drift * 1.6, b.y + 1, b.z * 0.7); if (big.z <= 0) continue;
                        float d2 = saturate(dot(big.xy, big.xy)); float3 nn = normalize(float3(big.xy * 0.75 + small.xy * 0.55 + fine * 0.5, sqrt(1 - d2) * 0.8 + 0.35)); float lam = dot(nn, normalize(float3(0.30, 0.66, 0.62)));
                        float lit = saturate(saturate(lam * 0.85 + 0.12) * (0.45 + 0.55 * smoothstep(0, 0.5, 1 - sqrt(d2))) + fine.x * 0.10); half3 c = lerp(half3(0.17, 0.105, 0.06), half3(0.70, 0.50, 0.30), lit); c = lerp(c, half3(1.0, 0.80, 0.54), saturate(lit * 2.4 - 1.55));
                        Over(o, c * (k == 0 ? 0.74 : k == 1 ? 0.86 : 1.04) * 1.12 * light, smoothstep(0.02, k == 0 ? 0.6 : 0.34, big.z + fine.x * 0.25) * (k == 0 ? 0.8 : 0.98));
                    }
                }
                UNITY_BRANCH if (deep > 0)
                {
                    // Inside: long torn sheets going past, thicker the further from your own lamps.
                    float hole = smoothstep(_Eye.z * 0.50, _Eye.z * 1.30, length((p - _Eye.xy) * float2(1, 1.12)) + (Soft(p * 0.045 - n * t * 0.05, 2) - 0.5) * 7);
                    float a = EbbNoise(float2(q.x * 0.012 - t * 0.16, q.y * 0.040)).r, e = EbbNoise(float2(q.x * 0.031 - t * 0.36, q.y * 0.12 + 0.4) + a * 0.07).r, f = EbbNoise(float2(q.x * 0.05 - t * 0.62, q.y * 0.36)).r; float sheet = a * 0.45 + e * 0.35 + f * 0.20;
                    half4 air = 0; half3 c = lerp(half3(0.24, 0.165, 0.10), half3(0.78, 0.585, 0.37), smoothstep(0.22, 0.80, sheet)); Over(air, c * light, saturate(hole * (0.72 + 0.34 * sheet) + smoothstep(0.55, 0.85, sheet) * 0.26)); o = lerp(o, air, deep);
                }
                return o * _Eye.w;
            }
            ENDHLSL
        }
    }
}
