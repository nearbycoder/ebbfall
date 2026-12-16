// The name of a mission painted on the sea bed, and the wave that takes it away again. One mesh: letters, the stain under them, and the stretch of beach the
// wave runs over. Built by HudTitle.cs; _Wave moves it.
Shader "Ebbfall/GroundTitle"
{
    Properties { _Letters ("", 2D) = "black" {} }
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
            TEXTURE2D(_Letters); SAMPLER(sampler_Letters); float4 _Wave, _Box; float _In;      // _Wave: where the front is (world y), how far it has reached, wetness, seconds
            struct In { float3 pos : POSITION; half4 color : COLOR; float2 uv : TEXCOORD0; float4 kind : TEXCOORD1; };     // kind: 0 paint, 1 stain, 2 beach; spread of the distance field
            struct Out { float4 pos : SV_POSITION; half4 color : COLOR; float2 uv : TEXCOORD0; float2 screenUV : TEXCOORD1; float2 world : TEXCOORD2; float2 kind : TEXCOORD3; };
            Out vert(In v) { Out o; float3 w = TransformObjectToWorld(v.pos); o.pos = TransformWorldToHClip(w); o.world = w.xy; o.uv = v.uv; o.kind = v.kind.xy; o.color = half4(pow(abs(v.color.rgb), 2.2), v.color.a); float4 s = ComputeScreenPos(o.pos); o.screenUV = s.xy / s.w; return o; }

            // How far the water's edge runs ahead or lags at this x: tongues of different sizes, drifting a little as it moves.
            float Tongue(float x, float t) { return sin(x * 0.31 + 1.3 + t * 0.25) * 0.85 + sin(x * 0.83 - t * 0.4) * 0.40 + (EbbNoise(float2(x * 0.031, 0.37 + t * 0.006)).r - 0.5) * 2.6 ; }

            half4 frag(Out i) : SV_Target
            {
                float t = _Wave.w; float4 n = EbbNoise(i.world * 0.11), f = EbbNoise(i.world * 0.43 + 0.3); float tongue = Tongue(i.world.x, t) + (EbbNoise(i.world * 0.13 + float2(0.2, t * 0.01)).r - 0.5) * 1.5; half3 light = EbbLight(i.screenUV);
                [branch] if (i.kind.x < 1.5)
                {
                    float gone = _Wave.y + tongue - i.world.y + (f.r - 0.5) * 1.4, keep = saturate(1 - gone * 0.75 - (gone > 0 ? n.b * 0.35 : 0)) * step(gone, 2.4); float shown = saturate((_In - i.world.x - (f.r - 0.5) * 2.2) * 1.4);
                    if (i.kind.x < 0.5)
                    {
                        float sd = (SAMPLE_TEXTURE2D(_Letters, sampler_Letters, i.uv).r - 0.5) * 2 * i.kind.y, w = max(fwidth(sd), 1e-3), face = saturate(sd / w + 0.5);
                        // Old road paint: worn through where the sand is coarse, thin along one edge.
                        float edge = saturate(1 - sd / max(w * 3, 1.0)), flake = saturate((n.a * 0.55 + f.r * 0.75 + n.r * 0.35 - 0.50 - edge * 0.22) * 5 + 0.5); float a = face * lerp(0.30, 1, flake) * keep * shown * i.color.a;
                        return half4(i.color.rgb * (0.80 + 0.35 * f.g) * max(light, 0.62) * a, a);
                    }
                    float g = SAMPLE_TEXTURE2D(_Letters, sampler_Letters, i.uv).g, a = saturate(0.72 * smoothstep(0.50, 0.98, g) + 0.30 * g * g) * keep * shown * i.color.a * 0.92; return half4(half3(0.016, 0.012, 0.009) * a, a);
                }
                float soft = saturate((_Box.y + 46 - i.world.x) * 0.1) * saturate((i.world.x - _Box.x + 46) * 0.1) * saturate((i.world.y - (_Box.z - 24)) * 0.10);
                float d = _Wave.x + tongue - i.world.y, was = _Wave.y + tongue - i.world.y; float4 c = 0;
                // Wet sand behind it, darkest where the water has only just left.
                float wet = saturate(was * 1.6) * _Wave.z; c = float4(float3(0.020, 0.017, 0.013), 1) * wet * 0.42; c.rgb += wet * float3(0.10, 0.11, 0.10) * smoothstep(0.62, 0.9, n.g) * 0.35 * light;
                float lace = EbbNoise(i.world * float2(0.21, 0.26) + float2(t * 0.02, -t * 0.05)).b, lace2 = EbbNoise(i.world * 0.55 + float2(-t * 0.03, t * 0.04)).b;
                if (d > -0.2)
                {
                    float deep = saturate(d / 9), sheet = saturate(d * 2.2); float3 water = lerp(float3(0.115, 0.125, 0.090), float3(0.030, 0.062, 0.058), smoothstep(0, 1, deep)); water += EbbNoise(i.world * 0.30 + float2(t * 0.06, t * 0.10)).g * float3(0.16, 0.18, 0.14) * (1 - deep * 0.6);
                    float cover = sheet * lerp(0.50, 0.86, deep); c = c * (1 - cover) + float4(water * light, 1) * cover;
                    // Foam: a solid lip at the edge, then rags of it trailing back.
                    float lip = saturate(1.25 - abs(d - 0.28) * 2.6) * saturate(lace2 * 2.4 + 0.15), rag = saturate((lace * 1.5 + lace2 * 0.6 - 0.62 - d * 0.085) * 3.2) * saturate(d * 1.5) * saturate(1 - d / 8), line2 = saturate(1 - abs(d - 2.4 - lace * 1.1) * 2.4) * lace2 * 0.9; float foam = saturate(lip * 1.1 + rag * 0.85 + line2);
                    c = c * (1 - foam * 0.93) + float4(float3(0.80, 0.79, 0.70) * (0.75 + 0.35 * f.r) * light, 1) * foam * 0.93;
                }
                return c * soft * saturate(_Wave.z * 8);
            }
            ENDHLSL
        }
    }
}
