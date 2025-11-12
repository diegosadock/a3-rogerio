#version 330 core

in vec3 vFragPos;
in vec3 vNormal;
in vec2 vTexCoord;
in vec3 vVertexColor;
in vec4 vFragPosLightSpace;
in vec3 vPosVS;
in float vNormHeight; // altura normalizada do vértice (0 pés, 1 topo)

uniform sampler2D uShadowMap;
uniform sampler2D uAlbedo;
uniform bool uUseTexture;
uniform vec3 uKdColor;
uniform vec3 uLightDir; // Direção do fragmento PARA o sol
uniform vec3 uLightColor;
uniform float uAmbientStrength;
uniform vec3 uCameraPos;
uniform vec3 uFogColor;
uniform float uFogDensity;
// Player-specific controls
uniform bool uIsPlayer;           // true quando desenhando o corpo do jogador
uniform float uClipInnerRadius;   // raio em torno da câmera (ajuste fino, hoje opcional)
uniform float uClipY;             // limite base em Y (view space) acima do qual recorta tronco
uniform float uCameraPitch;       // pitch atual da câmera em graus (para aliviar recorte ao olhar muito para baixo)

out vec4 FragColor;

float calculateShadow(vec4 fragPosLightSpace, vec3 normal, vec3 lightDir) {
    // Perspectiva divide
    vec3 projCoords = fragPosLightSpace.xyz / fragPosLightSpace.w;
    projCoords = projCoords * 0.5 + 0.5;
    
    // Fora do frustum de luz = sem sombra
    if (projCoords.z > 1.0 || projCoords.x < 0.0 || projCoords.x > 1.0 || 
        projCoords.y < 0.0 || projCoords.y > 1.0) {
        return 0.0;
    }
    
    float currentDepth = projCoords.z;
    
    // Bias balanceado para modelos
    float ndl = max(dot(normal, lightDir), 0.0);
    float bias = max(0.0008 * (1.0 - ndl), 0.00020);
    
    // Larger PCF for smoother shadows (5x5 kernel)
    float shadow = 0.0;
    vec2 texelSize = 1.0 / textureSize(uShadowMap, 0);
    int samples = 0;
    for(int x = -2; x <= 2; ++x) {
        for(int y = -2; y <= 2; ++y) {
            float pcfDepth = texture(uShadowMap, projCoords.xy + vec2(x, y) * texelSize).r;
            shadow += currentDepth - bias > pcfDepth ? 1.0 : 0.0;
            samples++;
        }
    }
    shadow /= float(samples);
    
    return shadow;
}

void main() {
    // Recorte do corpo do PLAYER perto da câmera para permitir ver os pés sem bloquear a visão
    // Espaço de visão: câmera no (0,0,0), olhando -Z, Y para cima.
    if (uIsPlayer) {
        // Pitch negativo => estamos olhando para baixo.
        float pitchFactor = clamp((-uCameraPitch) / 65.0, 0.0, 1.0);
        // Mantém SEMPRE o pé: região mais baixa do modelo.
        float footKeep = 0.20; // mantém 20% inferior do modelo
        // Remove acima de um limite que desce conforme olha para baixo (focando só pé/canela).
        float cutThreshold = mix(0.85, 0.18, pitchFactor); // 0.18 ~ só pé/parte da canela
        if (vNormHeight > cutThreshold) discard;

        // Plano em view-space complementa remoção de tronco, mas não afeta a região do pé.
        float dynamicClipY = mix(uClipY, 0.45, pitchFactor);
        if (vNormHeight > footKeep && vPosVS.y > dynamicClipY) discard;

        // Descarte próximo ao near: não recorta a região do pé para evitar sumiço.
        if (vNormHeight > footKeep && vPosVS.z > -0.02) discard;
    }

    // Phong lighting model - normalize vectors
    vec3 normal = normalize(vNormal);
    // Usa uLightDir diretamente para o cálculo da luz difusa/especular
    vec3 lightDir = normalize(uLightDir);
    vec3 viewDir = normalize(uCameraPos - vFragPos);
    
    // Base color from vertex color (priority) or texture or fallback
    vec3 baseColor;
    if (length(vVertexColor) > 0.1) {
        baseColor = vVertexColor;
    } else if (uUseTexture) {
        // Corrige mapeamento do jogador: muitos OBJs usam V invertido
        vec2 uv = vTexCoord;
        if (uIsPlayer) {
            // Muitos modelos exportam UV com origem no canto superior esquerdo e invertidos em ambos os eixos
            uv.y = 1.0 - uv.y;
            uv.x = 1.0 - uv.x;
        }
        baseColor = texture(uAlbedo, uv).rgb;
    } else {
        // Fallback: procedural coloring by height
        float worldY = vFragPos.y;
        float heightRatio = clamp(worldY / 1.8, 0.0, 1.0);
        
        if (heightRatio > 0.85) {
            baseColor = uKdColor * vec3(0.6, 0.5, 0.4);
        } else if (heightRatio > 0.45) {
            baseColor = uKdColor;
        } else if (heightRatio > 0.15) {
            baseColor = uKdColor * vec3(0.3, 0.35, 0.5);
        } else {
            baseColor = vec3(0.15, 0.12, 0.1);
        }
    }
    
    // Calculate shadow (from sun direction)
    float shadow = calculateShadow(vFragPosLightSpace, normal, lightDir);
    float shadowFactor = 1.0 - shadow * 0.985;  // Harmoniza com terreno (mais escuro)
    
    // PHONG LIGHTING MODEL
    
    // 1. AMBIENT - luz ambiente variável (forte à noite, fraca de dia)
    vec3 ambient = uAmbientStrength * baseColor * uLightColor;
    
    // 2. DIFFUSE - luz difusa baseada no ângulo da superfície com a luz
    // Sombra afeta APENAS a luz direcional (não a ambiente)
    float diff = max(dot(normal, lightDir), 0.0);
    vec3 diffuse = 0.8 * diff * baseColor * uLightColor * shadowFactor;
    
    // 3. SPECULAR - reflexo especular (brilho) usando Phong
    // Também afetado por sombra (sem luz direta, sem brilho)
    vec3 reflectDir = reflect(-lightDir, normal);
    float spec = pow(max(dot(viewDir, reflectDir), 0.0), 32.0);  // shininess = 32
    vec3 specular = 0.4 * spec * uLightColor * shadowFactor;  // Cor da luz no especular
    
    // Combina os três componentes do modelo de Phong
    vec3 finalColor = ambient + diffuse + specular;
    
    // Fog
    float distance = length(uCameraPos - vFragPos);
    float fogFactor = exp(-uFogDensity * distance);
    fogFactor = clamp(fogFactor, 0.0, 1.0);
    
    finalColor = mix(uFogColor, finalColor, fogFactor);
    
    FragColor = vec4(finalColor, 1.0);
}
