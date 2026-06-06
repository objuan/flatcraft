import os
import struct
import ctypes
import numpy as np

from world.common import CHUNK_HEIGHT, CHUNK_LENGTH, CHUNK_WIDTH, SUBCHUNK_HEIGHT, SUBCHUNK_LENGTH, SUBCHUNK_WIDTH
from renderer.render_utils import  Shader	,ShaderError ,RenderPlatformImp
from kivy.graphics.opengl import GL_VERTEX_SHADER,GL_FRAGMENT_SHADER,GL_FALSE,GL_TRIANGLES,GL_UNSIGNED_INT,GL_DEPTH_TEST,GL_INFO_LOG_LENGTH
from kivy.graphics.opengl import glCreateShader,glCreateProgram,glEnable, glDisable, glGetShaderInfoLog,glShaderSource,glCompileShader,glGetShaderiv
from kivy.graphics.opengl import glAttachShader,glDeleteShader,glLinkProgram,glDeleteProgram,glGetUniformLocation,glUseProgram,glUniformMatrix4fv
from kivy.graphics.opengl import (
    glBindTexture, glTexParameteri, glGenerateMipmap,glUniform1f,glUniform3f,
    glGenTextures, GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER,
    GL_NEAREST, GL_RGBA, GL_UNSIGNED_BYTE
)
from kivy.graphics.opengl import (
    glUseProgram, glDrawArrays, GL_TRIANGLES, glDisable, glEnable,
    glGenBuffers, glBindBuffer, glBufferData, glEnableVertexAttribArray, glVertexAttribPointer,
    GL_ARRAY_BUFFER, GL_STATIC_DRAW, GL_FLOAT, GL_FALSE
)

# Nota: glTexImage3D e glTexSubImage3D vanno importate se presenti nel tuo ambiente Kivy,
# altrimenti accertati che il modulo 'gl' da cui le prendi sia coerente.

# Definizione manuale della costante se Kivy non la espone direttamente
#from OpenGL.GL import glTexImage3D, glTexSubImage3D, GL_TEXTURE_2D_ARRAY
from kivy.graphics.opengl import glDrawElements

GL_ELEMENT_ARRAY_BUFFER = 0x8893
GL_UNSIGNED_INT = 0x1405
GL_TEXTURE_2D_ARRAY = 0x8C1A

GL_RGBA8 = 0x8058
GL_UNSIGNED_BYTE = 0x1401

# --- CARICAMENTO DINAMICO DEI VAO E TEXTURE 3D ---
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

    # 1. Puntatori nativi per i VAO
    _glGenVertexArrays = get_gl_func("glGenVertexArrays", None, [ctypes.c_int, ctypes.POINTER(ctypes.c_uint)])
    _glBindVertexArray = get_gl_func("glBindVertexArray", None, [ctypes.c_uint])

    # 2. Puntatori nativi per le Texture 3D / Texture Array
    # Firma C di glTexImage3D: (target, level, internalformat, width, height, depth, border, format, type, pixels)
    _glTexImage3D = get_gl_func("glTexImage3D", None, [
        ctypes.c_uint, ctypes.c_int, ctypes.c_int, 
        ctypes.c_int, ctypes.c_int, ctypes.c_int, 
        ctypes.c_int, ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p
    ])
    
    # Firma C di glTexSubImage3D: (target, level, xoffset, yoffset, zoffset, width, height, depth, format, type, pixels)
    _glTexSubImage3D = get_gl_func("glTexSubImage3D", None, [
        ctypes.c_uint, ctypes.c_int, 
        ctypes.c_int, ctypes.c_int, ctypes.c_int, 
        ctypes.c_int, ctypes.c_int, ctypes.c_int, 
        ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p
    ])

    # --- WRAPPER PYTHON UTILI ---

    def glGenVertexArrays(n):
        arr = (ctypes.c_uint * n)()
        _glGenVertexArrays(n, arr)
        return list(arr)

    def glBindVertexArray(vao_id):
        _glBindVertexArray(vao_id)

    def glTexImage3D(target, level, internalformat, width, height, depth, border, format, gl_type, pixels):
        # Se 'pixels' è un array NumPy o un oggetto bytes, passiamo il puntatore o l'offset.
        # Se passi None o 0 (per allocare memoria vuota sulla GPU), lo gestiamo in sicurezza.
        ptr = ctypes.c_void_p(0) if pixels is None or pixels == 0 else pixels
        _glTexImage3D(target, level, internalformat, width, height, depth, border, format, gl_type, ptr)

    def glTexSubImage3D(target, level, xoffset, yoffset, zoffset, width, height, depth, format, gl_type, pixels):
        ptr = ctypes.c_void_p(0) if pixels is None or pixels == 0 else pixels
        _glTexSubImage3D(target, level, xoffset, yoffset, zoffset, width, height, depth, format, gl_type, ptr)

