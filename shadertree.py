import math
import os
# 1. Forza Kivy a usare OpenGL ES 3.0
os.environ['KIVY_GL_BACKEND'] = 'sdl2'
os.environ['KIVY_GL_VERSION'] = '3.0'

# 2. (Opzionale ma consigliato su Desktop) Richiedi un profilo Core moderno
# Questo dice ai driver video di caricare le funzioni moderne (GLES3/GL3+)
os.environ['KIVY_GL_PROFILE'] = 'core'
import ctypes
from kivy.clock import Clock
from kivy.app import App
from kivy.uix.floatlayout import FloatLayout
from kivy.core.window import Window  # side effects needed by Shader
from kivy.properties import StringProperty, ObjectProperty
from kivy.graphics import (RenderContext, Fbo, Color, ClearColor, ClearBuffers,
        Rectangle)
from kivy.graphics.transformation import Matrix
from kivy.graphics.opengl import glEnable, glDisable, GL_DEPTH_TEST,GL_CULL_FACE, \
        glDrawArrays,glUseProgram,GL_TRIANGLES,glViewport,GL_BLEND
from kivy.graphics import RenderContext, Callback, PushMatrix, PopMatrix, \
    Color, Translate, Rotate, Mesh, UpdateNormalMatrix
from kivy.graphics.opengl import glGetString, GL_VERSION

from kivy.uix.widget import Widget

import itertools
from kivy.resources import resource_find
import struct

from renderer.render_kivy import KivyShader, RenderPlatform_kivy
from renderer.render_utils import RenderPlatform
from world.world import World
from world.common import CHUNK_HEIGHT, CHUNK_LENGTH, CHUNK_WIDTH
from entity.player import SPRINTING_SPEED, WALKING_SPEED, Player

from kivy.graphics.opengl import (
    glUseProgram, glDrawArrays, GL_TRIANGLES,
    glCreateShader, glCreateProgram, glShaderSource, glCompileShader,
    glAttachShader, glLinkProgram, glGetShaderInfoLog,
    GL_VERTEX_SHADER, GL_FRAGMENT_SHADER
)
from kivy.graphics.opengl import (
    glUseProgram, glDrawArrays, GL_TRIANGLES, glViewport, glDisable, glEnable, GL_BLEND,
    glCreateShader, glCreateProgram, glShaderSource, glCompileShader, glAttachShader, glLinkProgram,
    glGenBuffers, glBindBuffer, glBufferData, glEnableVertexAttribArray, glVertexAttribPointer,
    GL_VERTEX_SHADER, GL_FRAGMENT_SHADER, GL_ARRAY_BUFFER, GL_STATIC_DRAW, GL_FLOAT, GL_FALSE
)
from kivy.graphics.opengl import (
    glUseProgram, glDrawArrays, GL_TRIANGLES, glViewport, glDisable, glEnable, GL_BLEND,
    glCreateShader, glCreateProgram, glShaderSource, glCompileShader, glAttachShader, glLinkProgram,
    glGenBuffers, glBindBuffer, glBufferData, glEnableVertexAttribArray, glVertexAttribPointer,
    GL_VERTEX_SHADER, GL_FRAGMENT_SHADER, GL_ARRAY_BUFFER, GL_STATIC_DRAW, GL_FLOAT, GL_FALSE,
    glClearColor, glClear, GL_COLOR_BUFFER_BIT, GL_DEPTH_BUFFER_BIT
)

from OpenGL.GL import GL_TEXTURE0, glActiveTexture, glBindTexture, glClearColor, glTexImage3D, glTexSubImage3D, GL_TEXTURE_2D_ARRAY, glUniform1i


# --- CARICAMENTO DINAMICO DEI VAO (FUNZIONI MANCANTI IN KIVY) ---
try:
    ogl = ctypes.windll.opengl32
    wglGetProcAddress = ogl.wglGetProcAddress
    wglGetProcAddress.argtypes = [ctypes.c_char_p]
    wglGetProcAddress.restype = ctypes.c_void_p

    # Estrattore di funzioni moderne dai driver della scheda video
    def get_gl_func(name, restype, argtypes):
        address = wglGetProcAddress(name.encode('utf-8'))
        if not address:
            raise ImportError(f"Funzione OpenGL non supportata dai driver: {name}")
        func_type = ctypes.WINFUNCTYPE(restype, *argtypes)
        return func_type(address)

    # Recuperiamo le funzioni C native per la gestione dei VAO
    _glGenVertexArrays = get_gl_func("glGenVertexArrays", None, [ctypes.c_int, ctypes.POINTER(ctypes.c_uint)])
    _glBindVertexArray = get_gl_func("glBindVertexArray", None, [ctypes.c_uint])

    # Creiamo i wrapper Python puliti da usare nel widget
    def glGenVertexArrays(n):
        # Alloca lo spazio per l'ID del VAO
        arr = (ctypes.c_uint * n)()
        _glGenVertexArrays(n, arr)
        return list(arr)

    def glBindVertexArray(vao_id):
        _glBindVertexArray(vao_id)

except Exception as e:
    raise ImportError(f"Impossibile mappare le funzioni VAO di OpenGL 3.0: {e}")

print(f"Versione GL Effettiva in uso: {glGetString(GL_VERSION).decode('utf-8')}")

