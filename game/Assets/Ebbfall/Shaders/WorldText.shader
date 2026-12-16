// Floating numbers and words: font alpha with a soft dark edge so they read on salt and on deep water alike.
Shader "Ebbfall/WorldText"
{
    Properties { _MainTex ("Font", 2D) = "white" {} }
    SubShader
    {
        Tags { "Queue" = "Transparent" "RenderType" = "Transparent" "RenderPipeline" = "UniversalPipeline" }
        Cull Off ZWrite Off Blend One OneMinusSrcAlpha
        Pass
        {
            Tags { "LightMode" = "Universal2D" }
            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex); float4 _MainTex_TexelSize;
            struct In { float3 pos : POSITION; half4 color : COLOR; float2 uv : TEXCOORD0; };
            struct Out { float4 pos : SV_POSITION; half4 color : COLOR; float2 uv : TEXCOORD0; };
            Out vert(In v) { Out o; o.pos = TransformObjectToHClip(v.pos); o.color = v.color; o.uv = v.uv; return o; }
            half A(float2 uv) { return SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, uv).a; }
            half4 frag(Out i) : SV_Target
            {
                float2 t = _MainTex_TexelSize.xy * 1.6; half f = A(i.uv), e = max(max(A(i.uv + t), A(i.uv - t)), max(A(i.uv + float2(t.x, -t.y)), A(i.uv + float2(-t.x, t.y)))); e = max(e, f);
                half3 c = lerp(half3(0.006, 0.013, 0.022), i.color.rgb, f); half a = max(f, e * 0.75) * i.color.a; return half4(c * a, a);
            }
            ENDHLSL
        }
    }
}
