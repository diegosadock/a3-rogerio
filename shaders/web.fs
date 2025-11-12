#version 330 core
in vec2 vUV;
out vec4 FragColor;

uniform sampler2D uWebTex;
uniform float uFade; // 0..1

void main(){
    // Simple alpha textured web; assume texture white lines on transparent bg
    vec4 tex = texture(uWebTex, vUV);
    // Teia BRANCA PURA (sem tint)
    vec3 tint = vec3(1.0, 1.0, 1.0);
    float alpha = tex.a * uFade;
    if(alpha < 0.02) discard;
    FragColor = vec4(tex.rgb * tint, alpha);
}
