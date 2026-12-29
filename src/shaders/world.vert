#version 330
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ModelMatrix;
uniform vec4 wingBend;
uniform mat4 bodyFromWorld;
in vec4 p3d_Vertex;
in vec3 p3d_Normal;
in vec4 p3d_Color;
in vec2 p3d_MultiTexCoord0;
out vec3 world;
out vec3 localPos;
out vec3 normal;
out vec3 tint;
out vec2 uv;

void main(){
    vec4 position = p3d_Vertex;
    vec3 n = p3d_Normal;
    if (wingBend.x != 0.) {
        mat4 posed = bodyFromWorld * p3d_ModelMatrix;
        vec3 p = (posed * position).xyz;
        if (p.y > -.29 * wingBend.z) {
            float s = clamp((abs(p.x) / wingBend.y - .072) / .428, 0., 1.);
            float height = wingBend.x * .5 * s * s * (3. - s);
            float slope = wingBend.x * sign(p.x) * 1.5 * s * (2. - s) / (.428 * wingBend.y);
            mat3 inversePose = transpose(mat3(posed));
            position.xyz += inversePose * vec3(0., 0., height);
            n -= inversePose * vec3(slope * (mat3(posed) * n).z, 0., 0.);
        }
    }
    gl_Position = p3d_ModelViewProjectionMatrix * position;
    localPos=position.xyz;
    world = (p3d_ModelMatrix * position).xyz;
    normal = mat3(p3d_ModelMatrix)*n;
    tint = p3d_Color.rgb;
    uv = p3d_MultiTexCoord0;
}
