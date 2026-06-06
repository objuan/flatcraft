import numpy as np
from renderer.matrix import Matrix
from renderer.render_kivy import KivyShader
from renderer.render_utils import RenderPlatform

class Mesh:
    def __init__(self, block_type, texture_id=0):
        #print(block_type)
        """
        Inizializza la Mesh partendo da un dizionario block_type.
        :param block_type: Dizionario contenente vertex_positions, tex_coords, shading_values
        :param texture_id: L'indice (Z-layer) della texture nell'array di texture 3D
        """
        self.block_type = block_type
        self.texture_id = float(texture_id)

        # Allocazione dei Buffer ID tramite l'astrazione RenderPlatform
        self.vao = RenderPlatform.imp.createVAO()
        self.vbo = RenderPlatform.imp.createVBO()
        self.ibo = RenderPlatform.imp.createVBO()  # L'IBO/EBO usa lo stesso costruttore di buffer (glGenBuffers)

        # Contenitori grezzi per i dati
        self.vertex_data = []
        self.indices = []
        self.index_count = 0

        self.shader = KivyShader("shaders/vert_entity.glsl", "shaders/frag_entity.glsl")
        self.projection_loc = self.shader.find_uniform(b"projection")
        self.view_loc = self.shader.find_uniform(b"view")
        self.model_loc = self.shader.find_uniform(b"model")

        self.model_matrix = Matrix()

        #print(self.projection_loc,self.view_loc,self.model_loc )

        # Genera i dati geometrici ed esegue il build iniziale
        self.build_mesh_data()
        self.upload()

    def build_mesh_data(self):
        """
        Prende le facce dal blocco e crea la struttura di vertici a 7 float:
        [X, Y, Z,  U, V, Shading,  Texture_ID]
        """
        vertex_positions = self.block_type.vertex_positions
        tex_coords = self.block_type.tex_coords
        shading_values = self.block_type.shading_values

        vertex_counter = 0

        # Ciclo attraverso le 6 facce del blocco (right, left, top, bottom, front, back)
        for face_idx in range(6):
            face_pos = vertex_positions[face_idx]
            face_tex = tex_coords[face_idx]
            face_shade = shading_values[face_idx]

            # Ogni faccia ha 4 vertici. I dati posizionali e UV hanno 12 float (3 per pos, 3 per uv per ogni vertice)
            # Nota: nel tuo array tex_coords ogni vertice ha 3 coordinate (U, V, W/0.0)
            for v in range(4):
                # 1. Coordinate di Posizione (X, Y, Z)
                x = face_pos[v * 3]
                y = face_pos[v * 3 + 1]
                z = face_pos[v * 3 + 2]

                # 2. Coordinate Texture (U, V)
                u = face_tex[v * 3]
                v_coord = face_tex[v * 3 + 1]

                # 3. Valore di Shading della faccia corrente
                shading = face_shade[v]

                # Uniamo i dati ausiliari (U, V, Shading) per riempire la Location 1 (3 float)
                # In questo modo Location 1 conterrà le coordinate UV modificate dallo shading nel fragment shader,
                # oppure passate direttamente come normali/dati colore custom.

                # Aggiungiamo i 7 float sequenziali all'array finale della mesh
                self.vertex_data.extend([
                    x, y, z,             # Location 0: Posizione
                    u, v_coord, shading, # Location 1: Dati aggiuntivi (UV + Ombra)
                    self.texture_id      # Location 2: ID Texture Layer
                ])

            # Generazione automatica degli indici del triangolo (2 triangoli per faccia)
            # Schema dei vertici della faccia: 0, 1, 2, 3
            # Triangolo 1: 0, 1, 2  |  Triangolo 2: 0, 2, 3
            self.indices.extend([
                vertex_counter + 0, vertex_counter + 1, vertex_counter + 2,
                vertex_counter + 0, vertex_counter + 2, vertex_counter + 3
            ])

            vertex_counter += 4

        self.index_count = len(self.indices)

    def upload(self):
        """Invia i dati strutturati della mesh alla GPU tramite la piattaforma di rendering."""
        if self.index_count > 0:
            RenderPlatform.imp.send_mesh_data_to_gpu(self)

    def draw(self):
        """Esegue la draw call della mesh."""
        if self.index_count > 0:


            self.shader.uniform_matrix(self.model_loc, self.model_matrix)


            RenderPlatform.imp.draw_mesh(self.vao, self.index_count)

