// The seabed: six ground textures blended by weight and texture height, lit by a relief-aware sun, with painted cliffs.
Shader "Ebbfall/Terrain"
{
    Properties
    {
        _Silt ("Silt", 2D) = "gray" {} _Salt ("Salt", 2D) = "gray" {} _Cracked ("Cracked", 2D) = "gray" {} _Road ("Road", 2D) = "gray" {} _Rock ("Rock", 2D) = "gray" {} _Deck ("Deck", 2D) = "gray" {}
        _NormA ("Silt+salt normals", 2D) = "gray" {} _NormB ("Cracked+road normals", 2D) = "gray" {} _NormC ("Rock+deck normals", 2D) = "gray" {}
        _Splat ("Weights", 2D) = "black" {}
    }
    SubShader
    {
        Tags { "Queue" = "Transparent" "RenderType" = "Opaque" "RenderPipeline" = "UniversalPipeline" }
        Cull Off ZWrite Off Blend One Zero
        Pass
        {
            Tags { "LightMode" = "Universal2D" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex EbbQuadVertex
            #pragma fragment frag
            #pragma multi_compile _ USE_SHAPE_LIGHT_TYPE_0
            #pragma multi_compile _ USE_SHAPE_LIGHT_TYPE_1
            #include "EbbCommon.hlsl"
            TEXTURE2D(_Silt); SAMPLER(sampler_Silt); TEXTURE2D(_Salt); SAMPLER(sampler_Salt); TEXTURE2D(_Cracked); SAMPLER(sampler_Cracked);
            TEXTURE2D(_Road); SAMPLER(sampler_Road); TEXTURE2D(_Rock); SAMPLER(sampler_Rock); TEXTURE2D(_Deck); SAMPLER(sampler_Deck);
            TEXTURE2D(_NormA); SAMPLER(sampler_NormA); TEXTURE2D(_NormB); SAMPLER(sampler_NormB); TEXTURE2D(_NormC); SAMPLER(sampler_NormC);
            TEXTURE2D(_Splat); SAMPLER(sampler_Splat);
            static const float TILE = 1.0 / 12.0;

            // Two offset copies cross-faded by slow noise hide the 12 unit repeat without turning the baked light around.
            half3 Untile(TEXTURE2D_PARAM(tex, smp), float2 uv, float2 dx, float2 dy, float mixer)
            {
                half3 a = SAMPLE_TEXTURE2D_GRAD(tex, smp, uv, dx, dy).rgb;
                UNITY_BRANCH if (_EbbClock.w > 0.5) a = lerp(a, SAMPLE_TEXTURE2D_GRAD(tex, smp, uv * 0.83 + float2(0.37, 0.61), dx * 0.83, dy * 0.83).rgb, mixer);
                return a;
            }
            void Layer(inout half3 col, inout float total, half3 c, float w, float lift, float sharp) { float l = dot(c, half3(0.3, 0.5, 0.2)); float k = pow(max(0, w * (0.55 + l + lift)), sharp); col += c * k; total += k; }

            half4 frag(EbbQuad i) : SV_Target
            {
                float2 p = i.world, uv = p * TILE, dx = ddx(uv), dy = ddy(uv);
                float4 F = EbbField(p), S = EbbShade(p), W = SAMPLE_TEXTURE2D_LOD(_Splat, sampler_Splat, p * _EbbMap.xy, 0);
                UNITY_BRANCH if (S.b > 0.01) F = EbbFieldSmooth(p);
                float4 nLow = EbbNoise(p * 0.011), nMid = EbbNoise(p * 0.061 + 0.3), nFine = EbbNoise(p * 0.31);
                float mixer = smoothstep(0.35, 0.65, nMid.r), dither = (nFine.r - 0.5) * 0.5 + (nMid.r - 0.5) * 0.25;
                float cliff = S.b, deck = S.a, road = W.z, silt = saturate(1 - W.x - W.y - W.z - W.w - deck);

                // ---- surface colour
                half3 c = 0; float t = 1e-5; const float K = 5;
                UNITY_BRANCH if (silt > 0.01) Layer(c, t, Untile(TEXTURE2D_ARGS(_Silt, sampler_Silt), uv, dx, dy, mixer), silt, dither, K);
                UNITY_BRANCH if (W.x > 0.01) Layer(c, t, Untile(TEXTURE2D_ARGS(_Salt, sampler_Salt), uv, dx, dy, mixer), W.x, -dither * 0.8 - 0.22, K);
                UNITY_BRANCH if (W.y > 0.01) Layer(c, t, Untile(TEXTURE2D_ARGS(_Cracked, sampler_Cracked), uv, dx, dy, mixer), W.y, dither * 0.4, K);
                UNITY_BRANCH if (W.w > 0.01) Layer(c, t, Untile(TEXTURE2D_ARGS(_Rock, sampler_Rock), uv, dx, dy, mixer), W.w, 0.28 - dither * 0.6, K);
                UNITY_BRANCH if (W.z > 0.01) Layer(c, t, Untile(TEXTURE2D_ARGS(_Road, sampler_Road), uv, dx, dy, mixer), W.z, 0.15 + dither * 0.3, 8);
                c /= t;
                float3 dn = 0;
                UNITY_BRANCH if (_EbbClock.w > 0.5)
                {
                    float4 A = SAMPLE_TEXTURE2D_GRAD(_NormA, sampler_NormA, uv, dx, dy) * 2 - 1, B = SAMPLE_TEXTURE2D_GRAD(_NormB, sampler_NormB, uv, dx, dy) * 2 - 1, C = SAMPLE_TEXTURE2D_GRAD(_NormC, sampler_NormC, uv, dx, dy) * 2 - 1;
                    dn.xy = A.xy * silt + A.zw * W.x + B.xy * W.y + B.zw * W.z + C.xy * W.w + C.zw * deck;
                }
                // Wind lays silt across the roads and worries their edges.
                float drift = smoothstep(0.52, 0.78, nMid.r * 0.6 + nFine.r * 0.4) * road; half3 siltTint = half3(0.50, 0.40, 0.27);
                c = lerp(c, siltTint * (0.75 + 0.5 * nFine.r), drift * 0.45);
                c *= 1 - 0.28 * smoothstep(0.25, 0.5, road) * smoothstep(0.85, 0.5, road);

                // Large patches of warmer and cooler ground stop a wide view reading as one swatch.
                float tone = nLow.r - 0.5; c *= 1 + tone * 0.34; c = lerp(c, c * half3(1.10, 0.97, 0.84), saturate(tone * 1.8) * 0.8); c = lerp(c, c * half3(0.88, 0.99, 1.06), saturate(-tone * 1.8) * 0.8);
                c *= 0.90 + 0.2 * nMid.r;

                float slope = length(F.yz);
                // Old tidelines: every season the sea dwindled it left a ring of salt.
                float ringH = F.x * 3.1 + (nMid.r - 0.5) * 0.9, ring = abs(frac(ringH) - 0.5) * 2; float ringMask = smoothstep(0.015, 0.06, slope) * smoothstep(0.5, 0.2, slope) * saturate(silt + W.y) * (1 - road);
                c = lerp(c, half3(0.80, 0.74, 0.62), smoothstep(0.82, 0.99, ring) * ringMask * 0.30 * smoothstep(0.3, 0.65, nFine.r + nLow.r * 0.4));
                c *= lerp(0.86, 1, S.g);

                // ---- cliffs: layered rock, a pale broken brow, rubble at the foot
                float3 n = float3(-F.yz * 1.25, 1); n.xy += dn.xy * 0.75; float brow = 0;
                UNITY_BRANCH if (cliff > 0.01)
                {
                    float up = F.w; float2 wide = float2(EbbField(p + float2(0.7, 0)).r - EbbField(p - float2(0.7, 0)).r, EbbField(p + float2(0, 0.7)).r - EbbField(p - float2(0, 0.7)).r); float2 g = wide / max(length(wide), 1e-3);
                    // Fractures: fine noise smeared down the fall line.
                    float crack = 0; UNITY_UNROLL for (int k = -3; k <= 3; k++) crack += EbbNoise((p + g * k * 0.22) * float2(0.62, 0.62)).r; crack /= 7;
                    float v = F.x * 0.62 + (nLow.r - 0.5) * 1.2 + (nMid.r - 0.5) * 0.30 + (crack - 0.5) * 0.22;
                    float band = EbbNoise(float2(v * 0.30, 0.37)).r, seam = EbbNoise(float2(v * 1.15, 0.81)).r;
                    half3 rock = lerp(half3(0.20, 0.140, 0.102), half3(0.52, 0.375, 0.245), smoothstep(0.2, 0.8, band)); rock = lerp(rock, half3(0.66, 0.565, 0.43), smoothstep(0.66, 0.86, seam) * 0.75); rock *= 1 - 0.55 * smoothstep(0.34, 0.14, seam);
                    half3 grit = Untile(TEXTURE2D_ARGS(_Rock, sampler_Rock), uv * 1.9, dx * 1.9, dy * 1.9, mixer); rock *= 0.55 + 4.0 * dot(grit, 0.333);
                    rock *= lerp(0.50, 1.22, smoothstep(0.30, 0.66, crack));
                    float face = smoothstep(0.05, 0.16, up + (nFine.r - 0.5) * 0.12) * smoothstep(1.0, 0.93, up + (nFine.r - 0.5) * 0.05); c = lerp(c, rock, face * saturate(cliff * 1.8));
                    // Rubble: the foot of the face breaks up into blocks half buried in silt.
                    float block = EbbNoise(p * 0.27 + 0.11).g; float foot = smoothstep(0.015, 0.07, up) * smoothstep(0.30, 0.12, up) * cliff; c = lerp(c, rock * half3(1.12, 1.08, 1.0), foot * smoothstep(0.30, 0.12, block) * 0.75); c *= 1 - foot * smoothstep(0.35, 0.8, block) * 0.45;
                    brow = smoothstep(0.86, 0.95, up) * smoothstep(1.005, 0.965, up) * cliff; float under = smoothstep(0.62, 0.80, up) * smoothstep(0.90, 0.83, up) * cliff;
                    c = lerp(c, half3(0.74, 0.65, 0.50) * (0.75 + 0.5 * nFine.r), brow * 0.75); c *= 1 - 0.42 * under;
                }

                // ---- decks sit above the ground: crisp edge, shadow thrown down-right
                UNITY_BRANCH if (deck > 0.01 || EbbShade(p + EBB_SUN_GROUND * 0.55).a > 0.3)
                {
                    float over = smoothstep(0.46, 0.54, deck), cast = smoothstep(0.35, 0.6, EbbShade(p + EBB_SUN_GROUND * 0.6).a) * (1 - over);
                    half3 d = SAMPLE_TEXTURE2D_GRAD(_Deck, sampler_Deck, uv, dx, dy).rgb * (0.92 + 0.2 * nMid.r);
                    d *= 1 - 0.55 * smoothstep(0.64, 0.54, deck); d += 0.12 * smoothstep(0.60, 0.66, deck) * smoothstep(0.74, 0.66, deck);
                    c = lerp(c * (1 - 0.62 * cast), d, over); n.xy *= 1 - 0.6 * over;
                }

                // ---- wet margin and rain
                float above = F.x - _EbbWater.x - (nFine.r - 0.5) * 0.07, wet = smoothstep(0.34 + _EbbWater.z * 0.25, 0.02, above) * step(0.5, _EbbMap.z);
                // Wash line: where the last wave turned back the sand is dark and shining, with a thread of dried scum along the top of it.
                float shore = above / max(slope, 0.10), lap = (nMid.r - 0.5) * 1.1, sheen = step(0.5, _EbbMap.z) * smoothstep(1.5, 0.15, shore + lap) * smoothstep(0.5, 0.2, above), scum = step(0.5, _EbbMap.z) * smoothstep(0.16, 0.02, abs(shore + lap - 1.75)) * smoothstep(0.45, 0.7, nFine.b + nMid.b * 0.4) * smoothstep(0.5, 0.25, above);
                wet = max(wet, sheen); c = lerp(c, half3(0.78, 0.76, 0.70), scum * 0.4);
                float rain = _EbbWeather.x; float soak = max(wet, saturate(rain * 1.4) * 0.52); half lum = dot(c, half3(0.3, 0.59, 0.11));
                c = lerp(c, max(0, lerp(lum.xxx, c, 1.35)) * half3(0.50, 0.49, 0.50), soak);
                float stand = nMid.r * 0.55 + nLow.r * 0.3 + nFine.r * 0.06 + (1 - S.g) * 0.5 + 0.082, puddle = saturate(rain * 1.5) * smoothstep(0.568, 0.600, stand) * (1 - cliff) * (1 - deck);

                // ---- light
                float3 N = normalize(n); float lambert = saturate(dot(N, EBB_SUN)) / EBB_SUN.z; float sun = _EbbWeather.w;
                float direct = min(lambert, 1.75) * S.r; float occ = S.g;
                half3 sky = half3(0.40, 0.445, 0.52) * lerp(0.55, 1, occ), key = half3(0.60, 0.555, 0.48);
                half3 light = lerp(occ.xxx * (0.72 + 0.28 * saturate(lambert)), sky + key * direct, sun);
                c *= light;
                float3 h3 = normalize(EBB_SUN + float3(0, 0.25, 1)); float gloss = pow(saturate(dot(N, h3)), 48) * (soak * 0.30 + puddle * 0.2) * S.r; c += gloss * half3(1, 0.95, 0.85); c = lerp(c, lerp(half3(0.16, 0.22, 0.29), half3(0.44, 0.52, 0.57), sun) * (0.75 + 0.5 * nLow.r), sheen * (0.16 + 0.12 * saturate(N.y * 2)) * (1 - cliff));
                UNITY_BRANCH if (puddle > 0.01)
                {
                    // Standing water: clear over the silt at the rim, dark where it is deep, broken cloud lying in it and a ring for every drop.
                    float3 rp = EbbRipples(p * 1.4, _EbbClock.x * 1.2); float2 q = p + rp.xy * 1.6, go = _EbbClock.yz * 0.003; float deep = smoothstep(0.575, 0.70, stand);
                    float cloud = saturate((EbbNoise(q * float2(0.026, 0.041) - go).r * 0.42 + EbbNoise(q * float2(0.075, 0.125) - go * 2.2).r * 0.36 + EbbNoise(q * float2(0.21, 0.34) - go * 4).r * 0.22 - 0.45) * 3.4);
                    half3 pool = lerp(c * half3(0.46, 0.49, 0.52), half3(0.088, 0.114, 0.136), 0.25 + 0.5 * deep) + cloud * (0.45 + 0.55 * deep) * half3(0.163, 0.184, 0.197) + rp.z * 0.26; c = lerp(c, pool, puddle * 0.94);
                }
                // Drops strike everywhere, not only where water stands.
                UNITY_BRANCH if (rain > 0.2) c += EbbRipples(p * 2.3 + 5.1, _EbbClock.x * 1.9).z * rain * 0.07 * (1 - puddle) + pow(saturate(dot(N, normalize(float3(-0.20, 0.34, 1)))), 26) * rain * half3(0.07, 0.085, 0.10);
                return half4(c * EbbLight(i.screenUV), 1);
            }
            ENDHLSL
        }
    }
}
