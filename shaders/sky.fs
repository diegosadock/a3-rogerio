#version 330 core

in vec3 vTexCoord; // unnormalized view-space direction
uniform mat3 uInvViewRot; // inverse of view rotation to get world-space dir
uniform vec3 uSkyColor;
uniform float uTime;
uniform float uCloudCoverage;
uniform float uCloudSpeed;
uniform float uCloudOpacity;
uniform float uCloudSoftness;
uniform bool uCloudDebug; // mostra o raw noise

out vec4 FragColor;

// 3D gradient noise -------------------------------------------------
vec3 hash3(vec3 p){
    p = vec3(dot(p, vec3(127.1,311.7,74.7)),
             dot(p, vec3(269.5,183.3,246.1)),
             dot(p, vec3(113.5,271.9,124.6)));
    return -1.0 + 2.0 * fract(sin(p) * 43758.5453);
}

float gradNoise3(vec3 p){
    vec3 i = floor(p);
    vec3 f = fract(p);
    vec3 u = f*f*(3.0-2.0*f);
    float n000 = dot(hash3(i + vec3(0,0,0)), f - vec3(0,0,0));
    float n100 = dot(hash3(i + vec3(1,0,0)), f - vec3(1,0,0));
    float n010 = dot(hash3(i + vec3(0,1,0)), f - vec3(0,1,0));
    float n110 = dot(hash3(i + vec3(1,1,0)), f - vec3(1,1,0));
    float n001 = dot(hash3(i + vec3(0,0,1)), f - vec3(0,0,1));
    float n101 = dot(hash3(i + vec3(1,0,1)), f - vec3(1,0,1));
    float n011 = dot(hash3(i + vec3(0,1,1)), f - vec3(0,1,1));
    float n111 = dot(hash3(i + vec3(1,1,1)), f - vec3(1,1,1));
    float nx00 = mix(n000, n100, u.x);
    float nx10 = mix(n010, n110, u.x);
    float nx01 = mix(n001, n101, u.x);
    float nx11 = mix(n011, n111, u.x);
    float nxy0 = mix(nx00, nx10, u.y);
    float nxy1 = mix(nx01, nx11, u.y);
    return mix(nxy0, nxy1, u.z); // [-1,1]
}

float fbm3(vec3 p){
    float v = 0.0;
    float amp = 0.55;
    mat3 rot = mat3(0.00,  0.80,  0.60,
                   -0.80,  0.36, -0.48,
                   -0.60, -0.48,  0.64);
    for(int i=0;i<5;i++){
        v += amp * gradNoise3(p);
        p = rot * p * 2.03 + 0.137;
        amp *= 0.5;
    }
    return v * 0.5 + 0.5; // [0,1]
}

void main(){
    vec3 dir = normalize(vTexCoord);
    // Anchor sampling to world space so clouds don't follow the camera rotation
    vec3 worldDir = normalize(uInvViewRot * dir);
    // Sky vertical gradient
    float t = clamp(dir.y * 0.5 + 0.5, 0.0, 1.0);
    vec3 skyTop = uSkyColor;
    vec3 skyBottom = uSkyColor * 0.7;
    vec3 baseSky = mix(skyBottom, skyTop, t);

    // Sample 3D noise anchored to direction; add wind translation
    vec3 wind = vec3(uTime * uCloudSpeed, uTime * uCloudSpeed * 0.47, uTime * uCloudSpeed * 0.22);
    // Sample position in world space along the celestial sphere
    vec3 sampleDir = worldDir * 6.0 + wind;

    // Dual warp to reduce axial artifacts
    float w1 = fbm3(sampleDir * 0.5);
    float w2 = fbm3(sampleDir * 0.9 + vec3(13.37, 7.21, -5.8));
    sampleDir += (w1 - 0.5) * 1.3 * dir + (w2 - 0.5) * 0.9;

    float density = fbm3(sampleDir);
    float softness = max(0.01, uCloudSoftness);
    float clouds = smoothstep(uCloudCoverage, uCloudCoverage + softness, density);
    // Horizon fade to avoid harsh edge
    float horizon = smoothstep(0.02, 0.25, t) * (1.0 - smoothstep(0.75, 0.95, t));
    clouds *= horizon;

    if(uCloudDebug){
        FragColor = vec4(vec3(density),1.0);
        return;
    }

    // Slightly brighter cloud color with subtle blue tint, less transparency overall
    vec3 cloudColor = mix(baseSky, vec3(0.95, 0.97, 1.0), 0.35);
    vec3 finalColor = mix(baseSky, cloudColor, clamp(clouds * uCloudOpacity, 0.0, 1.0));
    FragColor = vec4(finalColor, 1.0);
}
