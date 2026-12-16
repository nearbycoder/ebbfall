// The one waterline. SeaTide.cs evaluates the same sum on the CPU (SeaTide.LineAt), so buoys ride exactly what the shaders draw.
#ifndef EBB_SEA_WAVE
#define EBB_SEA_WAVE
float4 _SeaLine;        // x: level in panel units from the top, y: wave height, z: 1 while a tide is up, w: units per pixel
float4 _SeaSurge[9];    // 33 nodes of the slosh, left to right
float4 _SeaPanel;       // panel width, height, 1/width, 1/height
float _SeaTime, _SeaLamp;

float SeaSurge(float x)
{
    float f = saturate(x * _SeaPanel.z) * 31.999; int i = (int)f; int j = i + 1;
    return lerp(_SeaSurge[i >> 2][i & 3], _SeaSurge[j >> 2][j & 3], f - i);
}
float SeaWaves(float x)
{
    float t = _SeaTime, a = _SeaLine.y;
    return (sin(x * 0.0051 + t * 1.1) + 0.5 * sin(x * 0.0119 - t * 0.9) + 0.16 * sin(x * 0.034 + t * 2.2)) * a + SeaSurge(x);
}
float SeaLineY(float x) { return _SeaLine.x + SeaWaves(x); }
#endif
