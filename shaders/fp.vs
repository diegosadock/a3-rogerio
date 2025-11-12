#version 330 core
layout(location=0) in vec3 aPosVS;   // posição já em espaço de visão
layout(location=1) in vec3 aNormalVS; // normal em espaço de visão
out vec3 vNormalVS;
uniform mat4 uProj;
uniform mat4 uModelVS; // pequeno offset/rotação em espaço de visão
void main(){
    vec4 pos = uModelVS * vec4(aPosVS, 1.0);
    gl_Position = uProj * pos;
    mat3 nmat = mat3(uModelVS);
    vNormalVS = normalize(nmat * aNormalVS);
}
