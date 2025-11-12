#version 330 core

layout(location = 0) in vec3 aPos;
layout(location = 1) in float aSize;

uniform mat4 uView;
uniform mat4 uProj;
uniform float uBrightness;  // 0.0 durante o dia, 1.0 à noite

out float vBrightness;

void main() {
    gl_Position = uProj * uView * vec4(aPos, 1.0);
    gl_PointSize = aSize * uBrightness;  // Estrelas desaparecem de dia
    vBrightness = uBrightness;
}
