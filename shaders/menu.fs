#version 330 core

in vec2 vTexCoord;
out vec4 FragColor;

uniform sampler2D uText;
uniform float uDim; // background dim factor

void main(){
    vec4 tex = texture(uText, vTexCoord);
    // Assume tex.rgb already contains text (white) over transparent background
    // Apply slight dimming base
    vec3 bg = vec3(0.05,0.05,0.07) * uDim;
    // Alpha blend text over dim background
    vec3 color = mix(bg, tex.rgb, tex.a);
    FragColor = vec4(color, 1.0);
}