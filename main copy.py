import os
import struct
import ctypes
import math
import random  # Richiesto per il blocco holding casuale e il tasto R (teleport)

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
    glUseProgram, glDrawArrays, GL_TRIANGLES, glViewport, glDisable, glEnable, GL_BLEND, GL_TEXTURE0, glBindTexture,
    glGenBuffers, glBindBuffer, glBufferData, glEnableVertexAttribArray, glVertexAttribPointer,
    glGetUniformLocation, glUniform1f, glUniform1i, glActiveTexture,
    GL_ARRAY_BUFFER, GL_STATIC_DRAW, GL_FLOAT, GL_FALSE, glClear, GL_DEPTH_BUFFER_BIT, GL_DEPTH_TEST, GL_CULL_FACE
)
from OpenGL.GL import glTexImage3D, glTexSubImage3D, GL_TEXTURE_2D_ARRAY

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

##################################################################

from renderer.render_kivy import KivyShader, RenderPlatform_kivy
from renderer.render_utils import RenderPlatform
from world.world import World
from world.common import CHUNK_HEIGHT, CHUNK_LENGTH, CHUNK_WIDTH
from entity.player import SPRINTING_SPEED, WALKING_SPEED, Player

##################################################################

class GameWidget(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.mouse_captured = False
        self.shader = None
        self.holding = 1  # Variabile per il blocco in mano (Minecraft style)
        self.pressed_keys = set()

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

        # BINDING DELLA TASTIERA DI KIVY
        Window.bind(on_key_down=self.on_key_press)
        Window.bind(on_key_up=self.on_key_release)
        Window.bind(on_resize=self.update_rect_size)
        
        # Aggiornamento ad OGNI FRAME (0 indica la massima frequenza possibile)
        Clock.schedule_interval(self.update_frame, 0)

    def on_touch_down(self, touch):
        # Quando l'utente clicca fuori dal bottone di Kivy, cattura il mouse per camminare
        if not self.mouse_captured:
            self.mouse_captured = True
            print("Mouse catturato! Ora puoi muoverti con W, A, S, D, SPACE, SHIFT.")
        return super().on_touch_down(touch)

    def init_game(self):
        #print(self.bg_rect.size[0])

        RenderPlatform.imp = RenderPlatform_kivy()  

        self.shader = KivyShader("shaders/vert.glsl", "shaders/frag.glsl")
        self.shader_sampler_location = self.shader.find_uniform(b"texture_array_sampler")
        self.shader.use()

        self.world = World()
        self.player = Player(self.world, self.shader, self.bg_rect.size[0], self.bg_rect.size[1])

        Clock.schedule_interval(self.update_game, 1 / 60.)

    def update_game(self, delta_time):
        if not self.mouse_captured:
            self.player.input = [0, 0, 0]

        self.player.update(delta_time)

        # Carica il chunk più vicino non ancora caricato
        x, y, z = self.player.position
        closest_chunk = None
        min_distance = math.inf

        #print(self.player.mv_matrix.data)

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

    def render_game(self):
        self.shader.use()
        self.player.update_matrices()

        # bind textures

        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D_ARRAY, self.world.texture_manager.texture_array)
        glUniform1i(self.shader_sampler_location, 0)

		# draw stuff

        glEnable(GL_DEPTH_TEST)
        glEnable(GL_CULL_FACE)

        self.world.draw()

    def update_rect_size(self, instance, width, height):
        self.bg_rect.size = (width, height)

    def update_frame(self, dt):
        self.elapsed_time += dt
        self.canvas.ask_update()

    # --- SISTEMA DI INPUT TASTIERA DI KIVY ---
    
    def on_key_press(self, window, keycode, scancode, text, modifiers):
        if not self.mouse_captured:
            return

        if scancode in self.pressed_keys:
            return
        self.pressed_keys.add(scancode)

        # keycode[1] restituisce la stringa del tasto (es: 'w', 'a', 'space', 'lshift', 'lctrl')
        if isinstance(keycode, tuple):
            key_name = keycode[1]
        else:
            # Gestione di ripiego se Kivy passa solo l'ID numerico
            key_name = text if text else str(keycode)

        print("on_key_press",scancode)

        if scancode ==7:
            self.player.input[0] += 1
        elif scancode == 4:
            self.player.input[0] -= 1
        elif scancode == 26:
            self.player.input[2] += 1
        elif scancode == 22:
            self.player.input[2] -= 1

        elif scancode == 44: #space
            self.player.input[1] += 1
        elif scancode == 225: #lshift
            self.player.input[1] -= 1
        elif scancode == 224: #lctrl
            self.player.target_speed = SPRINTING_SPEED

        elif scancode == 9: #'f':
            self.player.flying = not self.player.flying

        elif scancode == 10: #g
            self.holding = random.randint(1, len(self.world.block_types) - 1)

        elif scancode ==  18: #'o':
            self.world.save.save()

        elif scancode == 21: #'r':
            max_y = 0
            max_x, max_z = (0, 0)
            min_x, min_z = (0, 0)

            for pos in self.world.chunks:
                tx, ty, tz = pos
                max_y = max(max_y, (ty + 1) * CHUNK_HEIGHT)
                max_x = max(max_x, (tx + 1) * CHUNK_WIDTH)
                min_x = min(min_x, tx * CHUNK_WIDTH)
                max_z = max(max_z, (tz + 1) * CHUNK_LENGTH)
                min_z = min(min_z, tz * CHUNK_LENGTH)

            rx = random.randint(min_x, max_x)
            rz = random.randint(min_z, max_z)

            for ry in range(CHUNK_HEIGHT - 1, -1, -1):
                if not self.world.get_block_number((rx, ry, rz)):
                    continue
                self.player.teleport((rx, ry + 1, rz))
                break

        elif key_name == 92: #'escape':
            self.mouse_captured = False
            print("Mouse rilasciato. Controlli di movimento in pausa.")

    def on_key_release(self, window, keycode, scancode):

        if scancode in self.pressed_keys:
            self.pressed_keys.remove(scancode)

        if not self.mouse_captured:
            return

        
        if isinstance(keycode, tuple):
            key_name = keycode[1]
        else:
            # Gestione di ripiego se Kivy passa solo l'ID numerico
            key_name = keycode

        print("on_key_release",scancode)
        
        if scancode ==7:
            self.player.input[0] -= 1
        elif scancode == 4:
            self.player.input[0] += 1
        elif scancode == 26:
            self.player.input[2] -= 1
        elif scancode == 22:
            self.player.input[2] += 1

        elif scancode == 44: #space
            self.player.input[1] -= 1
        elif scancode == 225: #lshift
            self.player.input[1] += 1
        elif scancode == 224: #lctrl
            self.player.target_speed = WALKING_SPEED


        print(self.player.input)

    # ----------------------------------------

    def init_gl_and_draw(self, instr):
        if self.shader is None:
            self.init_game()

        if self.program is None:
            self.program = KivyShader("shaders/vert2.glsl", "shaders/frag1.glsl")
            self.time_location = glGetUniformLocation(self.program.program, b"u_time")
            print(f"Uniform 'u_time' trovata alla location: {self.time_location}")

            vaos = glGenVertexArrays(1)
            self.vao = vaos[0]
            glBindVertexArray(self.vao)

            vertices = [
                 0.0,  0.5,  0.0,
                -0.5, -0.5,  0.0,
                 0.5, -0.5,  0.0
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

        glViewport(0, 0, int(Window.width), int(Window.height))
        glDisable(GL_BLEND)
        
        glClear(GL_DEPTH_BUFFER_BIT)

        glUseProgram(self.program.program)
        
        if self.time_location != -1:
            glUniform1f(self.time_location, self.elapsed_time)

        glBindVertexArray(self.vao)
        glDrawArrays(GL_TRIANGLES, 0, 3)

        glBindVertexArray(0)
        glUseProgram(0)
        
        self.render_game()
        glEnable(GL_BLEND)


class MyApp(App):
    def build(self):
        root = FloatLayout()

        triangle_render = GameWidget()
        root.add_widget(triangle_render)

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