// Unlit sprites owned by the combat code: tracers, flames, lamps, rings, warning markers. Additive or alpha blended by material.
Shader "Ebbfall/UnitGlow"
{
    Properties
    {
        [PerRendererData] _MainTex("Sprite", 2D) = "white" {}
        _Color("Tint", Color) = (1,1,1,1)
        _Boost("HDR boost", Float) = 1
        [Enum(UnityEngine.Rendering.BlendMode)] _Dst("Destination blend", Float) = 10
        [HideInInspector] _RendererColor("RendererColor", Color) = (1,1,1,1)
    }
    SubShader
    {
        Tags { "Queue" = "Transparent" "RenderType" = "Transparent" "RenderPipeline" = "UniversalPipeline" }
        Blend SrcAlpha [_Dst], One [_Dst]
        Cull Off ZWrite Off
        Pass
        {
            HLSLPROGRAM
            #include "Packages/com.unity.render-pipelines.universal/Shaders/2D/Include/Core2D.hlsl"
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_instancing
            struct Attributes { COMMON_2D_INPUTS half4 color : COLOR; };
            struct Varyings { COMMON_2D_OUTPUTS half4 color : COLOR; };
            #include "Packages/com.unity.render-pipelines.universal/Shaders/2D/Include/2DCommon.hlsl"
            CBUFFER_START(UnityPerMaterial)
                half4 _Color; float _Boost, _Dst;
            CBUFFER_END
            Varyings Vert(Attributes input)
            {
                SetUpSpriteInstanceProperties(); input.positionOS = UnityFlipSprite(input.positionOS, unity_SpriteProps.xy);
                Varyings o = CommonUnlitVertex(input); o.color = input.color * _Color * unity_SpriteColor; return o;
            }
            half4 Frag(Varyings i) : SV_Target { half4 c = CommonUnlitFragment(i, i.color); c.rgb *= _Boost; return c; }
            ENDHLSL
        }
    }
}
