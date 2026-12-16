// The sea that rises over a screen, in one draw. Below the waterline it bends and tints what is behind it; above, it can show the picture itself or
// leave the screen alone apart from the water still running down the glass.
Shader "Ebbfall/SeaTide"
{
    Properties { _Behind ("", 2D) = "black" {} _Noise ("", 2D) = "gray" {} }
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
            sampler2D _Behind, _Noise; float4 _View; float4 _Line; float4 _Surge[9]; float4 _Size; float4 _Look; float4 _Wet; float4 _Warm; float _Clock;
            // _View: uv = p * xy + zw.  _Line: level, wave height, opacity, murk.  _Size: panel w, h, 1/w, 1/h.  _Look: picture above, dusk from the left, dim above, has picture.  _Wet: high water, strength.  _Warm: light in the water.

            V vert(A i)
            {
                appdata_t d = (appdata_t)0; d.vertex = i.vertex; d.color = i.color; d.uv = i.uv; d.packedIds = i.packedIds; d.circle = i.circle; UNITY_SETUP_INSTANCE_ID(i); v2f s = uie_std_vert(d);
                V o; o.pos = s.pos; o.uvClip = s.uvClip; o.p = float3(i.a.zw, uie_element_opacity(i.packedIds)); return o;
            }
            float Surge(float x) { float f = saturate(x * _Size.z) * 31.999; int i = (int)f, j = i + 1; return lerp(_Surge[i >> 2][i & 3], _Surge[j >> 2][j & 3], smoothstep(0, 1, f - i)); }
            float Wave(float x) { float t = _Clock; return (sin(x * 0.0051 + t * 1.1) + 0.5 * sin(x * 0.0119 - t * 0.9) + 0.16 * sin(x * 0.034 + t * 2.2)) * _Line.y + Surge(x); }
            // Mixed in display space like the painted drafts, so the murk keeps its depth; converted back at the end.
            float3 Show(float3 c) { return sqrt(max(c, 0)); }
            float3 Pic(float2 p) { return Show(tex2D(_Behind, p * _View.xy + _View.zw).rgb); }

            float4 frag(V i) : SV_Target
            {
                clip(uie_fragment_clip(i.uvClip.zw) - 0.5); float2 p = i.p.xy; float t = _Clock, w = Wave(p.x), y0 = _Line.x + w, d = p.y - y0, px = max(fwidth(p.y), 1e-3), have = _Look.w; float4 c = 0; float under = saturate(d / px + 0.5);
                float4 n = tex2D(_Noise, float2(p.x * 0.0016 + t * 0.006, (p.y - _Line.x) * 0.0022 - t * 0.010));
                [branch] if (under < 1)
                {
                    float3 a = 0; float al = 0; float2 q = p; float wet = 0, drop = 0;
                    if (_Wet.y > 0.003)
                    {   // water running down the pane after the sea has dropped: a film that tears into rivulets, and beads left hanging
                        float r = tex2Dbias(_Noise, float4(p.x * 0.0029 + 0.2, p.y * 0.00062 - t * 0.020, 0, 1)).b * 0.5 + tex2Dbias(_Noise, float4(p.x * 0.0083, p.y * 0.00115 - t * 0.033, 0, 1)).b * 0.5; float zone = smoothstep(_Wet.x - 60, _Wet.x + 30, p.y) * _Wet.y; float film = smoothstep(0.60 - zone * 0.50, 0.86 - zone * 0.22, r) * zone;
                        float2 g = p * 0.021, id = floor(g), f = frac(g) - 0.5; float h = frac(sin(dot(id, float2(41.3, 289.1))) * 4758.5), h2 = frac(h * 57.3); f += (float2(frac(h * 113.7), h2) - 0.5) * 0.55; f.y *= 0.72; float rad = 0.06 + 0.17 * h2 * h2, bead = saturate((rad - length(f)) * 22) * step(0.80, h) * saturate(zone * 2 - h2); wet = film; drop = bead;
                        q += float2((r - 0.5) * 46, (r - 0.4) * 16) * film + f * bead * 150; float lit = saturate(0.5 - dot(f, float2(0.7, 1)) / rad); a += film * (1 - film) * 0.11 * _Look.x + bead * (lit * lit * 0.34 - (1 - lit) * 0.10);
                    }
                    if (_Look.x > 0.5) { a += Pic(q); al = 1; } else if (have > 0.5 && drop > 0.01) { al = drop * _Wet.y * 0.75; a = max(a + Pic(q), 0) * al; }      // the game has moved on since the snapshot: only the beads may show it
                    else { a = max(a, 0); al = saturate(wet * 0.10 + drop * 0.3); }
                    float dusk = _Look.y * (1 - smoothstep(-0.10, 0.66, p.x * _Size.z)); dusk = 1 - (1 - dusk) * (1 - _Look.z); a *= 1 - dusk; al = 1 - (1 - al) * (1 - dusk); a += _Warm.rgb * _Warm.a * exp(-abs(d) / 46) * 0.22 * _Look.x; c = float4(a, al);
                }
                [branch] if (under > 0)
                {
                    float deep = saturate(d / 360), e = max(d, 0); float2 off = float2(sin(p.y * 0.043 + t * 2.1) * (5 + deep * 11) + sin(p.y * 0.014 - t * 1.3) * 7, -sin(p.y * 0.025 + t) * 5); off += (n.bb - 0.5) * float2(34, 22); off.y -= 30 * exp(-e / 26) * (1 + w * 0.02);
                    float3 b = have > 0.5 ? Pic(p + off * saturate(e / 14 + 0.15)) : float3(0.16, 0.20, 0.19); float lum = dot(b, float3(0.3, 0.59, 0.11)); b = lerp(b, lum.xxx * float3(0.80, 1.02, 0.92), 0.35 + 0.3 * deep);
                    float g = saturate(e * _Size.w / max(0.18, 1 - _Line.x * _Size.w)); float3 m0 = float3(0.190, 0.262, 0.226), m1 = float3(0.112, 0.172, 0.160), m2 = float3(0.046, 0.086, 0.094), m3 = float3(0.016, 0.031, 0.043); float a0 = lerp(0.56, 0.66, saturate(g / 0.18)), a1 = lerp(a0, 0.76, saturate((g - 0.18) / 0.42)), a2 = lerp(a1, 0.90, saturate((g - 0.6) / 0.4)); float3 m = lerp(lerp(lerp(m0, m1, saturate(g / 0.18)), m2, saturate((g - 0.18) / 0.42)), m3, saturate((g - 0.6) / 0.4));
                    a2 = saturate(a2 * _Line.w); b = lerp(b, m, a2);
                    // light: shafts from the surface, a net of caustics near it, silt drifting
                    float sh = p.x + e * 0.42, ray = tex2D(_Noise, float2(sh * 0.00062 + t * 0.0035, 0.31 + t * 0.004)).b, ray2 = tex2D(_Noise, float2(sh * 0.0021 - t * 0.006, 0.77)).b; ray = smoothstep(0.50, 0.86, ray * 0.65 + ray2 * 0.35) * exp(-e / 300); b += float3(0.36, 0.36, 0.26) * ray * 0.46;
                    float net = tex2D(_Noise, float2(p.x * 0.0030 + off.x * 0.002, sqrt(e + 8) * 0.045 - t * 0.02)).g; b += float3(0.30, 0.38, 0.31) * net * net * exp(-e / 30) * 0.16; b += _Warm.rgb * _Warm.a * exp(-e / 130) * (0.50 + net * 0.10);
                    float2 cell = float2(p.x - t * 9, p.y - _Line.x + sin(t * 0.4 + p.x * 0.004) * 14) * 0.026, id = floor(cell), f = frac(cell) - 0.5; float h = frac(sin(dot(id, float2(12.99, 78.23))) * 43758.5); f += float2(sin(t * 0.5 + h * 40), cos(t * 0.37 + h * 31)) * 0.24; float mote = saturate(1 - length(f) / (0.035 + 0.06 * h * h)) * step(0.30, h) * smoothstep(0, 30, e) * (1 - deep * 0.6); b += float3(0.80, 0.77, 0.62) * mote * (0.16 + 0.30 * h * h);
                    // the skin of the water: dark lip, bright meniscus, foam that tears and drifts
                    b *= 1 - 0.40 * exp(-pow((e - 15) / 13, 2)); float lace = tex2Dbias(_Noise, float4(p.x * 0.0088 - t * 0.013, e * 0.0125 + 0.4 + w * 0.004, 0, 1.3)).g, rag = tex2D(_Noise, float2(p.x * 0.0009 + t * 0.008, 0.13)).b; float busy = saturate(0.25 + abs(Surge(p.x)) * 0.045 + rag * 0.75); float foam = saturate(smoothstep(0.08, 0.55, lace) * 1.15 - e * 0.040 / (0.35 + busy)) * busy; foam = max(foam, saturate(1 - e / (3 + 9 * rag * rag)) * smoothstep(0.35, 0.7, rag)); b = lerp(b, float3(0.87, 0.89, 0.80), foam * 0.46);
                    float seam = saturate(1.6 - abs(d - 1.5) / max(1.5, px)) * (0.50 + 0.5 * smoothstep(0.25, 0.6, rag)); b = lerp(b, float3(0.95, 0.95, 0.86), seam * 0.85); float second = saturate(1.2 - abs(d - 8 - sin(p.x * 0.03 + t) * 2.5) / max(1.1, px)) * 0.35 * smoothstep(0.45, 0.6, rag); b += second * 0.55; b += saturate(1 - abs(d - 4) / 5) * 0.10;
                    float cover = have > 0.5 ? 1 : lerp(0.80, 0.95, g); c = lerp(c, float4(b * cover, cover), under);
                }
                c.rgb *= c.rgb * lerp(1, 1 / max(c.a, 0.04), step(c.a, 0.999)); return c * _Line.z * i.p.z;
            }
            ENDHLSL
        }
    }
}
