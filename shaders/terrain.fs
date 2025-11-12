#version 330 core

in vec3 vFragPos;
in vec3 vNormal;
in vec2 vTexCoord;
in vec4 vFragPosLightSpace;

uniform sampler2D uTexture;
uniform sampler2D uShadowMap;
uniform vec3 uLightDir; // Direção do fragmento PARA o sol
uniform vec3 uLightColor;
uniform float uAmbientStrength;
uniform vec3 uCameraPos;
uniform vec3 uFogColor;
uniform float uFogDensity;
uniform bool uShadowDebug; // novo: visualizar valor de sombra diretamente
uniform mat4 uLightSpace; // para aplicar receiver bias em espaço da luz

out vec4 FragColor;

float calculateShadow(vec4 fragPosLightSpace, vec3 normal, vec3 lightDir) {
    // Perspectiva divide
    // Receiver bias: move o ponto levemente ao longo da normal para reduzir acne
    float receiverBiasDist = 0.02; // deslocamento maior para reduzir acne em superfícies largas
    vec4 shiftedLightSpace = uLightSpace * vec4(vFragPos + normal * receiverBiasDist, 1.0);
    vec3 projCoords = shiftedLightSpace.xyz / shiftedLightSpace.w;
    projCoords = projCoords * 0.5 + 0.5;
    
    // Fora do frustum de luz = sem sombra
    if (projCoords.z > 1.0 || projCoords.x < 0.0 || projCoords.x > 1.0 || 
        projCoords.y < 0.0 || projCoords.y > 1.0) {
        return 0.0;
    }
    
    float currentDepth = projCoords.z;
    
    // Bias balanceado com slope-scale: maior em ângulos rasos
    float ndl = max(dot(normal, lightDir), 0.0);
    float bias = max(0.0014 * (1.0 - ndl), 0.0008);

    // Stochastic Poisson PCF (rotação por fragment para quebrar padrões residuais)
    vec2 texelSize = 1.0 / textureSize(uShadowMap, 0);
    vec2 poisson[8] = vec2[8](
        vec2(-0.613, 0.355), vec2(0.343, -0.655), vec2(-0.145, -0.123), vec2(0.123, 0.234),
        vec2(-0.245, 0.725), vec2(0.725, 0.245), vec2(-0.823, -0.421), vec2(0.421, -0.823)
    );
    // Hash simples baseado na posição projetada para ângulo de rotação
    float angle = fract(sin(dot(projCoords.xy, vec2(12.9898,78.233))) * 43758.5453) * 6.2831853;
    float ca = cos(angle); float sa = sin(angle);
    mat2 R = mat2(ca, -sa, sa, ca);
    float shadow = 0.0;
    float radius = 1.1;
    for (int i = 0; i < 8; ++i) {
        vec2 offset = R * poisson[i] * texelSize * radius;
        float pcfDepth = texture(uShadowMap, projCoords.xy + offset).r;
        shadow += currentDepth - bias > pcfDepth ? 1.0 : 0.0;
    }
    shadow /= 8.0;
    
    return shadow;
}

void main() {
    // Get texture color
    vec3 texColor = texture(uTexture, vTexCoord).rgb;
    
    // Phong lighting model - normalize vectors
    vec3 normal = normalize(vNormal);
    // uLightDir aponta PARA o sol; usamos essa direção para difusa/especular
    vec3 lightDir = normalize(uLightDir);
    vec3 viewDir = normalize(uCameraPos - vFragPos);
    
    // Calculate shadow (from sun direction)
    float shadow = calculateShadow(vFragPosLightSpace, normal, lightDir);
    // Intensidade mais forte e contato mais definido
    float shadowFactor = 1.0 - shadow * 0.985;  // 98.5% intensidade (mais escuro)
    // Mínimo ainda menor para contraste forte
    shadowFactor = max(shadowFactor, 0.01);
    
    // PHONG LIGHTING MODEL
    
    // 1. AMBIENT - variável conforme horário (controlada no app)
    vec3 ambient = uAmbientStrength * texColor * uLightColor;
    
    // 2. DIFFUSE - diffuse light based on surface angle to light
    // Shadow affects ONLY directional light (not ambient)
    float diff = max(dot(normal, lightDir), 0.0);
    // Difusa mais forte para iluminar melhor o terreno sob sol alto
    vec3 diffuse = 1.25 * diff * texColor * uLightColor * shadowFactor;
    
    // 3. SPECULAR - specular highlight using Phong reflection
    // Also affected by shadow (no direct light = no shine)
    vec3 reflectDir = reflect(-lightDir, normal);
    float spec = pow(max(dot(viewDir, reflectDir), 0.0), 16.0);  // shininess = 16 (terrain less shiny)
    // Terreno pouco especular
    vec3 specular = 0.1 * spec * uLightColor * shadowFactor;
    
    // Combine three Phong components
    vec3 finalColor = ambient + diffuse + specular;
    
    // Modo debug: mostra intensidade da sombra (brilho = áreas iluminadas)
    if (uShadowDebug) {
        FragColor = vec4(vec3(1.0 - shadow), 1.0); // branco = luz, preto = sombra
        return;
    }
    
    // Fog
    float distance = length(uCameraPos - vFragPos);
    float fogFactor = exp(-uFogDensity * distance);
    fogFactor = clamp(fogFactor, 0.0, 1.0);
    
    finalColor = mix(uFogColor, finalColor, fogFactor);
    
    FragColor = vec4(finalColor, 1.0);
}
