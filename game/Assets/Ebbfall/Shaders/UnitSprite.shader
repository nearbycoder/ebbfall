// Vehicle sprites: lit by URP 2D lights, with a hit flash, a colour tint, heat glow for wrecks and a waterline that hides
// whatever is below the surface. Per-unit values arrive through a property block only while they are in use, so idle units still batch.
Shader "Ebbfall/UnitSprite"
{
    Properties
    {
        [PerRendererData] _MainTex("Sprite", 2D) = "white" {}
        _MaskTex("Mask", 2D) = "white" {}
        _NormalMap("Normal Map", 2D) = "bump" {}
        _Color("Tint", Color) = (1,1,1,1)
        _FlashColor("Flash colour", Color) = (1,0.93,0.8,1)
        _TintColor("Overlay tint (a = strength)", Color) = (0,0,0,0)
        _WaterColor("Waterline colour", Color) = (0.12,0.42,0.42,1)
        _RimColor("Edge light (a = strength)", Color) = (0,0,0,0)
        _Fx("flash, waterline Y, waterline on, lift", Vector) = (0,0,0,0)
        [HideInInspector] _RendererColor("RendererColor", Color) = (1,1,1,1)
    }
    SubShader
    {
        Tags { "Queue" = "Transparent" "RenderType" = "Transparent" "RenderPipeline" = "UniversalPipeline" }
        Blend SrcAlpha OneMinusSrcAlpha, One OneMinusSrcAlpha
        Cull Off ZWrite Off

        Pass
        {
            Tags { "LightMode" = "Universal2D" }
            HLSLPROGRAM
            #include "Packages/com.unity.render-pipelines.universal/Shaders/2D/Include/Core2D.hlsl"
            #pragma vertex Vert
            #pragma fragment Frag
            #include_with_pragmas "Packages/com.unity.render-pipelines.universal/Shaders/2D/Include/ShapeLightShared.hlsl"
            #pragma multi_compile_instancing

            struct Attributes { COMMON_2D_INPUTS half4 color : COLOR; };
            struct Varyings { COMMON_2D_LIT_OUTPUTS half4 color : COLOR; float2 world : TEXCOORD4; };
            #include "Packages/com.unity.render-pipelines.universal/Shaders/2D/Include/Lit2DCommon.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _Color, _FlashColor, _TintColor, _WaterColor, _RimColor; float4 _Fx, _MainTex_TexelSize;
            CBUFFER_END

            Varyings Vert(Attributes input)
            {
                SetUpSpriteInstanceProperties();
                input.positionOS = UnityFlipSprite(input.positionOS, unity_SpriteProps.xy);
                Varyings o = CommonLitVertex(input);
                o.color = input.color * _Color * unity_SpriteColor; o.world = TransformObjectToWorld(input.positionOS).xy; return o;
            }
            half4 Frag(Varyings i) : SV_Target
            {
                // Edge light in the team colour, strongest on the sunlit side. Goes in before lighting, so it dims at night like everything else.
                half4 main = i.color * SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv); float2 px = _MainTex_TexelSize.xy * 1.5;
                half4 near = half4(SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv + float2(-px.x, px.y)).a, SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv + px).a, SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv - px).a, SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv + float2(px.x, -px.y)).a);
                half edge = saturate(1 - near.x) + 0.3 * saturate(1 - min(near.y, min(near.z, near.w))); edge *= saturate(main.a * 4 - 3); // not on smoke stains and other soft edges
                main.rgb += _RimColor.rgb * (edge * _RimColor.a * (1 - 0.5 * main.rgb));
                SurfaceData2D surface; InputData2D data; InitializeSurfaceData(main.rgb, main.a, half4(1, 1, 1, 1), half3(0, 0, 1), surface); InitializeInputData(i.uv, i.lightingUV, data); half4 c = CombinedShapeLightShared(surface, data);
                // Tints recolour the machine but keep its light and shade, so it never turns into a flat cut-out.
                c.rgb = lerp(c.rgb, _TintColor.rgb * (dot(c.rgb, half3(0.3, 0.59, 0.11)) * 1.55 + 0.08), _TintColor.a);
                c.rgb = lerp(c.rgb, _FlashColor.rgb * 1.5, saturate(_Fx.x));
                // Below the waterline the hull fades into the water colour; a thin bright line marks the surface.
                float d = _Fx.y - i.world.y + sin(i.world.x * 9 + _Time.y * 3) * 0.035; half under = saturate(d * 7) * _Fx.z;
                c.rgb = lerp(c.rgb, _WaterColor.rgb, under * 0.72); c.a *= 1 - saturate(d * 2.4) * _Fx.z;
                c.rgb += saturate(1 - abs(d) * 16) * _Fx.z * 0.45;
                return c;
            }
            ENDHLSL
        }
        Pass
        {
            Tags { "LightMode" = "UniversalForward" }
            HLSLPROGRAM
            #include "Packages/com.unity.render-pipelines.universal/Shaders/2D/Include/Core2D.hlsl"
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_instancing
            struct Attributes { COMMON_2D_INPUTS half4 color : COLOR; };
            struct Varyings { COMMON_2D_OUTPUTS half4 color : COLOR; };
            #include "Packages/com.unity.render-pipelines.universal/Shaders/2D/Include/2DCommon.hlsl"
            CBUFFER_START(UnityPerMaterial)
                half4 _Color, _FlashColor, _TintColor, _WaterColor, _RimColor; float4 _Fx, _MainTex_TexelSize;
            CBUFFER_END
            Varyings Vert(Attributes input)
            {
                SetUpSpriteInstanceProperties(); input.positionOS = UnityFlipSprite(input.positionOS, unity_SpriteProps.xy);
                Varyings o = CommonUnlitVertex(input); o.color = input.color * _Color * unity_SpriteColor; return o;
            }
            half4 Frag(Varyings i) : SV_Target { return CommonUnlitFragment(i, i.color); }
            ENDHLSL
        }
    }
}
