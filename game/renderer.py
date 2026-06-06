
from kivy.graphics.opengl import *
from .constants import *

class Renderer:

    TILE_W=64
    TILE_H=32

    def __init__(self,world):
        self.world=world

    def world_to_screen(self,x,y,z):
        sx=(x-z)*(self.TILE_W//2)
        sy=(x+z)*(self.TILE_H//2)-y*16
        return sx,sy

    def build_chunk_mesh(self,chunk):
        verts=[]
        for x in range(CHUNK_SIZE):
            for z in range(CHUNK_SIZE):
                for y in range(WORLD_HEIGHT):
                    if chunk.blocks[x,y,z]==0:
                        continue
                    verts.append((x,y,z))
        chunk.mesh=verts
        chunk.dirty=False

    def render(self):
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT)
        for chunk in self.world.chunks.values():
            if chunk.dirty:
                self.build_chunk_mesh(chunk)
            for x,y,z in chunk.mesh:
                self.draw_block(x,y,z)

    def draw_block(self,x,y,z):
        sx,sy=self.world_to_screen(x,y,z)
        # Qui va VBO/shader rendering reale
        pass
