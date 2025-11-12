#version 330 core

in float vBrightness;
out vec4 FragColor;

void main() {
    // Cria estrelas circulares (não quadrados)
    vec2 coord = gl_PointCoord - vec2(0.5);
    float dist = length(coord);
    if (dist > 0.5) {
        discard;
    }
    
    // Brilho suave nas bordas
    float alpha = (1.0 - dist * 2.0) * vBrightness;
    
    // Cor branca/levemente azulada
    vec3 starColor = vec3(0.95, 0.95, 1.0);
    FragColor = vec4(starColor, alpha);
}
