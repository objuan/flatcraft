#version 330 core

layout(location = 0) in vec3 vertex_position;
layout(location = 1) in vec3 tex_coords;
layout(location = 2) in float shading_value;

out vec3 local_position;
out vec3 interpolated_tex_coords;
out float interpolated_shading_value;

uniform mat4 projection;
uniform mat4 view;
uniform mat4 model;

void main() {

   	interpolated_tex_coords = tex_coords;
	interpolated_shading_value = shading_value;

	vec4 world_position = vec4(vertex_position, 1.0);
    world_position.y*=0.5;

	// 4. Trasformazione finale
	gl_Position = projection * view * model * world_position;
}
