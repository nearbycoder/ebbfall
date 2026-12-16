// Every airborne effect. Premultiplied, so fire (adds light) and smoke (covers) share one draw call in the right order.
// Atlas channels: r lit surface, g heat, a opacity. See art-src/fx/atlas.py.
Shader "Ebbfall/FxParticle"
{
    Properties { _MainTex ("Atlas", 2D) = "black" {} }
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
            TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
            struct In { float3 pos : POSITION; half4 color : COLOR; float4 uv : TEXCOORD0; float4 k : TEXCOORD1; };        // uv: this frame, next frame. k: blend, gain/8, additive, lit
            struct Out { float4 pos : SV_POSITION; half4 color : COLOR; float4 uv : TEXCOORD0; float4 k : TEXCOORD1; float4 screenUV : TEXCOORD2; };
            Out vert(In v, uint id : SV_VertexID)
            {
                Out o; o.pos = TransformWorldToHClip(v.pos); o.color = half4(pow(abs(v.color.rgb), 2.2), v.color.a); o.uv = v.uv; o.k = v.k * float4(1, 8, 1, 1); float4 s = ComputeScreenPos(o.pos); o.screenUV = float4(s.xy / s.w, (id & 3) < 2 ? -1 : 1, ((id + 1) & 3) < 2 ? -1 : 1); return o;      // zw: where in the picture we are
            }
            // Ember red, orange, amber, warm white. Green stays well under red until the very top, or clipping turns the core lemon yellow.
            half3 Fire(half g) { return half3(pow(saturate(g * 2.1), 1.35), 0.84 * pow(saturate(g * 1.26 - 0.06), 1.6), pow(saturate(g * 1.7 - 0.84), 1.35)) * (1 + 0.45 * g * g); }
            half4 frag(Out i) : SV_Target
            {
                half4 t = lerp(SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv.xy), SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv.zw), i.k.x);
                t.rg = sqrt(t.rg); half a = t.a * i.color.a, add = i.k.z;
                half3 body = t.r * 1.42 * i.color.rgb * lerp(half3(1, 1, 1), EbbLight(i.screenUV.xy), i.k.w) * (1 + add * i.k.y);
                // A young fireball is lit from inside: past the usual gain a soft core swallows the folds and only the rim keeps its crust. Lit things only, so flares and muzzle flashes stay as drawn.
                half young = saturate((i.k.y - 1.5) * 0.42) * i.k.w, core = smoothstep(0.62, 0.05, length(i.screenUV.zw - float2(0, -0.20)));
                half3 fire = Fire(saturate(t.g * (0.55 + 0.38 * min(i.k.y, 3)) + core * young * (0.35 + 0.55 * t.r) + young * 0.24 * smoothstep(0.05, 0.6, t.a))) * min(i.k.y, 3) / max(i.k.y, 0.01) * smoothstep(0.0, 0.10, t.a) * i.k.y * i.color.a * (1 - add);
                return half4(body * a + fire, a * (1 - add));
            }
            ENDHLSL
        }
    }
}
