#version 330
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ModelMatrix;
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
    gl_Position = p3d_ModelViewProjectionMatrix*p3d_Vertex;
    localPos=p3d_Vertex.xyz;
    world = (p3d_ModelMatrix*p3d_Vertex).xyz;
    normal = mat3(p3d_ModelMatrix)*p3d_Normal;
    tint = p3d_Color.rgb;
    uv = p3d_MultiTexCoord0;
}
