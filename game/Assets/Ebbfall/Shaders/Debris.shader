// Broken pieces of machines and buildings (FX/DebrisField.cs). One mesh per source picture: each piece carries its shadow, its cut edge
// and its face. Positions are already in the world; the sea swallows whatever lies lower than its surface.
Shader "Ebbfall/Debris"
{
    Properties { _MainTex ("Picture the pieces were cut from", 2D) = "white" {} _Grain ("World size of the whole picture", Vector) = (4, 4, 0, 0) _Base ("Plain plate", Color) = (0.4, 0.3, 0.2, 1) _Back ("Underside", Color) = (0.3, 0.2, 0.1, 1) }
    SubShader
    {
        Tags { "Queue" = "Transparent" "RenderType" = "Transparent" "RenderPipeline" = "UniversalPipeline" }
        Cull Off ZWrite Off Blend One OneMinusSrcAlpha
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
            TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex); float4 _Grain; half4 _Base, _Back;
            // uv.z: 0 shadow, 1 face, 2 cut edge, 3 the back of the plate, plus 0.4 at the rim. uv.w: height above the ground, below zero when it floats free of the sea bed.
            struct In { float3 pos : POSITION; half4 color : COLOR; float4 uv : TEXCOORD0; };
            struct Out { float4 pos : SV_POSITION; half4 color : COLOR; float4 uv : TEXCOORD0; float3 screen : TEXCOORD1; };
            Out vert(In v)
            {
                Out o; o.pos = TransformWorldToHClip(v.pos); o.color = v.color; o.uv = v.uv; float4 s = ComputeScreenPos(o.pos); o.screen.xy = s.xy / s.w;
                o.screen.z = _EbbMap.z > 0 && v.uv.w >= 0 ? max(0, _EbbWater.x - EbbField(v.pos.xy).r - v.uv.w) : 0; return o;
            }
            half4 frag(Out i) : SV_Target
            {
                float kind = floor(i.uv.z + 0.02), rim = saturate((i.uv.z - kind) * 2.5); float2 g = i.uv.xy * _Grain.xy; float4 n = EbbNoise(g * 0.55), f = EbbNoise(g * 1.7 + 0.37);
                // Torn, not cut: the outline is eaten by noise, the shadow and the edge below by the same bites.
                float bite = (n.r - 0.42) * 0.55 + (f.r - 0.5) * 0.34; half a = saturate((1 - rim - max(0, bite) * 0.62) / max(fwidth(rim), 1e-3) + 0.5) * i.color.a; half4 t = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv.xy); a *= saturate(t.a * 1.6 - 0.3);
                if (kind < 0.5) { half k = a * (0.24 + 0.36 * _EbbWeather.w) * exp(-i.screen.z * 3); return half4(half3(0.020, 0.030, 0.055) * k, k); }
                half3 c, light = EbbLight(i.screen.xy); half lum = dot(t.rgb, half3(0.3, 0.59, 0.11)), mottle = 0.62 + 0.76 * f.r;
                // The picture holds the machine's own deep shadows; a loose plate has none, so those parts show plain scorched metal.
                if (kind < 1.5) { c = lerp(_Base.rgb * 0.55 * mottle, t.rgb, lerp(1, smoothstep(0.02, 0.13, lum) * 0.85, _Grain.z)) * i.color.rgb * 2; c *= 1 - 0.55 * _Grain.z * smoothstep(0.35, 0.95, rim + (n.r - 0.5) * 0.9); }
                else if (kind < 2.5) c = i.color.rgb * mottle;
                else { c = lerp(_Back.rgb * 0.5, _Back.rgb * half3(1.35, 1.0, 0.78), smoothstep(0.38, 0.66, n.r * 0.6 + f.r * 0.4)) * mottle * i.color.rgb * 2; c = lerp(c, half3(0.035, 0.033, 0.032), smoothstep(0.45, 0.75, EbbNoise(g * 0.23 + 0.6).r) * 0.6); }
                c *= light; half sub = saturate(i.screen.z * 8), gone = 1 - exp(-i.screen.z * 2.6); c = lerp(c, _EbbWaterDeep.rgb * light * 0.8, sub * (0.22 + 0.5 * gone)); a *= 1 - sub * gone * 0.95;
                return half4(c * a, a);
            }
            ENDHLSL
        }
    }
}
