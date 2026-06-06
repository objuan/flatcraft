import ctypes
import array
import math
#import numpy as np
#import pyglet.gl as gl

from world.common import CHUNK_HEIGHT, CHUNK_LENGTH, CHUNK_WIDTH, SUBCHUNK_HEIGHT, SUBCHUNK_LENGTH, SUBCHUNK_WIDTH
from world.subchunk import Subchunk 
from renderer.render_utils import RenderPlatform    

'''
def send_mesh_data_to_gpu(self):

    if not self.index_count:
        return

    gl.glBindVertexArray(self.vao)

    vertices = np.asarray(
        self.vertex_data,
        dtype=np.float32
    )

    indices = np.asarray(
        self.indices,
        dtype=np.uint32
    )

    gl.glBindBuffer(
        gl.GL_ARRAY_BUFFER,
        self.vbo
    )

    gl.glBufferData(
        gl.GL_ARRAY_BUFFER,
        vertices.nbytes,
        vertices.ctypes.data_as(ctypes.c_void_p),
        gl.GL_STATIC_DRAW
    )

    stride = 7 * ctypes.sizeof(gl.GLfloat)

    gl.glVertexAttribPointer(
        0,
        3,
        gl.GL_FLOAT,
        gl.GL_FALSE,
        stride,
        ctypes.c_void_p(0)
    )

    gl.glVertexAttribPointer(
        1,
        3,
        gl.GL_FLOAT,
        gl.GL_FALSE,
        stride,
        ctypes.c_void_p(3 * 4)
    )

    gl.glVertexAttribPointer(
        2,
        1,
        gl.GL_FLOAT,
        gl.GL_FALSE,
        stride,
        ctypes.c_void_p(6 * 4)
    )

    gl.glEnableVertexAttribArray(0)
    gl.glEnableVertexAttribArray(1)
    gl.glEnableVertexAttribArray(2)

    gl.glBindBuffer(
        gl.GL_ELEMENT_ARRAY_BUFFER,
        self.ibo
    )

    gl.glBufferData(
        gl.GL_ELEMENT_ARRAY_BUFFER,
        indices.nbytes,
        indices.ctypes.data_as(ctypes.c_void_p),
        gl.GL_STATIC_DRAW
    )
'''

def update_mesh(self):

    self.vertex_data = []
    self.indices = []

    vertex_offset = 0

    for subchunk in self.subchunks.values():

        self.vertex_data.extend(
            subchunk.vertex_data
        )

        for idx in subchunk.indices:
            self.indices.append(
                idx + vertex_offset
            )

        vertex_offset += (
            len(subchunk.vertex_data) // 7
        )

    self.index_count = len(self.indices)

    RenderPlatform.send_mesh_data_to_gpu(self)

###################################################

class Chunk:

    def __init__(
        self,
        world,
        chunk_position
    ):

        self.world = world

        self.modified = False

        self.chunk_position = chunk_position

        self.position = (
            chunk_position[0] * CHUNK_WIDTH,
            chunk_position[1] * CHUNK_HEIGHT,
            chunk_position[2] * CHUNK_LENGTH
        )

        self.blocks = bytearray(
            CHUNK_WIDTH *
            CHUNK_HEIGHT *
            CHUNK_LENGTH
        )

        self.vertex_data = []
        self.indices = []
        self.index_count = 0

        self.subchunks = {}

        for x in range(
            CHUNK_WIDTH // SUBCHUNK_WIDTH
        ):
            for y in range(
                CHUNK_HEIGHT // SUBCHUNK_HEIGHT
            ):
                for z in range(
                    CHUNK_LENGTH // SUBCHUNK_LENGTH
                ):
                    self.subchunks[(x,y,z)] = (
                        Subchunk(
                            self,
                            (x,y,z)
                        )
                    )

        self.vao = RenderPlatform.createVAO()   
        self.vbo = RenderPlatform.createVBO()
        self.ibo = RenderPlatform.createVBO()

        '''
        self.vao = gl.GLuint()
        gl.glGenVertexArrays(
            1,
            ctypes.byref(self.vao)
        )
        
       
        self.vbo = gl.GLuint()
        gl.glGenBuffers(
            1,
            ctypes.byref(self.vbo)
        )

        self.ibo = gl.GLuint()
        gl.glGenBuffers(
            1,
            ctypes.byref(self.ibo)
        )
        '''

    def get_index(self,x,y,z):

        return (
            x * CHUNK_LENGTH * CHUNK_HEIGHT +
            z * CHUNK_HEIGHT +
            y
        )

    def get_block(self,x,y,z):

        return self.blocks[
            self.get_index(x,y,z)
        ]
    
    @property
    def loaded(self):

        return self.index_count > 0

    def set_block(
        self,
        x,
        y,
        z,
        block
    ):
        self.blocks[
            self.get_index(x,y,z)
        ] = block
    
    def copy_blocks(self, blocks):
        self.blocks[:] = blocks

    def update_subchunk_meshes(self):
        for subchunk_position in self.subchunks:
                subchunk = self.subchunks[subchunk_position]
                subchunk.update_mesh()

    def update_at_position(self, position):
        x, y, z = position

        lx = int(x % SUBCHUNK_WIDTH )
        ly = int(y % SUBCHUNK_HEIGHT)
        lz = int(z % SUBCHUNK_LENGTH)

        clx, cly, clz = self.world.get_local_position(position)

        sx = math.floor(clx / SUBCHUNK_WIDTH)
        sy = math.floor(cly / SUBCHUNK_HEIGHT)
        sz = math.floor(clz / SUBCHUNK_LENGTH)

        self.subchunks[(sx, sy, sz)].update_mesh()

        def try_update_subchunk_mesh(subchunk_position):
                    if subchunk_position in self.subchunks:
                        self.subchunks[subchunk_position].update_mesh()

        if lx == SUBCHUNK_WIDTH - 1: try_update_subchunk_mesh((sx + 1, sy, sz))
        if lx == 0: try_update_subchunk_mesh((sx - 1, sy, sz))

        if ly == SUBCHUNK_HEIGHT - 1: try_update_subchunk_mesh((sx, sy + 1, sz))
        if ly == 0: try_update_subchunk_mesh((sx, sy - 1, sz))

        if lz == SUBCHUNK_LENGTH - 1: try_update_subchunk_mesh((sx, sy, sz + 1))
        if lz == 0: try_update_subchunk_mesh((sx, sy, sz - 1))

    def update_mesh(self):
        update_mesh(self)


    def draw(self):

        if not self.loaded:
            return

        RenderPlatform.draw_mesh(self.vao, self.index_count )  

        '''
        gl.glBindVertexArray(
            self.vao
        )

        gl.glDrawElements(
            gl.GL_TRIANGLES,
            self.index_count,
            gl.GL_UNSIGNED_INT,
            None
        )
        '''

    