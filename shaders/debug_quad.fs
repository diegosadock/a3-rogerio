#version 330 core

in vec2 vTexCoord;
out vec4 FragColor;

uniform sampler2D uDepthMap;
uniform int uMode; // 0: depth, 1: menu background dim

void main() {
    if(uMode == 0){
        float depth = texture(uDepthMap, vTexCoord).r;
        float inverted = 1.0 - depth;
        float enhanced = pow(inverted, 0.3);
        FragColor = vec4(vec3(enhanced), 1.0);
    } else {
        // Menu overlay: subtle darkening vignette
        vec2 uv = vTexCoord;
        float dist = distance(uv, vec2(0.5));
        float vignette = smoothstep(0.8, 0.2, dist);
        vec3 base = vec3(0.0, 0.0, 0.0);
        float alpha = 0.55 * vignette; // semi-transparente
        FragColor = vec4(base, alpha);
    }
}
