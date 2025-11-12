#version 330 core

layout(location = 0) in vec3 aPos;
layout(location = 1) in vec3 aNormal;
layout(location = 2) in vec2 aTexCoord;
// Instance transform matrix (4 vec4s)
layout(location = 3) in vec4 aInstanceRow0;
layout(location = 4) in vec4 aInstanceRow1;
layout(location = 5) in vec4 aInstanceRow2;
layout(location = 6) in vec4 aInstanceRow3;
layout(location = 7) in vec3 aVertexColor;

uniform mat4 uView;
uniform mat4 uProj;
uniform mat4 uLightSpace;
uniform bool uIsPlayer;
uniform float uPlayerSpeed; // velocidade suavizada
uniform float uTime;        // tempo global
uniform float uIsJumping;   // 1.0 se pulando, 0.0 caso contrário
uniform int uPlayerState;   // 0=idle,1=walk,2=run,3=jump
uniform vec2 uPlayerYRange; // [minY, maxY] em espaço do modelo para normalizar altura

out vec3 vFragPos;
out vec3 vNormal;
out vec2 vTexCoord;
out vec3 vVertexColor;
out vec4 vFragPosLightSpace;
out vec3 vPosVS;
out float vNormHeight; // 0 = pé, 1 = topo aproximado

void main() {
    mat4 instanceMatrix = mat4(aInstanceRow0, aInstanceRow1, aInstanceRow2, aInstanceRow3);

    // Trabalhe em espaço do MODELO para animações, depois transforme para mundo
    vec4 localPos = vec4(aPos, 1.0);

    if (uIsPlayer) {
        // Normaliza altura com base no range real do modelo (robusto a offsets)
        float normHeight = 0.0;
        float denom = max(uPlayerYRange.y - uPlayerYRange.x, 1e-5);
        normHeight = clamp((aPos.y - uPlayerYRange.x) / denom, 0.0, 1.0);
        int state = uPlayerState;
        float speedFactor = clamp(uPlayerSpeed / 8.0, 0.0, 1.0);

        // IDLE: leve oscilação respiratória (apenas parte superior)
        if (state == 0) {
            if (normHeight > 0.35) {
                float breath = sin(uTime * 1.6) * 0.02 * (normHeight - 0.35);
                localPos.y += breath;
            }
        }
        // WALK / RUN / JUMP: balanço de pernas no espaço local do modelo
        if (state >= 1 && state <= 3 && normHeight < 0.9) {
            float baseForward = (state == 1) ? 0.18 : (state == 2 ? 0.30 : 0.22);
            float baseVertical = (state == 1) ? 0.07 : (state == 2 ? 0.11 : 0.08);
            float freq = (state == 1) ? 5.0 : (state == 2 ? 8.5 : 6.0);
            float side = (aPos.x >= 0.0) ? 1.0 : -1.0; // separa pernas por X
            float phase = (side > 0.0) ? 0.0 : 3.14159265;
            float forwardSwing = sin(uTime * freq + phase) * baseForward * speedFactor * (1.0 - normHeight);
            float verticalLift = abs(cos(uTime * freq + phase)) * baseVertical * speedFactor * (1.0 - normHeight);
            localPos.z += forwardSwing; // avanço/recuo no eixo Z LOCAL
            localPos.y += verticalLift; // elevação local
        }
        // RUN: leve abaixada adicional do torso (em espaço local)
        if (state == 2 && normHeight > 0.45) {
            localPos.y += -0.02 * (normHeight - 0.45);
        }
        // JUMP: leve vibração quando no ar (local)
        if (state == 3 || uIsJumping > 0.5) {
            float jumpShake = sin(uTime * 12.0) * 0.02;
            localPos.y += jumpShake * smoothstep(0.0, 0.6, normHeight);
        }
    }

    // Agora transforma para espaço de mundo com a matriz da instância
    vec4 worldPos = instanceMatrix * localPos;

    vFragPos = worldPos.xyz;
    vNormal = mat3(instanceMatrix) * aNormal; // rotação aplicada da instância
    vTexCoord = aTexCoord;
    vVertexColor = aVertexColor;
    vFragPosLightSpace = uLightSpace * worldPos;
    vec4 viewPos = uView * worldPos;
    vPosVS = viewPos.xyz;
    // Captura altura normalizada independente da animação (usa range real do modelo)
    float denom2 = max(uPlayerYRange.y - uPlayerYRange.x, 1e-5);
    vNormHeight = clamp((aPos.y - uPlayerYRange.x) / denom2, 0.0, 1.0);
    gl_Position = uProj * viewPos;
}
