// Ground marks. Quads are written once into a ring buffer; age and fading happen here, so a battlefield full of tracks costs no script time.
Shader "Ebbfall/FxDecal"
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
            struct In { float3 pos : POSITION; half4 color : COLOR; float2 uv : TEXCOORD0; float2 life : TEXCOORD1; };     // life: birth, duration
            struct Out { float4 pos : SV_POSITION; half4 color : COLOR; float2 uv : TEXCOORD0; float2 screenUV : TEXCOORD1; float2 world : TEXCOORD2; };
            Out vert(In v)
            {
                Out o; float age = (_EbbClock.x - v.life.x) / max(v.life.y, 0.01); float fade = saturate(age * v.life.y * 12) * saturate((1 - age) * 3); o.color = half4(pow(abs(v.color.rgb), 2.2), v.color.a * fade);
                o.pos = TransformWorldToHClip(fade > 0 ? v.pos : float3(-9999, -9999, 0)); o.uv = v.uv; o.world = v.pos.xy; float4 s = ComputeScreenPos(o.pos); o.screenUV = s.xy / s.w; return o;
            }
            half4 frag(Out i) : SV_Target
            {
                half4 t = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv); half a = t.a * i.color.a * (0.82 + 0.36 * EbbNoise(i.world * 0.21).r); a = saturate(a);
                return half4(sqrt(t.r) * i.color.rgb * EbbLight(i.screenUV) * a, a);
            }
            ENDHLSL
        }
    }
}
