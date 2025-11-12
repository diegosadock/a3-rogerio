#version 330 core
in vec2 vUV;
out vec4 FragColor;
// Simple colored silhouette for hands/feet
uniform vec3 uColor;
uniform float uAlpha;
void main(){
    // Soft edge fade using distance to quad center (approx by UV)
    float edge = smoothstep(0.0, 0.25, min(min(vUV.x, 1.0-vUV.x), min(vUV.y, 1.0-vUV.y)));
    float shade = 0.85 + 0.15 * edge;
    FragColor = vec4(uColor * shade, uAlpha * edge);
}
