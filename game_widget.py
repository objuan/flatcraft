import os
import struct
import ctypes
import math
import random  # Richiesto per il blocco holding casuale e il tasto R (teleport)

# 1. FORZIAMO IL CONTESTO OPENGL ES 3.0
os.environ['KIVY_GL_BACKEND'] = 'sdl2'
os.environ['KIVY_GL_VERSION'] = '3.0'
os.environ['KIVY_GL_PROFILE'] = 'core'

from kivy.uix.widget import Widget
from kivy.core.window import Window
from kivy.clock import Clock
from kivy.uix.button import Button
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
        #self.program = None
       # self.vbo = None
       # self.vao = None
        self.init=False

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

    def init_game(self):
        pass

    def update_game(self, delta_time):
        pass

    def render_game(self):
        pass

    # --- SISTEMA DI INPUT TASTIERA DI KIVY ---
    
    def on_touch_down(self, touch):
        # 1. PROTEZIONE UI: Se l'utente clicca sul bottone o su un altro widget di Kivy, 
        # non fare nulla a livello di gameplay.
        if self.collide_point(*touch.pos):
            # Se ci sono altri widget sopra (come il Button), Kivy lo gestisce da solo.
            # Ma se il mouse non è catturato, usiamo il primo click SOLO per catturarlo.
            if not self.mouse_captured:
                # Controlliamo se ha cliccato proprio sul widget di gioco e non sulla UI
                # (I bottoni ereditano FloatLayout, quindi facciamo gestire la propagazione)
                for child in self.parent.children:
                    if isinstance(child, Button) and child.collide_point(*touch.pos):
                        return super().on_touch_down(touch)
                
                self.mouse_captured = True
                print("Mouse catturato! Ora puoi muovere la visuale e interagire con i blocchi.")
                return True # Consumiamo l'evento

        if not self.mouse_captured:
            return super().on_touch_down(touch)
       
        return self._on_touch_down(touch)

    def on_touch_move(self, touch):
        # Corrisponde sia a on_mouse_motion (quando trascini) che a on_mouse_drag di Pyglet
        if not self.mouse_captured:
            return super().on_touch_move(touch)

        return self._on_touch_move(touch)


     ###########

    def _on_touch_press(self, touch):
        pass

    def _on_touch_move(self, touch):
        pass

    def on_key_press(self, window, keycode, scancode, text, modifiers):
        pass

    def on_key_release(self, window, keycode, scancode):

       pass


    ###########

    def update_rect_size(self, instance, width, height):
        self.bg_rect.size = (width, height)

    def update_frame(self, dt):
        self.elapsed_time += dt
        self.canvas.ask_update()

    # ----------------------------------------

    def init_gl_and_draw(self, instr):
        if not self.init:
            self.init=True
            self.init_game()
            Clock.schedule_interval(self.update_game, 1 / 60.)

      
        glViewport(0, 0, int(Window.width), int(Window.height))
        glDisable(GL_BLEND)
        
        glClear(GL_DEPTH_BUFFER_BIT)

        self.render_game()
        glEnable(GL_BLEND)
    