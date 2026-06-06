import math
from entity.entity import Entity
from renderer.matrix import Matrix
from renderer.mesh import Mesh
from world.common import BLOCK_HEIGHT

WALKING_SPEED = 4.317
SPRINTING_SPEED = 7  # faster than in Minecraft, feels better


class Player(Entity):
    def __init__(self, world, shader, width, height):
        super().__init__(world)

        self.view_width = width
        self.view_height = height

        self.flying = True

        # create matrices

        self.mv_matrix = Matrix()
        self.p_matrix = Matrix()

        # shaders

        self.shader = shader
        self.shader_matrix_location = self.shader.find_uniform(b"matrix")
        self.player_position_loc = self.shader.find_uniform(b"player_position")
        self.curvature_factor_loc = self.shader.find_uniform(b"curvature_factor")
        self.world_scale_loc = self.shader.find_uniform(b"world_scale")

        #print("shader_matrix_location",self.shader_matrix_location)
        #print("player_position_loc",self.player_position_loc)
        #print("curvature_factor_loc",self.curvature_factor_loc)
        # camera variables

        self.eyelevel = self.height - 0.2
        self.input = [0, 0, 0]
        self.curvature_factor=0.002

        self.target_speed = WALKING_SPEED
        self.speed = self.target_speed

        #
        self.mesh =None


    def update(self, delta_time: float):
        # process input

        if delta_time * 20 > 1:
            self.speed = self.target_speed

        else:
            self.speed += (self.target_speed - self.speed) * delta_time * 20

        multiplier = self.speed * (1, 2)[self.flying]

        if self.flying and self.input[1]:
            self.accel[1] = self.input[1] * multiplier

        if self.input[0] or self.input[2]:
            angle = self.rotation[0] - math.atan2(self.input[2], self.input[0]) + math.tau / 4

            self.accel[0] = math.cos(angle) * multiplier
            self.accel[2] = math.sin(angle) * multiplier

        if not self.flying and self.input[1] > 0:
            self.jump()

        # process physics & collisions &c

        super().update(delta_time)

    def update_matrices(self):
        # create projection matrix

        self.p_matrix.load_identity()

        self.p_matrix.perspective(
            100 ,#+ 10 * (self.speed - WALKING_SPEED) / (SPRINTING_SPEED - WALKING_SPEED),
            float(self.view_width) / self.view_height,
            0.1,
            500,
        )

        #print(self.view_width, self.view_height,self.speed)

        # create modelview matrix

        self.mv_matrix.load_identity()

        if True:
            #camera_pos = [self.position[0], (self.position[1] + 20/BLOCK_HEIGHT)*BLOCK_HEIGHT, self.position[2]]
            camera_pos = [self.position[0], (self.position[1] + 10/BLOCK_HEIGHT)*BLOCK_HEIGHT, self.position[2]]

            self.mv_matrix.rotate_2d(0,-math.pi/2)


        else:
            camera_pos = [self.position[0], (self.position[1]+self.eyelevel)*BLOCK_HEIGHT , self.position[2]] #+self.eyelevel
            self.mv_matrix.rotate_2d(self.rotation[0] + math.tau / 4, self.rotation[1])


        #self.mv_matrix.translate(-self.position[0], -self.position[1] - self.eyelevel, -self.position[2])
        self.mv_matrix.translate(-camera_pos[0], -camera_pos[1]*BLOCK_HEIGHT , -camera_pos[2])

        #self.mv_matrix.translate(-camera_pos[0], -camera_pos[1] , -camera_pos[2])

        # modelviewprojection matrix

        mvp_matrix = self.p_matrix * self.mv_matrix

        #print(mvp_matrix.data)
        self.shader.uniform_vec3(self.world_scale_loc,[1,BLOCK_HEIGHT,1])

        self.shader.uniform_matrix(self.shader_matrix_location, mvp_matrix)
        self.shader.uniform_float(self.curvature_factor_loc,self.curvature_factor)
        self.shader.uniform_vec3(self.player_position_loc, self.position)

       #print(self.player_position_loc,self.curvature_factor_loc,self.position)

        #print(self.curvature_factor)
        #print(camera_pos)

    def draw(self):

        if not self.mesh :
                print(self.world.block_types)
                block_types = self.world.block_types
                self.mesh = Mesh(block_types[1],1)


        # Inizializziamo la Model Matrix per questo specifico oggetto
        self.mesh.model_matrix.load_identity()

        # 1. Posizioniamo il personaggio dove si trova nel mondo
        # (Coordinate positive, perché lo stiamo posizionando NEL mondo)
        p_x, p_y, p_z = self.position
        self.mesh.model_matrix.translate(p_x, p_y , p_z)

        # 2. Ruotiamo il corpo del personaggio per farlo guardare nella stessa direzione della camminata
        #self.mesh .model_matrix.rotate_y(self.player.rotation[0])

        # Se devi disegnare un arto specifico (es. Braccio Dx), puoi fare un'ulteriore trasformazione:
        # self.model_matrix.translate(offset_braccio_x, offset_braccio_y, offset_braccio_z)
        # self.model_matrix.rotate_x(math.sin(self.elapsed_time * 5) * 0.5) # Oscillazione

        # 3. Inviamo ENTRAMBE le matrici separate allo Shader
        # Nello shader avrai: gl_Position = projection * view * model * vec4(position, 1.0);
        self.mesh.shader.use()
        self.mesh.shader.uniform_matrix(self.mesh.projection_loc, self.p_matrix)
        self.mesh.shader.uniform_matrix(self.mesh.view_loc, self.mv_matrix)


        # Eseguiamo il disegno della mesh del personaggio
        self.mesh.draw()


