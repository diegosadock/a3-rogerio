// Particles vertex shader (GL 330)
#version 330 core
layout(location=0) in vec3 aPos;      // world-space
layout(location=1) in float aSize;     // size in pixels base
layout(location=2) in vec4 aColor;     // rgba (a used also as seed)
layout(location=3) in vec3 aVel;       // world-space velocity

uniform mat4 uView;
uniform mat4 uProj;
uniform float uSizeScale;

out vec4 vColor;
out vec3 vVelVS; // velocity in view-space

void main(){
    vec4 posVS = uView * vec4(aPos, 1.0);
    vVelVS = mat3(uView) * aVel;
    // Perspective-correct point size: scale with distance
    float dist = max(0.001, -posVS.z);
    float sizePx = aSize * (300.0 / dist);
    gl_PointSize = clamp(sizePx * uSizeScale, 2.0, 96.0);
    vColor = aColor;
    gl_Position = uProj * posVS;
}
