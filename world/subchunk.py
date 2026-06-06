import world.chunk as chunk

from world.common import BLOCK_HEIGHT,CHUNK_WIDTH, CHUNK_HEIGHT, CHUNK_LENGTH, SUBCHUNK_HEIGHT, SUBCHUNK_LENGTH, SUBCHUNK_WIDTH

#from pyglet.gl import gl
from array import array


'''
vertex_array = np.frombuffer(
    self.vertex_data,
    dtype=np.float32
)

index_array = np.frombuffer(
    self.indices,
    dtype=np.uint32
)

'''
def can_render_face(
    parent_blocks,
    chunks,
    block_types,
    block_number,
    block_type,
    x_,
    y_,
    z_
):
    x = x_ % CHUNK_WIDTH
    y = y_ % CHUNK_HEIGHT
    z = z_ % CHUNK_LENGTH

    if (
        x == 0 or x == CHUNK_WIDTH - 1 or
        y == 0 or y == CHUNK_HEIGHT - 1 or
        z == 0 or z == CHUNK_LENGTH - 1
    ):
        chunk_position = (
            x_ // CHUNK_WIDTH,
            y_ // CHUNK_HEIGHT,
            z_ // CHUNK_LENGTH
        )

        if chunk_position in chunks:
            c_chunk = chunks[chunk_position]

            adj_number = c_chunk.blocks[
                x * CHUNK_LENGTH * CHUNK_HEIGHT +
                z * CHUNK_HEIGHT +
                y
            ]
        else:
            adj_number = 0

    else:
        adj_number = parent_blocks[
            x * CHUNK_LENGTH * CHUNK_HEIGHT +
            z * CHUNK_HEIGHT +
            y
        ]

    adj_type = block_types[adj_number]

    if adj_number == 0 or adj_type.transparent:

        if block_type.glass and adj_number == block_number:
            return False

        return True

    return False



class Subchunk:

    def __init__(self, parent, subchunk_position):

        self.parent = parent
        self.world = parent.world

        self.subchunk_position = subchunk_position

        self.local_position = (
            subchunk_position[0] * SUBCHUNK_WIDTH,
            subchunk_position[1] * SUBCHUNK_HEIGHT,
            subchunk_position[2] * SUBCHUNK_LENGTH
        )

        self.position = (
            parent.position[0] + self.local_position[0],
            parent.position[1] + self.local_position[1],
            parent.position[2] + self.local_position[2]
        )

        #self.vertex_data = []
        #self.indices = []
        self.vertex_data = array('f')
        self.indices = array('I')

    def update_mesh(self):
        #self.vertex_data.clear()
        #self.indices.clear()
        self.vertex_data = array("f")
        self.indices = array("I")

        chunks = self.world.chunks
        block_types = self.world.block_types

        parent_blocks = self.parent.blocks

        slx, sly, slz = self.local_position
        sx, sy, sz = self.position

        def add_face(face, block_type, x, y, z):

            vertex_positions = block_type.vertex_positions[face]
            tex_coords = block_type.tex_coords[face]
            shading_values = block_type.shading_values[face]

            start_vertex = len(self.vertex_data) // 7

            for i in range(4):

                world_y = y * BLOCK_HEIGHT

                self.vertex_data.extend([
                    vertex_positions[i * 3 + 0] + x,
                    vertex_positions[i * 3 + 1] * BLOCK_HEIGHT + world_y,
                    vertex_positions[i * 3 + 2] + z,

                    tex_coords[i * 3 + 0],
                    tex_coords[i * 3 + 1],
                    tex_coords[i * 3 + 2],

                    shading_values[i]
                ])

            self.indices.extend([
                start_vertex + 0,
                start_vertex + 1,
                start_vertex + 2,
                start_vertex + 0,
                start_vertex + 2,
                start_vertex + 3
            ])

        for local_x in range(SUBCHUNK_WIDTH):
            for local_y in range(SUBCHUNK_HEIGHT):
                for local_z in range(SUBCHUNK_LENGTH):

                    parent_lx = slx + local_x
                    parent_ly = sly + local_y
                    parent_lz = slz + local_z

                    block_number = parent_blocks[
                        parent_lx * CHUNK_LENGTH * CHUNK_HEIGHT +
                        parent_lz * CHUNK_HEIGHT +
                        parent_ly
                    ]

                    if not block_number:
                        continue

                    block_type = block_types[block_number]

                    x = sx + local_x
                    y = sy + local_y
                    z = sz + local_z

                    if block_type.is_cube:

                        if can_render_face(
                            parent_blocks,
                            chunks,
                            block_types,
                            block_number,
                            block_type,
                            x + 1,
                            y,
                            z
                        ):
                            add_face(0, block_type, x, y, z)

                        if can_render_face(
                            parent_blocks,
                            chunks,
                            block_types,
                            block_number,
                            block_type,
                            x - 1,
                            y,
                            z
                        ):
                            add_face(1, block_type, x, y, z)

                        if can_render_face(
                            parent_blocks,
                            chunks,
                            block_types,
                            block_number,
                            block_type,
                            x,
                            y + 1,
                            z
                        ):
                            add_face(2, block_type, x, y, z)

                        if can_render_face(
                            parent_blocks,
                            chunks,
                            block_types,
                            block_number,
                            block_type,
                            x,
                            y - 1,
                            z
                        ):
                            add_face(3, block_type, x, y, z)

                        if can_render_face(
                            parent_blocks,
                            chunks,
                            block_types,
                            block_number,
                            block_type,
                            x,
                            y,
                            z + 1
                        ):
                            add_face(4, block_type, x, y, z)

                        if can_render_face(
                            parent_blocks,
                            chunks,
                            block_types,
                            block_number,
                            block_type,
                            x,
                            y,
                            z - 1
                        ):
                            add_face(5, block_type, x, y, z)

                    else:

                        for face in range(
                            len(block_type.vertex_positions)
                        ):
                            add_face(
                                face,
                                block_type,
                                x,
                                y,
                                z
                            )

