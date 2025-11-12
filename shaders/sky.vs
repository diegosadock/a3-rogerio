#version 330 core

// Fullscreen triangle via gl_VertexID; no attributes needed
out vec3 vTexCoord; // view-space ray direction

uniform mat4 uInvProj; // inverse of projection matrix (view space reconstruction)

void main() {
    // Generate a fullscreen triangle in clip space
    // verts: (-1,-1), (3,-1), (-1,3)
    vec2 pos;
    if (gl_VertexID == 0)      pos = vec2(-1.0, -1.0);
    else if (gl_VertexID == 1) pos = vec2( 3.0, -1.0);
    else                       pos = vec2(-1.0,  3.0);

    gl_Position = vec4(pos, 0.0, 1.0);

    // Reconstruct view-space ray direction from clip coords
    // Use z=1 to sample along the far plane direction
    vec4 viewPos = uInvProj * vec4(pos, 1.0, 1.0);
    vTexCoord = viewPos.xyz; // fragment shader will normalize
}