except Exception as e:
    raise ImportError(f"Impossibile mappare le funzioni OpenGL ES 3.0: {e}")

from kivy.core.image import Image as CoreImage

########################


def create_shader(target, source_path):
	# read shader source

	with open(source_path, "rb") as source_file:
		source = source_file.read()

	# 2. In Kivy passi solo il target (lo shader ID) e la stringa del codice sorgente
	glShaderSource(target, source)
    
    # 3. Compila lo shader normalmente
	glCompileShader(target)

    # 4. Gestione degli errori semplificata per Kivy
    # Nota: Kivy gestisce il recupero del log internamente, basta passargli l'ID dello shader
	log = glGetShaderInfoLog(target, 2048)
	if log:
        # Kivy potrebbe restituire una stringa o dei bytes a seconda della piattaforma
		if isinstance(log, bytes):
			log = log.decode('utf-8')
            
		if log.strip():
			raise Exception(f"Shader Error in {source_path}:\n{log}")

class KivyShader:  # Rimosso o mantenuto (Shader) a seconda di cosa sia la classe base nel tuo progetto
    def __init__(self, vert_path, frag_path):
        print(f"Creating shader program from {vert_path} and {frag_path}...")   

        self.program = glCreateProgram()

        # create vertex shader
        self.vert_shader = glCreateShader(GL_VERTEX_SHADER)
        create_shader(self.vert_shader, vert_path)
        glAttachShader(self.program, self.vert_shader)

        # create fragment shader
        self.frag_shader = glCreateShader(GL_FRAGMENT_SHADER)
        create_shader(self.frag_shader, frag_path)
        glAttachShader(self.program, self.frag_shader)

        # link program and clean up
        glLinkProgram(self.program)

        # Nota: in base alla versione di Kivy/driver, eliminare gli shader subito dopo il link 
        # potrebbe invalidare il log di errore in caso di fallimento del linking.
        glDeleteShader(self.vert_shader)
        glDeleteShader(self.frag_shader)

        print(f"Shader program {self.program} created successfully.")   

    def __del__(self):
        # Evita crash se l'inizializzazione è fallita prima di creare il programma
        if hasattr(self, 'program'):
            glDeleteProgram(self.program)

    def find_uniform(self, name):
        if isinstance(name, str):
           name = name.encode('utf-8')
        # Kivy accetta direttamente una stringa Python standard (o bytes). Niente string buffer!
        # Se name è una stringa, Kivy la converte internamente.
        return glGetUniformLocation(self.program, name)
	
    def uniform_float(self, location, value):
        # Kivy vuole una lista 'piatta' di 16 float. 
     
        glUniform1f(location,value)

    def uniform_vec3(self, location, value):
        # Kivy vuole una lista 'piatta' di 16 float. 
     
        glUniform3f(location,value[0],value[1],value[2])

    def uniform_matrix(self, location, matrix):
        # Kivy vuole una lista 'piatta' di 16 float. 
        # Assumendo che matrix.data sia una lista di liste (es. 4x4), la appiattiamo così:
        flat_matrix = [float(val) for row in matrix.data for val in row]
        binary_data = struct.pack('16f', *flat_matrix)

        # glUniformMatrix4fv in Kivy accetta: location, count, transpose (bool), data (list)
        #glUniformMatrix4fv(location, 1, GL_FALSE, flat_matrix)
        glUniformMatrix4fv(location, 1, GL_FALSE, binary_data)

    def use(self):
        glUseProgram(self.program)

