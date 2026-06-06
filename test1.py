import os
import struct
import ctypes


# 1. FORZIAMO IL CONTESTO OPENGL ES 3.0
os.environ['KIVY_GL_BACKEND'] = 'sdl2'
os.environ['KIVY_GL_VERSION'] = '3.0'
os.environ['KIVY_GL_PROFILE'] = 'core'

from kivy.app import App
from kivy.uix.widget import Widget
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.core.window import Window
from kivy.clock import Clock
from kivy.graphics import Callback, Color, Rectangle

from kivy.graphics.opengl import (
    glUseProgram, glDrawArrays, GL_TRIANGLES, glViewport, glDisable, glEnable, GL_BLEND,
    glGenBuffers, glBindBuffer, glBufferData, glEnableVertexAttribArray, glVertexAttribPointer,
    glGetUniformLocation, glUniform1f,
    GL_ARRAY_BUFFER, GL_STATIC_DRAW, GL_FLOAT, GL_FALSE, glClear, GL_DEPTH_BUFFER_BIT
)

# --- CARICAMENTO DINAMICO DEI VAO ---
try:
    ogl = ctypes.windll.opengl32
    wglGetProcAddress = ogl.wglGetProcAddress
    wglGetProcAddress.argtypes = [ctypes.c_char_p]
    wglGetProcAddress.restype = ctypes.c_void_p

    def get_gl_func(name, restype, argtypes):
        address = wglGetProcAddress(name.encode('utf-8'))
        if not address:
            raise ImportError(f"Funzione OpenGL non supportata: {name}")
        func_type = ctypes.WINFUNCTYPE(restype, *argtypes)
        return func_type(address)

    _glGenVertexArrays = get_gl_func("glGenVertexArrays", None, [ctypes.c_int, ctypes.POINTER(ctypes.c_uint)])
    _glBindVertexArray = get_gl_func("glBindVertexArray", None, [ctypes.c_uint])

    def glGenVertexArrays(n):
        arr = (ctypes.c_uint * n)()
        _glGenVertexArrays(n, arr)
        return list(arr)

    def glBindVertexArray(vao_id):
        _glBindVertexArray(vao_id)

except Exception as e:
    raise ImportError(f"Impossibile mappare i VAO: {e}")

from renderer.render_kivy import KivyShader

class CustomTriangleWidget(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.program = None
        self.vbo = None
        self.vao = None
        
        # Gestione del tempo per l'animazione dello shader
        self.time_location = -1
        self.elapsed_time = 0.0

        # Disegniamo lo sfondo grigio con Kivy e agganciamo il ciclo di disegno
        with self.canvas.before:
            Color(0.15, 0.15, 0.15, 1.0)
            self.bg_rect = Rectangle(size=Window.size, pos=(0,0))
            Callback(self.init_gl_and_draw)

        Window.bind(on_resize=self.update_rect_size)
        
        # Aggiornamento ad OGNI FRAME (0 indica la massima frequenza possibile)
        Clock.schedule_interval(self.update_frame, 0)

    def update_rect_size(self, instance, width, height):
        self.bg_rect.size = (width, height)

    def update_frame(self, dt):
        # Accumuliamo il Delta Time reale (frazioni di secondo passate dall'ultimo frame)
        self.elapsed_time += dt
        # Forziamo Kivy a ridisegnare il Canvas, scatenando init_gl_and_draw
        self.canvas.ask_update()

    def init_gl_and_draw(self, instr):
        if self.program is None:
            # Carichiamo i tuoi shader usando la classe personalizzata
            self.program = KivyShader("shaders/vert2.glsl", "shaders/frag1.glsl")

            # Cerchiamo la posizione dell'uniforme nello shader usando i bytes b""
            self.time_location = glGetUniformLocation(self.program.program, b"u_time")
            print(f"Uniform 'u_time' trovata alla location: {self.time_location}")

            # Configurazione del VAO e VBO
            vaos = glGenVertexArrays(1)
            self.vao = vaos[0]
            glBindVertexArray(self.vao)

            vertices = [
                 0.0,  0.5,  0.0,
                -0.5, -0.5,  0.0,
                 0.5, -0.99, 0.0
            ]
            binary_vertices = struct.pack('9f', *vertices)

            buffers = glGenBuffers(1)
            self.vbo = buffers[0]

            glBindBuffer(GL_ARRAY_BUFFER, self.vbo)
            glBufferData(GL_ARRAY_BUFFER, len(binary_vertices), binary_vertices, GL_STATIC_DRAW)

            glEnableVertexAttribArray(0)
            glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 0, 0)
            
            glBindVertexArray(0)
            glBindBuffer(GL_ARRAY_BUFFER, 0)

        # --- REPARTO DISEGNO ANIMATO ---
        glViewport(0, 0, int(Window.width), int(Window.height))
        glDisable(GL_BLEND)
        
        glClear(GL_DEPTH_BUFFER_BIT)

        glUseProgram(self.program.program)
        
        # Inviamo il tempo corrente alla GPU per calcolare i colori mutabili
        if self.time_location != -1:
            glUniform1f(self.time_location, self.elapsed_time)

        glBindVertexArray(self.vao)
        glDrawArrays(GL_TRIANGLES, 0, 3)

        # --- RIPRISTINO STATO PER KIVY ---
        glBindVertexArray(0)
        glUseProgram(0)
        glEnable(GL_BLEND)


class MyApp(App):
    def build(self):
        root = FloatLayout()

        # 1. Il widget con il triangolo 3D animato (sullo sfondo)
        triangle_render = CustomTriangleWidget()
        root.add_widget(triangle_render)

        # 2. L'interfaccia UI (in primo piano)
        btn = Button(
            text="Interazione UI",
            size_hint=(None, None),
            size=(200, 60),
            pos_hint={'center_x': 0.5, 'top': 0.9}
        )
        btn.bind(on_release=self.on_button_click)
        root.add_widget(btn)

        return root

    def on_button_click(self, instance):
        print("Il bottone risponde ai click mentre il triangolo pulsa di colore!")


if __name__ == '__main__':
    MyApp().run()