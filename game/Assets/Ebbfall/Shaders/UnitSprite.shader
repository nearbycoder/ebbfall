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
            struct Varyings { COMMON_2D_LIT_OUTPUTS half4 color : COLOR; float3 world : TEXCOORD4; };
            #include "Packages/com.unity.render-pipelines.universal/Shaders/2D/Include/Lit2DCommon.hlsl"
            #include "EbbFill.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _Color, _FlashColor, _TintColor, _WaterColor, _RimColor; float4 _Fx, _MainTex_TexelSize;
            CBUFFER_END

            Varyings Vert(Attributes input)
            {
                SetUpSpriteInstanceProperties();
                input.positionOS = UnityFlipSprite(input.positionOS, unity_SpriteProps.xy);
                Varyings o = CommonLitVertex(input);
                o.color = input.color * _Color * unity_SpriteColor; o.world = float3(TransformObjectToWorld(input.positionOS).xy, UNITY_MATRIX_M._m03); return o;
            }
            half4 Frag(Varyings i) : SV_Target
            {
                // A breath of team colour on the sunlit rim, enough to lift a machine off the ground without drawing a line round it. Goes in before lighting, so it dims at night like everything else.
                half4 main = i.color * SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv); float2 px = _MainTex_TexelSize.xy * 1.5;
                half near = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv + float2(-px.x, px.y)).a;
                main.rgb = EbbFill(main.rgb, 0.75);
                half edge = saturate(1 - near) * 0.55; edge *= saturate(main.a * 4 - 3); // not on smoke stains and other soft edges
                main.rgb += _RimColor.rgb * (edge * _RimColor.a * (1 - 0.5 * main.rgb));
                SurfaceData2D surface; InputData2D data; InitializeSurfaceData(main.rgb, main.a, half4(1, 1, 1, 1), half3(0, 0, 1), surface); InitializeInputData(i.uv, i.lightingUV, data); half4 c = CombinedShapeLightShared(surface, data);
                // Tints recolour the machine but keep its light and shade, so it never turns into a flat cut-out.
                c.rgb = lerp(c.rgb, _TintColor.rgb * (dot(c.rgb, half3(0.3, 0.59, 0.11)) * 1.55 + 0.08), _TintColor.a);
                c.rgb = lerp(c.rgb, _FlashColor.rgb * (dot(c.rgb, half3(0.3, 0.59, 0.11)) * 2.6 + 0.3), saturate(_Fx.x));
                // The sea meets the hull along the curve of its near side (half width in _Fx.w) and laps at it unevenly; what lies below sinks into the water colour.
                float x = i.world.x, t = _Time.y, off = saturate(abs(x - i.world.z) / max(_Fx.w * 1.3, 0.2)); float lap = sin(x * 2.3 + t * 1.1) * 0.034 + sin(x * 5.3 - t * 1.7) * 0.022 + sin(x * 12.1 + t * 2.6) * 0.010;
                float d = _Fx.y + _Fx.w * 0.62 * (1 - sqrt(1 - off * off)) - i.world.y + lap; half under = saturate(d * 5) * _Fx.z;
                half3 wet = lerp(c.rgb, _WaterColor.rgb, 0.72); half lum = dot(c.rgb, half3(0.3, 0.59, 0.11)); c.rgb = lerp(c.rgb, wet, under); c.a *= 1 - saturate(d * 2.0) * _Fx.z;
                c.rgb *= 1 - 0.30 * saturate(1 + d * 3.5) * (1 - under) * _Fx.z;       // the wet band above
                half lace = saturate(0.35 + 0.8 * sin(x * 3.1 + t * 0.7) * sin(x * 7.7 - t * 1.3 + 1)); c.rgb = lerp(c.rgb, half3(0.62, 0.68, 0.67) * (0.35 + 1.6 * lum), smoothstep(0.075, 0.0, abs(d - 0.03)) * lace * 0.55 * _Fx.z);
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
