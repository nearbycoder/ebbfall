// Every painted word and every object of the interface goes through this one material, so a whole HUD is a handful of draws.
// Vertices carry what they are: see SeaPen.cs for the layout of the two extra channels.
Shader "Ebbfall/SeaInk"
{
    Properties { _Atlas ("", 2D) = "black" {} _Letters ("", 2D) = "black" {} _Noise ("", 2D) = "gray" {} }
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
            #include "SeaWave.hlsl"
            struct A { float4 vertex : POSITION; float4 color : COLOR; float4 uv : TEXCOORD0; float4 a : TEXCOORD1; float4 b : TEXCOORD2; uint4 packedIds : TEXCOORD4; float4 circle : TEXCOORD5; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct V { float4 pos : SV_POSITION; float4 color : COLOR; float4 uvClip : TEXCOORD0; float4 a : TEXCOORD1; float4 b : TEXCOORD2; float4 m : TEXCOORD3; };   // m: opacity, texture slot, depth under the waterline, panel x
            sampler2D _Atlas, _Letters, _Noise;

            V vert(A i)
            {
                appdata_t d = (appdata_t)0; d.vertex = i.vertex; d.color = i.color; d.uv = i.uv; d.packedIds = i.packedIds; d.circle = i.circle; UNITY_SETUP_INSTANCE_ID(i);
                uint tid, oid; float2 tr; uie_load_element_info(d, tid, oid, tr); float3 world = uie_local_to_world(float4(i.vertex.xy, 0, 1), tid, tr);
                v2f s = uie_std_vert(d); V o; o.pos = s.pos; o.uvClip = float4(i.uv.xy, s.uvClip.zw); o.color = uie_element_tint(i.color, i.packedIds); o.a = i.a; o.b = i.b;
                o.m = float4(uie_element_opacity(i.packedIds), s.typeTexSettings.y, _SeaLine.z > 0.5 ? world.y - SeaLineY(world.x) : -1e4, world.x); return o;
            }

            // The look was tuned on a canvas that blends in gamma; dark layers need more cover when blending in linear light.
            float Dark(float a) { return 1 - pow(1 - saturate(a), 2.1); }
            float4 Over(float4 top, float4 under) { return top + under * (1 - top.a); }
            static const float3 LAMP = float3(1.0, 0.342, 0.047), PLANKTON = float3(0.036, 0.672, 0.381), GLOW = float3(0.479, 1.0, 0.745), WARM = float3(1, 0.905, 0.73);

            float Round(float2 p, out float d) { d = length(p); return saturate((1 - d) / max(fwidth(d), 1e-4) + 0.5); }

            float4 Letter(V i, float tight)
            {
                float size = i.b.w, k = i.a.y, t = _SeaTime; float2 uv = i.uvClip.xy; float depth = i.m.z;
                float under = i.b.z > 1.5 ? 1 : i.b.z > 0.5 ? saturate(depth * 0.5 + 0.5) : 0;
                uv += under * float2(sin(i.a.w * 0.085 + t * 2.1 + i.m.w * 0.004) * 1.5 + sin(i.a.w * 0.021 - t * 1.3) * 1.2, sin(i.a.z * 0.03 + t * 1.6) * 0.9) * k * min(size / 70, 1.4);
                float sd = (tex2D(_Letters, uv).r - 0.5) * 2 * tight, w = max(fwidth(sd), 1e-3), face = saturate(sd / w + 0.5);
                float ink = saturate(((tex2D(_Letters, uv - float2(0.014, -0.024) * size * k).r - 0.5) * 2 * tight) / w + 0.5);
                float wear = abs(i.b.x); if (i.b.x < 0) ink = 0; float4 n = tex2D(_Noise, float2(i.a.z, i.a.w) / (5.7 * clamp(size, 46, 150)) + 0.13);
                float edge = saturate(1 - sd / max(w * 2.2, 1.2)); float keep = saturate((n.r - 0.50 - edge * (0.30 - n.a * 0.2)) / max(fwidth(n.r) * 1.5, 0.12) + 0.5); keep = lerp(1, lerp(0.16, 1, keep), wear);
                float lit = i.b.y * (1 - under) * _SeaLamp; float3 col = i.color.rgb; col *= lerp(1, 0.90 + 0.16 * n.b, wear); col = lerp(col, float3(1, 0.87, 0.55), i.b.y * (1 - under)); col += LAMP * lit * 0.16;
                float glint = 0.86 + 0.22 * tex2D(_Noise, float2(i.m.w, i.a.w) * 0.0022 + float2(t * 0.02, -t * 0.031)).g; col = lerp(col, GLOW * glint, under);
                // the waterline itself passes in front of the paint
                float skin = i.b.z > 0.5 && i.b.z < 1.5 ? saturate(1 - abs(depth - 0.5) * 0.45) : 0; face *= 1 - skin * 0.8; ink *= 1 - skin;
                float4 c = float4(col, 1) * face * lerp(keep, max(keep, 0.45), under); return Over(c, float4(0.0130, 0.0097, 0.0070, 1) * ink * Dark(0.94) * (1 - 0.55 * under)) * i.color.a;
            }
            float4 Stain(V i)
            {
                float size = i.b.w, g = tex2D(_Letters, i.uvClip.xy).g; g = saturate((g - 1) * max(1, size / 92) + 1); float under = i.b.z > 1.5 ? 1 : i.b.z > 0.5 ? saturate(i.m.z * 0.25 + 0.5) : 0; float n = tex2D(_Noise, float2(i.a.z, i.a.w) / 420).b;
                // tight and nearly solid against the paint, then a long soft soak into the ground
                g = saturate(g + (n - 0.5) * 0.22 * (1 - g)); g = saturate(g * (1 + 0.45 * saturate((34 - size) / 12))); float small = 1 + 0.5 * saturate((46 - size) / 22) + 0.22 * i.b.y * (1 - under), a = (0.80 * smoothstep(0.60 - 0.22 * (small - 1), 0.97 - 0.10 * (small - 1), g) + 0.34 * g * g * smoothstep(0, 0.35, g)) * i.b.x * lerp(1, 1.12, under); a = saturate(a * small) * min(0.98, 0.90 + 0.045 * i.b.x);      // coral and other paint that is not so bright stands on a bed nearly black
                // lamp and plankton glow outside a dark rim, so a lit word keeps its edge
                float lit = i.b.y * (1 - under) * _SeaLamp, q = g * g * (1 - 0.95 * smoothstep(0.50, 0.92, g)); float3 glow = LAMP * lit * (0.50 * q * q + 0.12 * q) + PLANKTON * under * (0.34 * q * q + 0.07 * q) * max(i.b.y, 0.85);
                return float4(float3(0.0037, 0.0034, 0.0030) * a + glow, a) * i.color.a;
            }

            // Silty water in round glass. a.zw: position in the glass (-1..1), a.y: radius in units. b: surface height, tilt, bow, phase.
            float4 Water(V i)
            {
                float2 p = i.a.zw; float d, mask = Round(p, d), t = _SeaTime, ph = i.b.w, px = 1 / i.a.y;
                float chop = sin(p.x * 7 + t * 2.1 + ph) * 0.016 + sin(p.x * 15 - t * 3.7 + ph * 2) * 0.007; float s = i.b.x + i.b.y * p.x + i.b.z * (2 * p.x * p.x - 1) + chop; float back = s - 0.075 * sqrt(saturate(1 - p.x * p.x)) + sin(p.x * 9 - t * 1.7 + ph) * 0.008;
                float aa = max(fwidth(p.y), 1e-4), in1 = saturate((p.y - s) / aa + 0.5), in2 = saturate((p.y - back) / aa + 0.5); float depth = max(p.y - s, 0);
                float4 n = tex2D(_Noise, p * 0.16 + float2(t * 0.012 + ph, -t * 0.02)), m = tex2D(_Noise, p * float2(0.10, 0.22) + float2(-t * 0.02, ph));
                float3 top = float3(0.105, 0.265, 0.215), mid = float3(0.020, 0.098, 0.090), low = float3(0.004, 0.024, 0.031);
                float3 w = lerp(lerp(top, mid, smoothstep(0, 0.30, depth)), low, smoothstep(0.2, 1.5, depth)); w *= 0.80 + 0.55 * m.b; w += n.g * float3(0.10, 0.19, 0.145) * exp(-depth * 3.0);
                float4 c = float4(float3(0.20, 0.42, 0.36) * (0.8 + 0.4 * n.b), 1) * in2 * 0.80; c = Over(float4(w, 1) * in1 * lerp(0.86, 0.975, smoothstep(0, 0.5, depth)), c);
                float line1 = saturate(1.35 - abs(p.y - s) / max(0.022, px * 1.1)) * (0.62 + 0.5 * step(0.28, frac(p.x * 1.3 + ph - t * 0.05)) * n.b * 1.4); c = Over(float4(0.80, 0.88, 0.76, 1) * saturate(line1) * 0.92, c);
                c = Over(float4(0.55, 0.62, 0.48, 1) * saturate(1.2 - abs(p.y - back) / max(0.010, px * 0.7)) * 0.45, c); float2 bp = p * float2(9, 5) + float2(ph * 3, t * 0.5); float b = frac(sin(dot(floor(bp), float2(12.98, 78.2))) * 4375.5); float bub = saturate(1 - length(frac(bp) - 0.5) / (0.06 + 0.10 * b)) * step(0.86, b) * in1; c.rgb += bub * float3(0.28, 0.42, 0.36);
                return c * mask * i.color.a;
            }

            float4 frag(V i) : SV_Target
            {
                clip(uie_fragment_clip(i.uvClip.zw) - 0.5); float mode = round(i.a.x); float4 c = 0;
                [branch] if (mode < 1.5)            // 0: atlas, 1: the texture handed to DrawMesh. b: shade, exposure, heat, cut to the circle in a.zw
                {
                    [branch] if (mode < 0.5) c = tex2Dbias(_Atlas, float4(i.uvClip.xy, 0, i.a.y)); else c = SampleTextureSlot(i.m.y, i.uvClip.xy);
                    c *= i.color; c.rgb *= 1 + i.b.y; c.rgb = i.b.x < 0 ? lerp(c.rgb, float3(0.002, 0.002, 0.004), saturate(-i.b.x)) : lerp(c.rgb, WARM, saturate(i.b.x)); c.rgb = (c.rgb + LAMP * i.b.z) * c.a;
                    if (i.b.w > 1.5) { float q = saturate(i.m.z * 0.5 + 0.5), far = saturate(i.m.z / 70); c = lerp(c, float4(c.rgb * float3(0.30, 0.55, 0.50) + float3(0.012, 0.030, 0.028) * c.a, c.a) * (1 - 0.80 * far), q); } else if (i.b.w > 0.5) { float d; c *= Round(i.a.zw, d); }
                }
                else if (mode < 2.5) { float2 o = exp2(i.a.y) * 0.75 * float2(1 / 2048.0, 1 / 4096.0), u = i.uvClip.xy; float a = (tex2Dlod(_Atlas, float4(u + o, 0, i.a.y)).a + tex2Dlod(_Atlas, float4(u - o, 0, i.a.y)).a + tex2Dlod(_Atlas, float4(u.x + o.x, u.y - o.y, 0, i.a.y)).a + tex2Dlod(_Atlas, float4(u.x - o.x, u.y + o.y, 0, i.a.y)).a) * 0.25; if (i.b.w > 0.5) { float d; a *= Round(i.a.zw, d); } else { float2 e = saturate((1 - abs(i.b.xy)) * 12); a *= e.x * e.y; } a = Dark(a * i.color.a); c = float4(i.color.rgb * a, a); }   // soft shadow from the same picture, read small
                else if (mode < 3.5) c = Letter(i, 6);
                else if (mode < 4.5) c = Letter(i, 8);
                else if (mode < 5.5) c = Stain(i);
                else if (mode < 6.5)                // falloff from the middle of a.zw. b.x: how much of it is light instead of cover, a.y: power, b.y: ring from here outwards, b.zw: place in the circle it is cut to
                {
                    float d = length(i.a.zw), q = i.b.y > 0 ? smoothstep(i.b.y, 1.06, d) * saturate((1 - d) / max(fwidth(d), 1e-4) + 0.5) : pow(saturate(1 - d), i.a.y); float e; q *= i.color.a * Round(i.b.zw, e); float cover = Dark(q) * (1 - i.b.x); c = float4(i.color.rgb * lerp(cover, q, i.b.x), cover);
                }
                else if (mode < 7.5) c = Water(i);
                else if (mode < 8.5)                // a face behind glass: b.x lamp, b.y mist (1 as the lamp comes up, 0 once it has cleared), b.z how much light this face needs
                {
                    float d, r = Round(i.a.zw, d); c = SampleTextureSlot(i.m.y, i.uvClip.xy); float2 l = i.a.zw - float2(-0.42, -0.52); float lamp = exp(-dot(l, l) * 0.26) * i.b.x; float3 bg = lerp(float3(0.006, 0.008, 0.009), float3(0.05, 0.032, 0.018), exp(-dot(l, l) * 1.3) * i.b.x);
                    float3 skin = pow(max(c.rgb * i.b.z, 1e-4), 0.84); c.rgb = lerp(bg, skin * (0.34 + float3(1.06, 0.95, 0.80) * lamp), c.a); float f = tex2D(_Noise, i.a.zw * 0.11 + float2(_SeaTime * 0.008, 0)).b;
                    c.rgb += float3(0.30, 0.26, 0.19) * smoothstep(0.80, 1.05, d + f * 0.12) * 0.22; c.rgb = lerp(c.rgb, float3(0.20, 0.175, 0.13) * (0.4 + lamp), saturate(i.b.y * (0.75 + f * 0.6 + d * 0.3))); c = float4(c.rgb, 1) * r * i.color.a;      // salt stays at the rim, never over the eyes
                }
                else { float a = saturate(i.color.a); c = float4(i.color.rgb * a, a); if (i.b.w > 0.5) { float d; c *= Round(i.a.zw, d); } }       // 9: plain colour
                return c * i.m.x;
            }
            ENDHLSL
        }
    }
}
