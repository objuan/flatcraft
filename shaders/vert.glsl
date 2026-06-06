#version 330

layout(location = 0) in vec3 vertex_position;
layout(location = 1) in vec3 tex_coords;
layout(location = 2) in float shading_value;

out vec3 local_position;
out vec3 interpolated_tex_coords;
out float interpolated_shading_value;
out vec2 move_factor;

uniform mat4 matrix;
uniform vec3 player_position; // Posizione X, Y, Z della telecamera nel mondo
uniform float curvature_factor; // Default consigliato: da 0.001 a 0.005
uniform vec3 world_scale;

void main(void) {
    local_position = vertex_position;

	interpolated_tex_coords = tex_coords;
	interpolated_shading_value = shading_value;

	vec4 world_position = vec4(vertex_position, 1.0);
    //world_position.y *= 0.5;
    world_position.xyz = world_position.xyz * world_scale;

    vec3 diff = world_position.xyz - player_position* world_scale;
    float h = diff.y;
    if (h>=0)
    {
        float h_factor = curvature_factor * h;
        world_position.x += diff.x * h_factor;
	    world_position.z += diff.z * h_factor;

        move_factor = vec2(diff.x,diff.z );
    }
    else
        move_factor = vec2(0,0);


    /*
	// 1. Calcola la distanza lineare su ciascun asse rispetto alla camera
	float dist_x = world_position.x - camera_position.x;
	float dist_z = world_position.z - camera_position.z;

	// 2. Eleva al quadrato ogni asse in modo indipendente per creare la curva rettangolare
	float curve_x = dist_x * dist_x;
	float curve_z = dist_z * dist_z;

	// 3. Mantieni il segno originale della distanza per spingere i vertici nella direzione corretta
	// Se dist_x è positiva spinge a destra (+), se è negativa spinge a sinistra (-)
	world_position.x += sign(dist_x) * curve_x * curvature_factor;
	world_position.z += sign(dist_z) * curve_z * curvature_factor;

    */
	// 4. Trasformazione finale
	gl_Position = matrix * world_position;
}
