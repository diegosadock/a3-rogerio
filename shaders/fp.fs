#version 330 core
in vec3 vNormalVS;
out vec4 FragColor;
uniform vec3 uSunDirVS; // direção da luz em espaço de visão (normalizada)
uniform float uAmbient; // intensidade ambiente
uniform vec3 uColorPalm;
uniform vec3 uColorFinger;
uniform float uIsFinger; // 0 = palma, 1 = dedos (setado por draw ou alteraremos para uniform per pass)
void main(){
    vec3 base = mix(uColorPalm, uColorFinger, uIsFinger);
    float ndl = max(dot(normalize(vNormalVS), normalize(-uSunDirVS)), 0.0);
    float diffuse = ndl;
    vec3 color = base * (uAmbient + diffuse * (1.0 - uAmbient));
    FragColor = vec4(color, 1.0);
}
