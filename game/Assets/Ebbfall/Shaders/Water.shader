// The returning sea. Depth comes from the same baked height field as the land, so every shoreline follows the level exactly.
Shader "Ebbfall/Water"
{
    Properties { _WaterN ("Normals", 2D) = "bump" {} _Foam ("Foam", 2D) = "black" {} }
    SubShader
    {
        Tags { "Queue" = "Transparent" "RenderType" = "Transparent" "RenderPipeline" = "UniversalPipeline" }
        Cull Off ZWrite Off Blend One OneMinusSrcAlpha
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
            TEXTURE2D(_WaterN); SAMPLER(sampler_WaterN); TEXTURE2D(_Foam); SAMPLER(sampler_Foam);

            half4 frag(EbbQuad i) : SV_Target
            {
                float2 p = i.world; float t = _EbbClock.x; float4 F = EbbField(p); float level = _EbbWater.x, surge = _EbbWater.z, chop = _EbbWater.w;
                float raw = level - F.x; clip(raw + 0.22);
                float4 nLow = EbbNoise(p * 0.017 + t * 0.0016), nMid = EbbNoise(p * 0.083 + float2(t * 0.011, -t * 0.007));

                // Swash: the edge breathes in and out, out of step along the shore; a moving sea breathes harder.
                float phase = nLow.r * 14 + p.x * 0.11 - p.y * 0.07; float swash = sin(t * 0.85 + phase) * 0.028 + sin(t * 1.63 + phase * 1.7) * 0.014; swash *= 1 + surge * 1.6 + chop;
                float depth = raw + swash + (nMid.r - 0.5) * 0.05; clip(depth);
                float shallow = exp(-depth * 1.15);

                // ---- surface shape
                float2 w1 = p * 0.085 + float2(0.021, -0.016) * t + _EbbClock.yz * 0.018, w2 = p * 0.19 + float2(-0.028, -0.011) * t, w3 = p.yx * 0.034 + float2(0.006, 0.009) * t;
                float2 n = (SAMPLE_TEXTURE2D(_WaterN, sampler_WaterN, w1).xy + SAMPLE_TEXTURE2D(_WaterN, sampler_WaterN, w2).xy - 1) * 0.85 + (SAMPLE_TEXTURE2D(_WaterN, sampler_WaterN, w3).yx * 2 - 1) * 0.7;
                n *= lerp(0.34, 1, saturate(depth * 0.9)) * (0.85 + 0.9 * chop);
                UNITY_BRANCH if (_EbbWeather.x > 0.02) n += EbbRipples(p, t).xy * saturate(_EbbWeather.x * 1.6) * 1.1;
                float3 N = normalize(float3(n, 1.25));

                // ---- body colour: light lost with depth, a little uneven like real seabed
                float d2 = depth * (0.85 + 0.45 * nLow.r) + n.y * 0.06 * saturate(depth); float deepness = 1 - exp(-d2 * 0.78);
                half3 shallowC = _EbbWaterShallow.rgb, deepC = _EbbWaterDeep.rgb; half3 body = lerp(shallowC * 0.72, deepC * 0.62, smoothstep(0, 0.62, deepness)); body = lerp(body, deepC * half3(0.20, 0.25, 0.34), smoothstep(0.55, 1, deepness));
                float alpha = saturate(0.22 + 0.76 * (1 - exp(-depth * 2.6))) * smoothstep(0, 0.035, depth);

                // Caustic web: two drifting copies, kept only where both agree.
                UNITY_BRANCH if (_EbbClock.w > 0.5)
                {
                    float2 cp = p * 0.145 + n * 0.018; float web = min(EbbNoise(cp + float2(t * 0.0125, t * 0.008)).g, EbbNoise(cp * 1.17 + float2(-t * 0.010, t * 0.011) + 0.43).g);
                    float window = smoothstep(0.04, 0.22, depth) * exp(-depth * 1.25); body += web * window * half3(0.62, 0.56, 0.40) * 0.42 * _EbbWeather.w;        // faint: light barely gets through the silt
                }

                // ---- light on the surface
                float slopeSun = dot(N.xy, EBB_SUN.xy); body *= 1 + slopeSun * 1.15;
                half3 skyC = lerp(half3(0.30, 0.35, 0.42), half3(0.50, 0.55, 0.56), _EbbWeather.w); float fres = saturate(0.10 + dot(n, float2(0.10, 0.42))); body = lerp(body, skyC, fres * 0.42 * saturate(depth * 2.2));
                float S = EbbShade(p).r; body *= lerp(1, 0.55 + 0.45 * S, _EbbWeather.w);

                // ---- foam
                float lace = EbbNoise(p * 0.135 + n * 0.02 + float2(t * 0.006, 0)).b, lace2 = SAMPLE_TEXTURE2D(_Foam, sampler_Foam, p * 0.11 + n * 0.015 - float2(0, t * 0.004)).a; float tex = saturate(lace * 0.8 + lace2 * 0.75);
                float slope = max(length(F.yz), 0.05), dist = depth / slope;                      // rough distance to the edge, so steep shores keep a visible rim
                float edge = min(depth / 0.085, dist / 0.34) / (1 + surge * 1.4); edge *= lerp(1.9, 0.62, nMid.r); float rim = smoothstep(1, 0.15, edge) * smoothstep(0.0, 0.05, edge + 0.04);
                // Wash lines roll in towards the land and break up as they arrive.
                float roll = depth * 7.5 + t * 0.55 + nLow.r * 5 + nMid.r * 1.2, line_ = frac(roll); float crest = smoothstep(0.72, 0.97, line_) * smoothstep(1.0, 0.985, line_); float reach = exp(-depth * (2.7 - surge * 1.7)) * (0.55 + surge * 0.75 + chop * 0.4);
                float foam = rim * (0.55 + 0.75 * tex) + crest * reach * smoothstep(0.18, 0.7, tex + 0.25 * surge) * 1.15;
                // While the level moves the shallows churn.
                foam += surge * smoothstep(0.75, 0.05, depth) * smoothstep(0.42, 0.85, tex + (nMid.r - 0.5) * 0.7) * 0.8;
                foam += smoothstep(0.80 - chop * 0.16, 0.98, nMid.r * 0.55 + lace2 * 0.55) * saturate(depth - 0.4) * chop * 0.8;                // white horses
                float cliff = EbbShade(p).b; foam += smoothstep(0.25, 0.6, cliff) * tex * 0.5 * smoothstep(0.9, 0.1, depth);
                foam = saturate(foam); body = lerp(body, half3(0.80, 0.83, 0.80) * lerp(1, 0.6 + 0.4 * S, _EbbWeather.w), foam * 0.92); alpha = max(alpha, foam * 0.94 * smoothstep(0, 0.02, depth));

                half3 light = EbbLight(i.screenUV); body *= light;
                // ---- glints: sun, and lamps at night
                float3 H = normalize(EBB_SUN + float3(0, 0.45, 0.9)); float spec = saturate(dot(N, H)); float spark = pow(spec, 210) * 5.5 + pow(spec, 40) * 0.10;
                float tw = EbbNoise(p * 0.47 + float2(t * 0.05, -t * 0.033)).a * EbbNoise(p * 0.61 - float2(t * 0.041, t * 0.027)).a; spark += smoothstep(0.80, 0.97, tw) * smoothstep(0.50, 0.80, nMid.r + slopeSun * 0.6) * 1.6;
                body += spark * lerp(half3(0.62, 0.78, 1.0), half3(1.0, 0.93, 0.80), _EbbWeather.w) * S * max(_EbbWeather.w, 0.42) * (1 - _EbbWeather.y * 0.85) * smoothstep(0.05, 0.35, depth) * (1 - foam) * light;
                half3 lamp = max(0, light - 0.55); body += lamp * pow(saturate(N.y * 0.5 + 0.62), 12) * 0.55 * (1 - _EbbWeather.w * 0.8);
                body += EbbRipples(p, t).z * saturate(_EbbWeather.x * 1.4) * 0.16 * light;
                return half4(body * alpha, alpha);
            }
            ENDHLSL
        }
    }
}