vertices = [
                 0.0,  0.5,  0.0,  # Vertice in alto al centro
                -0.5, -0.99,  0.0,  # Vertice in basso a sinistra
                 0.5, -0.5,  0.0   # Vertice in basso a destra
            ]

binary_vertices = struct.pack('9f', *vertices)

buffers = glGenBuffers(1)
vbo = buffers[0]

glBindBuffer(GL_ARRAY_BUFFER, vbo)
glBufferData(GL_ARRAY_BUFFER, len(binary_vertices), binary_vertices, GL_STATIC_DRAW)

glEnableVertexAttribArray(0)
glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 0, 0)
            
 # Sblocchiamo il buffer per sicurezza
glBindBuffer(GL_ARRAY_BUFFER, 0)

##########################

class GameWidget(Widget):
    def __init__(self, **kwargs):

        RenderPlatform.imp = RenderPlatform_kivy()  
        
        self.mouse_captured=False

        self.canvas = RenderContext(compute_normal_mat=True)
        self.canvas.shader.source = resource_find('simple.glsl')
        #self.scene = ObjFile(resource_find("monkey.obj"))
        super(GameWidget, self).__init__(**kwargs)
        with self.canvas:
            self.cb = Callback(self.setup_gl_context)
            PushMatrix()
            self.setup_scene()
            PopMatrix()
            self.cb = Callback(self.reset_gl_context)

        # 2. Pianifica il callback da eseguire AD OGNI FRAME
        # Passando 0, la funzione viene chiamata il prima possibile (60fps+)
        Clock.schedule_interval(self.on_draw, 0)

        Clock.schedule_interval(self.update, 1 / 60.)

        self.shader1 =  KivyShader("shaders/vert1.glsl", "shaders/frag1.glsl")

        ###############
        self.shader =  KivyShader("shaders/vert.glsl", "shaders/frag.glsl")
        self.shader_sampler_location = self.shader.find_uniform(b"texture_array_sampler")
        self.shader.use()

        self.world = World()
        self.player = Player(self.world, self.shader, self.width, self.height)

        

    def update(self, delta_time):
        #print(f"FPS: {1.0 / delta_time}")

        if not self.mouse_captured:
            self.player.input = [0, 0, 0]

        self.player.update(delta_time)

		# Load the closest chunk which hasn't been loaded yet.

        x, y, z = self.player.position
        closest_chunk = None
        min_distance = math.inf

        for chunk_pos, chunk in self.world.chunks.items():
            if chunk.loaded:
                    continue

            cx, cy, cz = chunk_pos

            cx *= CHUNK_WIDTH
            cy *= CHUNK_HEIGHT
            cz *= CHUNK_LENGTH

            dist = (cx - x) ** 2 + (cy - y) ** 2 + (cz - z) ** 2

            if dist < min_distance:
                min_distance = dist
                closest_chunk = chunk

        if closest_chunk is not None:
            closest_chunk.update_subchunk_meshes()
            closest_chunk.update_mesh()


    def setup_gl_context(self, *args):
        glEnable(GL_DEPTH_TEST)

        print("OpenGL context initialized.",args)

    def reset_gl_context(self, *args):
        glDisable(GL_DEPTH_TEST)

    def update_glsl(self, delta):
        return
        asp = self.width / float(self.height)
        proj = Matrix().view_clip(-asp, asp, -1, 1, 1, 100, 1)
        self.canvas['projection_mat'] = proj
        self.canvas['diffuse_light'] = (1.0, 1.0, 0.8)
        self.canvas['ambient_light'] = (0.1, 0.1, 0.1)
        self.rot.angle += delta * 100

    def on_draw(self,delta):
        self.player.update_matrices()

        self.shader1.use()

        glDrawArrays(GL_TRIANGLES, 0, 3)
    
        # 4. Disattiva lo shader per non rompere il rendering interno di Kivy
        glUseProgram(0)

		# bind textures
        '''
        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D_ARRAY, self.world.texture_manager.texture_array)
        glUniform1i(self.shader_sampler_location, 0)

		# draw stuff

        glEnable(GL_DEPTH_TEST)
        glEnable(GL_CULL_FACE)

        glClearColor(1.0, 0.0, 0.0, 0.0)
		#self.clear()
        self.world.draw()

		#gl.glFinish()
        '''


    def setup_scene(self):
        Color(1, 0, 1, 1)
        PushMatrix()

        print("Setting up scene...  ")
        '''
        Color(1, 1, 1, 1)
        PushMatrix()
        Translate(0, 0, -3)
        self.rot = Rotate(1, 0, 1, 0)

        
        m = list(self.scene.objects.values())[0]
        UpdateNormalMatrix()
        self.mesh = Mesh(
            vertices=m.vertices,
            indices=m.indices,
            fmt=m.vertex_format,
            mode='triangles',
        )
        '''
        PopMatrix()

class RootWidget(FloatLayout):
    shader_btn = ObjectProperty(None)
    shader_widget = ObjectProperty(None)

    def __init__(self, **kwargs):
        super(RootWidget, self).__init__(**kwargs)

        self.shader_btn.bind(on_release=self.change)

    def change(self, *largs):
        print("ddd")
        #self.shader_widget.fs = next(self.shaders)


class ShaderTreeApp(App):
    def build(self):
        return RootWidget()


if __name__ == '__main__':
    ShaderTreeApp().run()
