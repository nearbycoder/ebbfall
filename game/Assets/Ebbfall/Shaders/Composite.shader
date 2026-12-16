Shader "Hidden/Ebbfall/Composite"
{
    Properties { _MainTex ("", 2D) = "black" {} _UiTex ("", 2D) = "black" {} }
    SubShader
    {
        Cull Off ZWrite Off ZTest Always
        HLSLINCLUDE
        #include "UnityCG.cginc"
        sampler2D _MainTex, _UiTex;
        ENDHLSL
        Pass { HLSLPROGRAM
            #pragma vertex vert_img
            #pragma fragment f
            float4 f(v2f_img i) : SV_Target { float4 c = tex2D(_MainTex, i.uv), u = tex2D(_UiTex, i.uv); return float4(c.rgb * (1 - u.a) + u.rgb, 1); }
        ENDHLSL }
        Pass { HLSLPROGRAM
            #pragma vertex vert_img
            #pragma fragment f
            float4 f(v2f_img i) : SV_Target { float4 u = tex2D(_MainTex, i.uv); return float4(float3(0.004, 0.008, 0.014) * (1 - u.a) + u.rgb, 1); }
        ENDHLSL }
    }
}
