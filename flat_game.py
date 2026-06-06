import os
import struct
import ctypes
import math
import random  # Richiesto per il blocco holding casuale e il tasto R (teleport)

from kivy.app import App
from kivy.uix.widget import Widget
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout

from game_widget import GameWidget,GL_TEXTURE_2D_ARRAY
from kivy.uix.slider import Slider

from physics.hit import HitRay
from renderer.render_kivy import KivyShader, RenderPlatform_kivy
from renderer.render_utils import RenderPlatform
from world.world import World
from world.common import CHUNK_HEIGHT, CHUNK_LENGTH, CHUNK_WIDTH
from entity.player import SPRINTING_SPEED, WALKING_SPEED, Player
#from world.hitray import HitRay # o ovunque sia definito nel tuo progetto
from kivy.properties import StringProperty, ObjectProperty

from kivy.graphics.opengl import (
    glUseProgram, glDrawArrays, GL_TRIANGLES, glViewport, glDisable, glEnable, GL_BLEND, GL_TEXTURE0, glBindTexture,
    glGenBuffers, glBindBuffer, glBufferData, glEnableVertexAttribArray, glVertexAttribPointer,
    glGetUniformLocation, glUniform1f, glUniform1i, glActiveTexture,
    GL_ARRAY_BUFFER, GL_STATIC_DRAW, GL_FLOAT, GL_FALSE, glClear, GL_DEPTH_BUFFER_BIT, GL_DEPTH_TEST, GL_CULL_FACE
)

##################################################################

class FlatCraftGameWidget(GameWidget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.shader = None
        self.holding = 1  # Variabile per il blocco in mano (Minecraft style)
        self.pressed_keys = set()


    def init_game(self):

        #print(self.bg_rect.size[0])

        RenderPlatform.imp = RenderPlatform_kivy()

        self.shader = KivyShader("shaders/vert.glsl", "shaders/frag.glsl")
        self.shader_sampler_location = self.shader.find_uniform(b"texture_array_sampler")
        self.shader.use()

        self.world = World()
        self.player = Player(self.world, self.shader, self.bg_rect.size[0], self.bg_rect.size[1])

        #Clock.schedule_interval(self.update_game, 1 / 60.)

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

        glBindTexture(GL_TEXTURE_2D_ARRAY,0)

        self.player.draw()

        glDisable(GL_DEPTH_TEST)
        glDisable(GL_CULL_FACE)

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

        #print("on_key_press",scancode)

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

        #print("on_key_release",scancode)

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




    # ----------------------------------------
    def _on_touch_down(self, touch):


        # 2. GESTIONE INTERAZIONE BLOCCHI (BREAK / PLACE / PICK)
        # mappatura bottoni Kivy: touch.button può essere 'left', 'right', 'middle'
        button = getattr(touch, 'button', 'left')

        #print(button)

        def hit_callback(current_block, next_block):
            if button == 'right':
                self.world.try_set_block(current_block, self.holding, self.player.collider)
            elif button == 'left':
                self.world.set_block(next_block, 0)
            elif button == 'middle':
                self.holding = self.world.get_block_number(next_block)

        # Prendiamo la posizione degli occhi del giocatore (Raycasting)
        x, y, z = self.player.position
        y += self.player.eyelevel

        # Inizializziamo il raggio visivo (Assicurati che HitRay sia importato)

        HIT_RANGE = 5 # Definisci il raggio d'azione se non lo hai globale

        hit_ray = HitRay(self.world, self.player.rotation, (x, y, z))

        while hit_ray.distance < HIT_RANGE:
            if hit_ray.step(hit_callback):
                break

        return True

    def _on_touch_move(self, touch):

        # In Kivy calcoliamo il delta (dx, dy) usando la posizione precedente del tocco (px, py)
        dx = touch.x - touch.px
        dy = touch.y - touch.py

        sensitivity = 0.004

        # Aggiorniamo la rotazione del player
        self.player.rotation[0] += dx * sensitivity
        self.player.rotation[1] += dy * sensitivity

        # Limitiamo lo sguardo alto/basso (clamping) per evitare di capovolgere la telecamera
        # math.tau / 4 corrisponde a 90 gradi (π/2)
        limit = math.tau / 4
        self.player.rotation[1] = max(-limit, min(limit, self.player.rotation[1]))

        return True

    #
    def on_slider_change(self, instance, value):
        # 'value' contiene il float corrente dello slider (es. 0.00025)
        # Stampa il valore in console per monitorarlo durante i test
        print(f"Nuovo fattore di curvatura: {value}")

        # Salva il valore nella variabile che passi all'uniform dello shader
        self.player.curvature_factor = value

##############################################

class RootWidget(FloatLayout):
    shader_btn = ObjectProperty(None)
    shader_widget = ObjectProperty(None)

    def __init__(self, **kwargs):
        super(RootWidget, self).__init__(**kwargs)

        #self.shader_btn.bind(on_release=self.change)

    def change(self, *largs):
        self.shader_widget.fs = next(self.shaders)


class MyApp(App):
    def build1(self):
        return RootWidget()

    def build(self):
        root = FloatLayout()

        game = FlatCraftGameWidget()
        root.add_widget(game)

        curvature_slider = Slider(
            min=0.0,                  # Valore minimo (nessuna curvatura)
            max=0.1,                # Valore massimo (regolalo in base ai tuoi test)
            value=0.001,             # Valore iniziale dello slider
            size_hint=(None, None),
            size=(300, 20),           # Leggermente più largo del bottone per comodità
            pos_hint={'center_x': 0.5, 'top': 0.99}
        )
        curvature_slider.bind(value=game.on_slider_change)
        root.add_widget(curvature_slider)

        btn = Button(
            text="Interazione UI",
            size_hint=(None, None),
            size=(200, 60),
            pos_hint={'center_x': 0.5, 'top': 0.9}
        )
        btn.bind(on_release=self.on_button_click)
        #root.add_widget(btn)

        return root

    def build2(self):
        r = FlatCraftGameWidget()
        return r

    def on_button_click(self, instance):
        print("Il bottone risponde ai click mentre il triangolo pulsa di colore!")


if __name__ == '__main__':
    MyApp().run()