#########################

class Txt:
	kivy_image:None
	
	def get_data(self,format,flip	):

		# 2. Verifica il formato interno di Kivy
		# Se l'immagine non è già RGBA (es. è RGB o BGR), la forziamo in RGBA
		if self.kivy_image.texture.colorfmt != 'rgba':
			# Blit_buffer permette di convertire il formato o manipolare i dati,
			# ma il modo più pulito e sicuro in Kivy per forzare il formato RGBA
			# è dire a Kivy di salvare i pixel convertendoli internamente.
			self.kivy_image.texture.colorfmt = 'rgba'

		# Ottieni i dati dei pixel (ora garantiti in RGBA)
		data = self.kivy_image.texture.pixels
    
    	# L'equivalente del tuo `texture_image.width * 4` (Pitch / Stride)
		#pitch = self.width * 4 
    
    	# Controllo di sicurezza: la dimensione dei dati deve essere esattamente width * height * 4
    	#expected_size = self.width * self.height * 4

		return data	

class RenderPlatform_kivy(RenderPlatformImp):

	def create_shader(self, vert_path, frag_path):	
		return KivyShader(vert_path, frag_path)	
      
	
	def image_load(self, path):
		#print(f"Loading image from {path} using Kivy's CoreImage...")	
		# 1. Carica l'immagine usando il core engine di Kivy
		kivy_image = CoreImage(path)
		
		# 2. Ottieni i dati grezzi dei pixel (in formato bytes)
		# Nota: .texture.pixels contiene la stringa di byte (RGBA o RGB) dell'immagine
		#image_data = kivy_image.texture.pixels
		
		t = Txt()
		t.kivy_image=kivy_image

		t.width =  kivy_image.texture.width
		t.height =  kivy_image.texture.height

		return t

	def glBindTexture3D(self, texture_array):
		# Kivy vuole semplicemente l'ID numerico come intero
		glBindTexture(GL_TEXTURE_2D_ARRAY, int(texture_array))

	def glTexSubImage3D(self, texture_index_z, texture_width, texture_height, data):
		# data deve essere un oggetto bytes (es. ricavato da texture.pixels o open(..).read())
		# Kivy si occupa della conversione del puntatore a void sotto il cofano.
		glTexSubImage3D(
			GL_TEXTURE_2D_ARRAY,
			0,                 # level
			0, 0,              # xoffset, yoffset
			texture_index_z,   # zoffset
			texture_width,
			texture_height,
			1,                 # depth (aggiorniamo 1 layer alla volta)
			GL_RGBA,
			GL_UNSIGNED_BYTE,
			data
		)

	def glGenerate_mipmaps3D(self):
		glGenerateMipmap(GL_TEXTURE_2D_ARRAY)

	def getTexture3D(self, texture_width, texture_height, max_textures):
		# IN KIVY: glGenTextures(n) restituisce una lista di n elementi.
		# Non serve passargli un contenitore ctypes.
		textures = glGenTextures(1)
		texture_array = textures[0]  # Prendiamo il primo (e unico) ID generato
		
		glBindTexture(GL_TEXTURE_2D_ARRAY, texture_array)

		glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_MIN_FILTER, GL_NEAREST)
		glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_MAG_FILTER, GL_NEAREST)

		# Alloca lo spazio per l'array di texture. 
		# Passiamo None come ultimo argomento per allocare la memoria video senza caricare dati subito.
		glTexImage3D(
			GL_TEXTURE_2D_ARRAY,
			0,                  # level
			GL_RGBA,            # internal format
			texture_width,
			texture_height,
			max_textures,       # depth (quanti layer ha l'array)
			0,                  # border
			GL_RGBA,            # format
			GL_UNSIGNED_BYTE,   # type
			None                # pixels data
		)
		
		print(f"Created 3D texture with ID {texture_array} (width: {texture_width}, height: {texture_height}, depth: {max_textures})")    
		return texture_array
	
	def createVAO(self):
		# Kivy/Driver: glGenVertexArrays restituisce una lista di ID interi
		vaos = glGenVertexArrays(1)
		return vaos[0]

	def createVBO(self):
		# Kivy: glGenBuffers restituisce una lista di ID interi
		vbos = glGenBuffers(1)
		return vbos[0]
    
	def draw_mesh(self, vao, index_count):    
			#print("render", vao, index_count)
			
			# 1. Lega il VAO della mesh
			glBindVertexArray(vao)
			
			# 2. Protezione Kivy: Forza la riattivazione degli attributi dello shader.
			# Kivy spesso fa il 'glDisableVertexAttribArray' nel suo ciclo interno.
			glEnableVertexAttribArray(0)
			glEnableVertexAttribArray(1)
			glEnableVertexAttribArray(2)
			
			# 3. Esegui il disegno basato sugli indici registrati
			glDrawElements(
				GL_TRIANGLES,
				index_count,
				GL_UNSIGNED_INT,
				0
			)

			# 4. Pulisci lo stato per non lasciare "sporco" l'engine di Kivy
			glBindVertexArray(0)
		
	def send_mesh_data_to_gpu(self, mesh):
			if not mesh.index_count:
				return

			#print("send_mesh_data_to_gpu", mesh.index_count)
			
			# 1. Lega il VAO
			glBindVertexArray(mesh.vao)

			vertices = np.asarray(mesh.vertex_data, dtype=np.float32)
			indices = np.asarray(mesh.indices, dtype=np.uint32)

			# 2. Configura il VBO
			glBindBuffer(GL_ARRAY_BUFFER, mesh.vbo)
			vertex_bytes = vertices.tobytes()
			glBufferData(GL_ARRAY_BUFFER, len(vertex_bytes), vertex_bytes, GL_STATIC_DRAW)

			stride = 7 * 4

			# Configura i puntatori
			glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, stride, 0)
			glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, stride, 12)
			glVertexAttribPointer(2, 1, GL_FLOAT, GL_FALSE, stride, 24)

			glEnableVertexAttribArray(0)
			glEnableVertexAttribArray(1)
			glEnableVertexAttribArray(2)

			# 3. Configura l'IBO/EBO (IMPORTANTE: Deve essere legato MENTRE il VAO è attivo)
			glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, mesh.ibo)
			index_bytes = indices.tobytes()
			glBufferData(GL_ELEMENT_ARRAY_BUFFER, len(index_bytes), index_bytes, GL_STATIC_DRAW)

			# 4. ORDINE DI SBLOCCO CRUCIALE: Scollega PRIMA il VAO. 
			# In questo modo l'EBO rimane registrato e "sigillato" dentro il VAO della mesh.
			glBindVertexArray(0)
			
			# Ora puoi pulire i target globali in sicurezza
			glBindBuffer(GL_ARRAY_BUFFER, 0)
			glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, 0)

	##############################
	   
	def draw_mesh1(self, vao, index_count):   
		
		print("render",vao,index_count)
		# 1. Lega il VAO (che ripristina lo stato di attributi, VBO e IBO associati)
		glBindVertexArray(vao)
        
        # 2. In Kivy, glDrawElements si aspetta: mode, count, type, indices (offset/bytes)
        # Passando 0 diciamo a OpenGL di usare l'IBO già legato dentro il VAO partendo dall'inizio
		
		glDrawArrays(GL_TRIANGLES, 0, 3)

		glBindVertexArray(0)


	def send_mesh_data_to_gpu1(self, mesh):

            # Configurazione del VAO e VBO
           # vaos = glGenVertexArrays(1)
           # mesh.vao = vaos[0]
            glBindVertexArray(mesh.vao)

            vertices = [
                 0.0,  0.5,  0.0,
                -0.5, -0.5,  0.0,
                 0.2, -0.2, 0.0
            ]
            binary_vertices = struct.pack('9f', *vertices)

            #buffers = glGenBuffers(1)
            #mesh.vbo = buffers[0]

            glBindBuffer(GL_ARRAY_BUFFER, mesh.vbo)
            glBufferData(GL_ARRAY_BUFFER, len(binary_vertices), binary_vertices, GL_STATIC_DRAW)

            glEnableVertexAttribArray(0)
            glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 0, 0)
            
            glBindVertexArray(0)
            glBindBuffer(GL_ARRAY_BUFFER, 0)