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
            struct Out { float4 pos : SV_POSITION; half4 color : COLOR; float4 uv : TEXCOORD0; float4 k : TEXCOORD1; float2 screenUV : TEXCOORD2; };
            Out vert(In v) { Out o; o.pos = TransformWorldToHClip(v.pos); o.color = half4(pow(abs(v.color.rgb), 2.2), v.color.a); o.uv = v.uv; o.k = v.k * float4(1, 8, 1, 1); float4 s = ComputeScreenPos(o.pos); o.screenUV = s.xy / s.w; return o; }
            // Ember red, orange, amber, warm white. Green stays well under red until the very top, or clipping turns the core lemon yellow.
            half3 Fire(half g) { return half3(pow(saturate(g * 2.1), 1.35), 0.98 * pow(saturate(g * 1.28 - 0.05), 1.55), pow(saturate(g * 1.7 - 0.88), 1.5)) * (1 + 0.45 * g * g); }
            half4 frag(Out i) : SV_Target
            {
                half4 t = lerp(SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv.xy), SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv.zw), i.k.x);
                t.rg = sqrt(t.rg); half a = t.a * i.color.a, add = i.k.z;
                half3 body = t.r * 1.42 * i.color.rgb * lerp(half3(1, 1, 1), EbbLight(i.screenUV), i.k.w) * (1 + add * i.k.y);
                half3 fire = Fire(t.g) * smoothstep(0.0, 0.10, t.a) * i.k.y * i.color.a * (1 - add);
                return half4(body * a + fire, a * (1 - add));
            }
            ENDHLSL
        }
    }
}
