#version 300 es
precision mediump float;

// Riceve la coordinata del vertice da Python (location = 0)
layout (location = 0) in vec3 aPos;

void main() {
    gl_Position = vec4(aPos, 1.0);
}