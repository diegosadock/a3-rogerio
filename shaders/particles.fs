#version 330 core
in vec4 vColor;
in vec3 vVelVS;
out vec4 FragColor;

uniform float uTime;
uniform float uAnisoA;
uniform float uAnisoB;
uniform float uColorScale;

void main(){
    // gl_PointCoord in [0,1]
    vec2 uv = gl_PointCoord * 2.0 - 1.0; // -1..1 square
    // Build anistropic ellipse aligned with velocity direction projected in view (x,z)
    vec2 dir = normalize(vec2(vVelVS.x, vVelVS.z) + 1e-5);
    vec2 perp = vec2(-dir.y, dir.x);
    // Ellipse radii: stretch along dir
    float a = max(0.05, uAnisoA);  // along dir (smaller = more elongated)
    float b = max(0.05, uAnisoB);  // along perp
    float rd = (dot(uv, dir)/a)*(dot(uv, dir)/a) + (dot(uv, perp)/b)*(dot(uv, perp)/b);
    float r = sqrt(max(0.0, rd));
    // Soft edge circle (alpha falloff)
    float alpha = smoothstep(1.0, 0.0, r);

    // USA A COR BASE da partícula (branco para teia, amarelo para Flash)
    vec3 base = vColor.rgb;
    
    // Visual ELÉTRICO: centro super brilhante, borda rápida
    float t = clamp(r, 0.0, 1.0);
    vec3 col = base * (2.0 - t * 1.5); // Centro mais intenso

    // Flicker forte para efeito elétrico do Flash
    float seed = vColor.a;
    float flick = 0.75 + 0.25 * sin(uTime*45.0 + seed*12.9898);
    // Núcleo elétrico FORTE ao longo da direção
    float core = exp(-pow(dot(uv, perp)/0.08, 2.0) * 8.0);
    col = col * flick + core * base * 1.5; // Núcleo muito brilhante

    // Additive blend hint (alpha as intensity)
    FragColor = vec4(col * alpha * uColorScale, alpha * uColorScale);
}
