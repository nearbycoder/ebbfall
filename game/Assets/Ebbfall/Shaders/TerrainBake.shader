// One-time bakes run when a map loads: turns the coarse gameplay grid into smooth, organic, high-resolution fields.
Shader "Hidden/Ebbfall/TerrainBake"
{
    Properties { _MainTex ("", 2D) = "black" {} }
    SubShader
    {
        Cull Off ZWrite Off ZTest Always
        HLSLINCLUDE
        #pragma target 3.5
        #include "UnityCG.cginc"
        sampler2D _MainTex;     // pass 0: vertex grid (r height, g cliff); pass 1-2: height field
        sampler2D _Surface;     // surface id per cell, point sampled
        sampler2D _EbbNoiseTex; float4 _Map; float4 _Grid; float4 _Step;   // Map: w,h; Grid: 1/(w+1),1/(h+1); Step: texel size in world units
        sampler2D _AltA, _AltB;

        float4 noise(float2 p) { return tex2Dlod(_EbbNoiseTex, float4(p, 0, 0)); }
        float2 vertexValue(float2 v) { return tex2Dlod(_MainTex, float4((v + 0.5) * _Grid.xy, 0, 0)).rg; }

        // Cubic B-spline through four bilinear taps: no grid facets, no overshoot at cliffs.
        float2 smoothGrid(float2 p)
        {
            float2 i = floor(p), f = p - i, f2 = f * f, f3 = f2 * f;
            float2 w0 = (1 - f) * (1 - f) * (1 - f) / 6, w1 = (4 - 6 * f2 + 3 * f3) / 6, w3 = f3 / 6, w2 = 1 - w0 - w1 - w3;
            float2 g0 = w0 + w1, g1 = w2 + w3, a = i - 1 + w1 / g0, b = i + 1 + w3 / g1;
            return (vertexValue(float2(a.x, a.y)) * g0.x + vertexValue(float2(b.x, a.y)) * g1.x) * g0.y + (vertexValue(float2(a.x, b.y)) * g0.x + vertexValue(float2(b.x, b.y)) * g1.x) * g1.y;
        }
        float2 warp(float2 p, float amount)
        {
            float2 a = float2(noise(p * 0.037).r, noise(p.yx * 0.037 + 0.37).r) - 0.5, b = float2(noise(p * 0.13 + 0.71).r, noise(p.yx * 0.13 + 0.19).r) - 0.5, c = float2(noise(p * 0.41 + 0.23).r, noise(p.yx * 0.41 + 0.57).r) - 0.5;
            return p + (a * 1.5 + b * 0.85 + c * 0.3) * amount;
        }
        int surfaceAt(float2 cell) { cell = clamp(cell, 0, _Map.xy - 1); return (int)(tex2Dlod(_Surface, float4((cell + 0.5) / _Map.xy, 0, 0)).r * 255 + 0.5); }
        // Gaussian vote of the surrounding cells for each surface.
        void vote(float2 p, float sigma, out float4 a, out float2 b)
        {
            a = 0; b = 0; float total = 0; float2 c = floor(p);
            [unroll] for (int y = -2; y <= 2; y++) [unroll] for (int x = -2; x <= 2; x++)
            {
                float2 cell = c + float2(x, y), d = cell + 0.5 - p; float w = exp(-dot(d, d) / (2 * sigma * sigma)); int s = surfaceAt(cell); total += w;
                a += w * float4(s == 1, s == 2, s == 3, s == 4); b += w * float2(s == 0, s == 5);
            }
            a /= total; b /= total;
        }
        ENDHLSL

        Pass // 0: height + cliff mask
        {
            HLSLPROGRAM
            #pragma vertex vert_img
            #pragma fragment frag
            float4 frag(v2f_img i) : SV_Target
            {
                float2 p = i.uv * _Map.xy; float4 a; float2 b; vote(p, 0.7, a, b); float built = saturate((a.z + b.y) * 1.6), amt = lerp(0.85, 0.15, built);
                float2 v = smoothGrid(warp(p, amt)); float h = v.x, cliff = smoothstep(0.03, 0.30, v.y);
                // Micro relief: puddles, ripples in the shoreline. Roads and decks stay graded.
                float m = (noise(p * 0.052).r - 0.5) * 0.16 + (noise(p * 0.19 + 0.4).r - 0.5) * 0.07;
                float up = 1;
                [branch] if (cliff > 0.001)
                {
                    // Where between foot and brow are we? Then redraw that run as talus, face and flat top.
                    float lo = h, hi = h; [loop] for (int k = 0; k < 22; k++) { float an = k * 2.399963, r = 2.3 * sqrt((k + 0.5) / 22); float s = smoothGrid(warp(p + float2(cos(an), sin(an)) * r, amt)).x; lo = min(lo, s); hi = max(hi, s); }
                    float gy = smoothGrid(warp(p + float2(0, 0.6), amt)).x - smoothGrid(warp(p - float2(0, 0.6), amt)).x, gx = smoothGrid(warp(p + float2(0.6, 0), amt)).x - smoothGrid(warp(p - float2(0.6, 0), amt)).x;
                    float south = saturate(gy / max(1e-3, length(float2(gx, gy))) * 0.5 + 0.5); float tall = smoothstep(0.7, 1.3, hi - lo); cliff *= tall;
                    float t = saturate((h - lo) / max(0.05, hi - lo)) + (noise(p * 0.33).r - 0.5) * 0.15 + (noise(p * 0.9 + 0.3).r - 0.5) * 0.04;
                    // Faces towards the camera (south) show their full height; those turned away shrink to a brow.
                    float f0 = lerp(0.42, 0.05, south), f1 = lerp(0.70, 0.88, south); float talus = 0.20 * smoothstep(0, f0 + 0.12, t), face = 0.80 * smoothstep(f0, f1, t) ; up = saturate(talus + face);
                    float q = up; float led = sin(q * 17 + (noise(p * 0.05 + 0.2).r - 0.5) * 9 + (noise(p * 0.31).r - 0.5) * 1.6); q += led * 0.032 * smoothstep(0.1, 0.3, up) * smoothstep(1, 0.85, up);
                    h = lerp(h, lerp(lo, hi, q), cliff);
                }
                h += m * (1 - built) * (1 - cliff * 0.8);
                return float4(h, cliff, up, 1);
            }
            ENDHLSL
        }
        Pass // 1: height, gradient, position on a cliff face
        {
            HLSLPROGRAM
            #pragma vertex vert_img
            #pragma fragment frag
            float H(float2 uv) { return tex2Dlod(_MainTex, float4(uv, 0, 0)).r; }
            float4 frag(v2f_img i) : SV_Target
            {
                float2 t = _Step.xy / _Map.xy; float2 uv = i.uv; float h = H(uv);
                float2 g = float2(H(uv + float2(t.x, 0)) - H(uv - float2(t.x, 0)), H(uv + float2(0, t.y)) - H(uv - float2(0, t.y))) / (2 * _Step.xy);
                float2 c = tex2Dlod(_MainTex, float4(uv, 0, 0)).gb; return float4(h, g, c.y);   // how far up a cliff face, 0 off cliffs
            }
            ENDHLSL
        }
        Pass // 2: sunlight, occlusion, cliff, deck
        {
            HLSLPROGRAM
            #pragma vertex vert_img
            #pragma fragment frag
            float H(float2 uv) { return tex2Dlod(_MainTex, float4(uv, 0, 0)).r; }
            float4 frag(v2f_img i) : SV_Target
            {
                float2 p = i.uv * _Map.xy, u = 1.0 / _Map.xy; float2 c = tex2Dlod(_MainTex, float4(i.uv, 0, 0)).rg; float block = 0;
                const float2 sun = float2(-0.722, 0.692);
                [unroll] for (int k = 1; k <= 28; k++) { float d = k * k * 0.0075 + k * 0.045; float over = H(i.uv + sun * d * u) - c.x - d * 1.111; block = max(block, saturate(over / (0.05 + d * 0.16))); }
                float occ = 0; [unroll] for (int j = 0; j < 20; j++) { float a = j * 2.399963, r = 0.35 + 2.4 * sqrt((j + 0.5) / 20); occ += saturate((H(i.uv + float2(cos(a), sin(a)) * r * u) - c.x) / (r * 0.9)); }
                float4 a2; float2 b2; vote(warp(p, 0.06), 0.8, a2, b2);
                return float4(1 - block, saturate(1 - occ / 20 * 1.25), c.y, b2.y);
            }
            ENDHLSL
        }
        Pass // 3: surface weights: salt, cracked, road, rock (silt is what is left, deck is in pass 2)
        {
            HLSLPROGRAM
            #pragma vertex vert_img
            #pragma fragment frag
            float4 frag(v2f_img i) : SV_Target
            {
                float2 p = i.uv * _Map.xy; float4 a, r; float2 b, rb; vote(warp(p, 1.35), 0.75, a, b); vote(warp(p, 0.5), 0.75, r, rb);
                // Roads keep a tighter edge than natural ground, which fills whatever they leave.
                float road = r.z, natural = 1 - a.z - b.y; a *= saturate(1 - road) / max(0.02, natural); return float4(a.x, a.y, road, a.w);
            }
            ENDHLSL
        }
        Pass // 4: pack two tangent-space normal maps into one texture
        {
            HLSLPROGRAM
            #pragma vertex vert_img
            #pragma fragment frag
            float4 frag(v2f_img i) : SV_Target { float4 a = tex2D(_AltA, i.uv), b = tex2D(_AltB, i.uv); return float4(a.a * a.r, a.g, b.a * b.r, b.g); }
            ENDHLSL
        }
    }
}
