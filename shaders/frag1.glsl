#version 300 es
precision mediump float;

// Riceviamo il tempo trascorso da Python
uniform float u_time;

out vec4 fragColor;

void main() {
    // Calcoliamo i canali RGB animati usando sin e cos per oscillare tra 0.0 e 1.0
    float r = sin(u_time) * 0.5 + 0.5;
    float g = cos(u_time * 1.3) * 0.5 + 0.5;
    float b = sin(u_time * 0.7) * 0.5 + 0.5;
    
    fragColor = vec4(r, g, b, 1.0);
}