// The chart of the campaign page: a photographed sheet of paper with real water standing on it wherever the ground is lower than the tide, under a
// lantern that the player carries about and the sweep of Corrigal's Light.
Shader "Ebbfall/SeaChart"
{
    Properties { _Sheet ("", 2D) = "gray" {} _Ground ("", 2D) = "white" {} _Noise ("", 2D) = "gray" {} }
    SubShader
    {
        Tags { "Queue" = "Transparent" "RenderType" = "Transparent" }
        Pass
        {
            Cull Off ZWrite Off Blend One OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex vert
            #pragma fragment frag
            #include "Internal/UnityUIE.cginc"
            struct A { float4 vertex : POSITION; float4 color : COLOR; float4 uv : TEXCOORD0; float4 a : TEXCOORD1; float4 b : TEXCOORD2; uint4 packedIds : TEXCOORD4; float4 circle : TEXCOORD5; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct V { float4 pos : SV_POSITION; float4 uvClip : TEXCOORD0; float3 p : TEXCOORD1; };
            sampler2D _Sheet, _Ground, _Noise; float4 _Place, _Tide, _Lamp, _Beam, _Sweep; float _Clock;
            // _Place: chart units = (p - xy) * z, w dark of the room.  _Tide: level 0..1, swell, choppiness, bore (a wave crossing from the right, x in chart units).
            // _Lamp: x, y, reach, strength.  _Beam: x, y, direction, strength.  _Sweep: second lamp x, y, reach, strength.

            V vert(A i)
            {
                appdata_t d = (appdata_t)0; d.vertex = i.vertex; d.color = i.color; d.uv = i.uv; d.packedIds = i.packedIds; d.circle = i.circle; UNITY_SETUP_INSTANCE_ID(i); v2f s = uie_std_vert(d);
                V o; o.pos = s.pos; o.uvClip = s.uvClip; o.p = float3(i.a.zw, uie_element_opacity(i.packedIds)); return o;
            }
            static const float2 Full = float2(2580, 1080);
            float2 Uv(float2 c) { float2 u = (c + float2(330, 0)) / Full; return float2(u.x, 1 - u.y); }

            float4 frag(V i) : SV_Target
            {
                clip(uie_fragment_clip(i.uvClip.zw) - 0.5); float2 c = (i.p.xy - _Place.xy) * _Place.z; float t = _Clock; float2 uv = Uv(c);
                float4 slow = tex2D(_Noise, c * 0.00085 + float2(t * 0.0042, -t * 0.0030)), fine = tex2D(_Noise, c * 0.0046 + float2(-t * 0.011, t * 0.008)), fine2 = tex2D(_Noise, c * 0.0061 + float2(t * 0.009, t * 0.012) + 0.37);
                float ground = tex2D(_Ground, uv).r + (tex2D(_Noise, c * 0.0031).b - 0.5) * 0.030;
                // The bore: a wave that crosses the whole sheet once and leaves it a little wetter.
                float bx = c.x - _Tide.w - (slow.b - 0.5) * 120, bore = exp(-pow(bx / 46, 2)) * 0.16 + (bx > 0 ? exp(-bx / 240) * 0.07 : 0);
                float level = _Tide.x + bore + (slow.b - 0.5) * 0.045 * (0.4 + _Tide.y) + (fine.b - 0.5) * 0.030 * _Tide.y + sin(t * 0.8 + c.x * 0.006 + c.y * 0.004) * 0.006 * (0.5 + _Tide.y);
                float d = level - ground, px = max(fwidth(d), 0.0016), water = saturate(d / px + 0.5), deep = saturate(d / 0.30);
                // Two nets of ripples sliding over each other give the surface its slope.
                float chop = 0.5 + _Tide.z; float2 slope = float2(fine.b - 0.5 + (fine.g - fine2.g) * 0.30, fine2.b - 0.5 + (fine2.g - fine.g) * 0.30) * chop;
                float2 bent = uv + slope * float2(1, -1) * 0.0052 * water * saturate(d * 14 + 0.2);
                float3 sheet = tex2D(_Sheet, bent).rgb; float wet = water > 0 ? 1 : smoothstep(-0.055, -0.002, d + (tex2D(_Noise, c * 0.009).b - 0.5) * 0.03);
                sheet *= lerp(1, float3(0.56, 0.60, 0.60), wet); float3 sea = lerp(float3(0.090, 0.150, 0.130), float3(0.012, 0.034, 0.042), saturate(deep * 1.25)); float thick = 1 - exp(-d * 10.5); float3 col = lerp(sheet, sea, water * saturate(thick * 0.90 + 0.10));
                float net = saturate(fine.g * fine2.g * 2.6); col += sheet * net * water * exp(-d * 13) * 0.85;

                // Light: the room, the lantern, the lighthouse.
                float2 to = c - _Lamp.xy; float lr = length(to * float2(1, 1.12)) / _Lamp.z, lamp = _Lamp.w / (1 + lr * lr * 2.6) * smoothstep(3.2, 0.2, lr); float2 ts = c - _Sweep.xy; float sr = length(ts) / _Sweep.z; float low = _Sweep.w / (1 + sr * sr * 3);
                float2 tb = c - _Beam.xy; float br = length(tb) + 1, ang = abs(atan2(tb.y * 1.25, tb.x) - _Beam.z); ang = min(ang, 6.2831853 - ang); float beam = _Beam.w * (exp(-pow(ang / 0.105, 2)) + 0.35 * exp(-pow(ang / 0.30, 2))) * smoothstep(30, 120, br) * exp(-br / 1150);
                float3 light = float3(0.30, 0.37, 0.43) * (1 - _Place.w) + float3(1.36, 1.02, 0.66) * lamp + float3(1.30, 0.86, 0.46) * low + float3(1.15, 1.08, 0.84) * beam; float vig = saturate(1.25 - dot((uv - 0.5) * float2(1.1, 1.5), (uv - 0.5) * float2(1.1, 1.5)) * 1.2); light *= vig; col *= light;
                // Glints where a ripple tips toward a light, a dark lip, and foam that tears along the edge of the water.
                float tip = saturate(1 - abs(dot(slope, normalize(to + 1e-3)) * 3.2 - 0.55) * 4.5); col += water * tip * tip * (0.16 * lamp * float3(1, 0.82, 0.55) + 0.05 * float3(0.6, 0.8, 1) + 0.12 * beam) * saturate(d * 30);
                float lace = tex2Dbias(_Noise, float4(c * 0.0105 + slope * 0.02, 0, 0.6)).g, edge = exp(-d / (0.010 + 0.016 * lace)) * water, boil = saturate(bore * 9) * water * smoothstep(0.25, 0.75, lace + fine.b * 0.5); col *= 1 - 0.45 * exp(-abs(d + 0.004) / 0.006) * (1 - water); col = lerp(col, float3(0.80, 0.80, 0.70) * (light * 0.85 + 0.06), saturate(edge * (0.25 + lace * 0.95) * 0.80 + boil * 0.8));
                float crest = smoothstep(0.62, 0.95, slow.b * 0.5 + fine.b * 0.62) * smoothstep(0.35, 0.9, lace) * _Tide.z * saturate(d * 8) * water; col = lerp(col, float3(0.70, 0.72, 0.66) * light, crest * 0.55);
                // Past the sheet, the chart room's table: old boards, with the shadow of the paper on them.
                float2 off = max(0, max(-uv, uv - 1)) * Full; float past = off.x + off.y, grain = tex2D(_Noise, c * float2(0.0011, 0.019) + floor(c.y / 148) * 0.31).b, knot = tex2D(_Noise, c * float2(0.0035, 0.06)).g, seam = smoothstep(70.5, 73.2, abs(frac(c.y / 148) - 0.5) * 148);
                float3 wood = lerp(float3(0.135, 0.088, 0.056), float3(0.30, 0.205, 0.130), grain * 0.75 + knot * 0.25) * (1 - 0.8 * seam) * (1 - 0.72 * exp(-past / 24)); col = lerp(col, wood * light / max(vig, 0.05) * 0.62, smoothstep(0, 3, past)); return float4(max(col, 0), 1) * i.p.z;
            }
            ENDHLSL
        }
    }
}
