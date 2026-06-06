
from noise import pnoise2
from .chunk import Chunk
from .constants import *

class World:
    def __init__(self):
        self.chunks={}

    def get_chunk(self,cx,cz):
        if (cx,cz) not in self.chunks:
            c=Chunk()
            self.generate_chunk(cx,cz,c)
            self.chunks[(cx,cz)] = c
        return self.chunks[(cx,cz)]

    def generate_chunk(self,cx,cz,chunk):
        for lx in range(CHUNK_SIZE):
            for lz in range(CHUNK_SIZE):
                wx=cx*CHUNK_SIZE+lx
                wz=cz*CHUNK_SIZE+lz
                h=int(pnoise2(wx*0.02,wz*0.02,octaves=4)*15+40)
                for y in range(h):
                    chunk.blocks[lx,y,lz]=STONE if y<h-4 else DIRT
                chunk.blocks[lx,h,lz]=GRASS

    def get_block(self,x,y,z):
        cx=x//CHUNK_SIZE
        cz=z//CHUNK_SIZE
        c=self.get_chunk(cx,cz)
        return c.blocks[x%CHUNK_SIZE,y,z%CHUNK_SIZE]

    def set_block(self,x,y,z,v):
        cx=x//CHUNK_SIZE
        cz=z//CHUNK_SIZE
        c=self.get_chunk(cx,cz)
        c.blocks[x%CHUNK_SIZE,y,z%CHUNK_SIZE]=v
        c.dirty=True
