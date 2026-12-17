// Scenery sprites. One material per picture; everything that differs between copies (how deep the spot is, whether the active
// rig is hiding behind it, a hair of tone) is worked out from the object's position, so hundreds of props need no per-object data.
Shader "Ebbfall/PropSprite"
{
    Properties
    {
        _MainTex ("Sprite", 2D) = "white" {}
        _Mode ("0 body, 1 shadow, 2 flat", Float) = 0
        _Float ("0 stands on the bottom, 1 floats high, between: how deep it rides", Float) = 0
        _Sand ("Sand skirt: 1 rock, 2 fallen crane, 3 ship, 4 small tan thing lying in a ring of it", Float) = 0
        _Keel ("Ships: how far above the footprint's front edge the hull meets the sand", Float) = 0
        _Lamp ("Has lit windows", Float) = 0
        _Glint ("Catches the light now and then: the thing to shoot", Float) = 0
        _LampAt ("Lamp head: x, y, radius, 1 warm or 2 cold", Vector) = (0,0,0,0)
    }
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
            CBUFFER_START(UnityPerMaterial) float4 _MainTex_ST, _LampAt; float _Mode, _Float, _Sand, _Lamp, _Keel, _Glint; CBUFFER_END
            float _EbbNight;       // 0 day .. 1 night
            float4 _EbbFocus;      // screen position of the active rig (xy), its ground y, radius of the see-through circle (0 = off)
            // foot: half width and half depth of the footprint, roundness of its front edge, height of the prop
            struct In { float3 pos : POSITION; float2 uv : TEXCOORD0; float4 foot : TEXCOORD1; };
            struct Out { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; float4 local : TEXCOORD1; float4 foot : TEXCOORD2; float2 screenUV : TEXCOORD3; float4 world : TEXCOORD4; };
            Out vert(In v)
            {
                Out o; float3 w = TransformObjectToWorld(v.pos); float2 origin = float2(UNITY_MATRIX_M._m03, UNITY_MATRIX_M._m13);
                float ground = _EbbMap.z > 0 ? EbbField(origin).r : 0; float depth = _EbbMap.z > 0 ? max(0, _EbbWater.x - ground) : 0;
                o.pos = TransformWorldToHClip(w); o.uv = v.uv; o.foot = v.foot; float4 s = ComputeScreenPos(o.pos); o.screenUV = s.xy / s.w;
                // Local y above the pivot decides what the sea has reached; a rig standing further north than the pivot can be hidden.
                float hide = _EbbFocus.w > 0 && v.foot.w > 1.3 ? smoothstep(0.1, 1.0, _EbbFocus.z - origin.y) : 0;
                o.local = float4(v.pos.xy, (_Float <= 0 ? depth : _Float >= 1 ? 0 : min(depth, _Float)), frac(sin(dot(origin, float2(12.99, 78.23))) * 43758.5)); o.world = float4(w.xy, hide, ground); return o;
            }
            half4 frag(Out i) : SV_Target
            {
                half4 t = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv); half depth = i.local.z;
                if (_Mode > 0.5 && _Mode < 1.5)
                {
                    half k = t.a * (0.24 + 0.36 * _EbbWeather.w) * saturate(1.15 - depth * 0.5); return half4(half3(0.020, 0.030, 0.055) * k, k);
                }
                half3 c = EbbFill(t.rgb, 1.45 - 0.75 * _EbbNight) * (0.965 + 0.07 * i.local.w) * EbbLight(i.screenUV); half a = t.a;
                // Lit glass is painted pale yellow (Freehold) or pale cyan (Authority); nothing else on those buildings is.
                half oil = smoothstep(0.62, 0.78, t.g) * smoothstep(0.50, 0.66, t.r - t.b), tube = smoothstep(0.80, 0.92, t.b) * smoothstep(0.05, 0.12, t.b - t.r); c += t.rgb * (oil * half3(1.45, 0.74, 0.95) + tube * 1.7) * _Lamp * _EbbNight;
                if (_LampAt.w > 0.5) { half head = 1 - smoothstep(0.35, 1.0, distance(i.local.xy, _LampAt.xy) / _LampAt.z); c += (t.g + 0.15) * a * head * _EbbNight * (_LampAt.w > 1.5 ? half3(2.2, 2.6, 3.0) : half3(3.0, 2.0, 1.0)); }
                if (_Glint > 0.5)
                {
                    // A slow breath of warm light over all of it, and a streak that runs across from the lower left.
                    float beat = frac(_EbbClock.x * 0.62), breath = 0.5 - 0.5 * cos(beat * 6.2832), streak = 1 - saturate(abs((i.local.x + i.local.y * 0.7) - lerp(-3.4, 3.4, saturate(beat * 1.8))) * 2.2);
                    c += (t.rgb * 1.1 + half3(0.20, 0.115, 0.035) * a) * breath * 1.15 + half3(0.9, 0.66, 0.34) * a * streak * streak * 0.7;
                }
                if (depth > 0.02 && _Mode < 0.5)
                {
                    // Height of this pixel if it belongs to the face we see: rise above the front edge of the footprint.
                    float over = abs(i.local.x) / max(i.foot.x, 0.1), u = saturate(over); float front = -i.foot.y * sqrt(max(0, 1 - u * u * i.foot.z));
                    float wob = (EbbNoise(i.world.xy * 0.19 + _EbbClock.x * 0.035).r - 0.5) * 0.22 + sin(i.world.x * 4.1 + _EbbClock.x * 2.2) * 0.022;
                    // Rocks come with a ring of drifted sand. It lies on the ground, so it goes under first: warm pixels around the footprint (anywhere on the fallen crane, where pale tells it from rust).
                    float ring = length(i.local.xy / max(i.foot.xy, 0.1)); half sand = smoothstep(0.18, 0.215, 1 - sqrt(t.b / max(t.r, 0.001))) * (_Sand > 1.5 ? smoothstep(0.62, 0.74, t.g / max(t.r, 0.001)) * smoothstep(0.10, 0.18, t.g) : _Sand * smoothstep(0.65, 0.90, ring) * (1 - smoothstep(1.75, 2.1, ring)));
                    if (_Sand > 2.5)
                    {
                        // Wrecks are as brown as the sand they lie in. Told apart by tone (drifted sand keeps to one narrow hue, rust and planks do not) and by place: below the keel line, or round the ends.
                        float3 g = pow(abs(t.rgb), 0.4545); float br = g.b / max(g.r, 0.02), gr = g.g / max(g.r, 0.02), rise = i.local.y - front; half warm = smoothstep(0.70, 0.75, br) * (1 - smoothstep(0.90, 0.94, br)) * smoothstep(0.86, 0.885, gr) * (1 - smoothstep(0.95, 0.97, gr));
                        half low = 1 - smoothstep(_Keel - 0.25, _Keel + 0.1, rise), ends = warm * smoothstep(0.82, 0.98, over) * max(1 - smoothstep(_Keel + 0.4, _Keel + 0.9, rise), smoothstep(0.50, 0.60, g.r)); sand = _Sand > 3.5 ? warm * smoothstep(0.70, 0.95, ring) : max(low, ends);
                    }
                    float z = (i.local.y - front) / EBB_HEIGHT_TO_Y * (1 - smoothstep(1.02, 1.22, over)) * (1 - sand) + wob, under = depth - z;
                    half sub = saturate(under * 5.0), gone = 1 - exp(-max(0, under) * 1.5);
                    c = lerp(c, _EbbWaterDeep.rgb * EbbLight(i.screenUV) * 0.8, sub * (0.30 + 0.5 * gone)); a *= 1 - sub * saturate(gone * 1.05);
                    half foam = smoothstep(0.17, 0.02, abs(under + 0.03)) * (0.35 + 0.65 * EbbNoise(i.world.xy * 0.33 + _EbbClock.x * 0.02).b); c = lerp(c, EbbLight(i.screenUV) * 0.92, foam * 0.7);
                    c *= 1 - 0.28 * saturate(1 - (z - depth) * 2.2) * (1 - sub);      // the wet band just above
                }
                float d = distance(i.world.xy, _EbbFocus.xy); a *= 1 - 0.74 * i.world.z * (1 - smoothstep(_EbbFocus.w * 0.55, max(_EbbFocus.w, 0.01), d));
                return half4(c * a, a);
            }
            ENDHLSL
        }
    }
}
