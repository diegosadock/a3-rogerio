#version 330 core

layout(location = 0) in vec3 aPos;
layout(location = 3) in vec4 aInstanceRow0;
layout(location = 4) in vec4 aInstanceRow1;
layout(location = 5) in vec4 aInstanceRow2;
layout(location = 6) in vec4 aInstanceRow3;

uniform mat4 uLightSpace;

void main() {
    mat4 instanceMatrix = mat4(aInstanceRow0, aInstanceRow1, aInstanceRow2, aInstanceRow3);
    gl_Position = uLightSpace * instanceMatrix * vec4(aPos, 1.0);
}
