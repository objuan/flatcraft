import pyglet
import pyglet.gl as gl
import ctypes
import numpy as np
from world.common import CHUNK_HEIGHT, CHUNK_LENGTH, CHUNK_WIDTH, SUBCHUNK_HEIGHT, SUBCHUNK_LENGTH, SUBCHUNK_WIDTH
from renderer.render_utils import  Shader	,ShaderError ,RenderPlatformImp


def create_shader(target, source_path):
	# read shader source

	with open(source_path, "rb") as source_file:
		source = source_file.read()

	source_length = ctypes.c_int(len(source) + 1)
	source_buffer = ctypes.create_string_buffer(source)

	buffer_pointer = ctypes.cast(
		ctypes.pointer(ctypes.pointer(source_buffer)),
		ctypes.POINTER(ctypes.POINTER(ctypes.c_char)),
	)

	# compile shader

	gl.glShaderSource(target, 1, buffer_pointer, ctypes.byref(source_length))
	gl.glCompileShader(target)

	# handle potential errors

	log_length = gl.GLint(0)
	gl.glGetShaderiv(target, gl.GL_INFO_LOG_LENGTH, ctypes.byref(log_length))

	log_buffer = ctypes.create_string_buffer(log_length.value)
	gl.glGetShaderInfoLog(target, log_length, None, log_buffer)

	if log_length.value > 1:
		raise ShaderError(str(log_buffer.value))


class PyShader(Shader):
	def __init__(self, vert_path, frag_path):

		print(f"Creating shader program from {vert_path} and {frag_path}...")	

		self.program = gl.glCreateProgram()

		# create vertex shader

		self.vert_shader = gl.glCreateShader(gl.GL_VERTEX_SHADER)
		create_shader(self.vert_shader, vert_path)
		gl.glAttachShader(self.program, self.vert_shader)

		# create fragment shader

		self.frag_shader = gl.glCreateShader(gl.GL_FRAGMENT_SHADER)
		create_shader(self.frag_shader, frag_path)
		gl.glAttachShader(self.program, self.frag_shader)

		# link program and clean up

		gl.glLinkProgram(self.program)

		gl.glDeleteShader(self.vert_shader)
		gl.glDeleteShader(self.frag_shader)

		print(f"Shader program {self.program} created successfully.")	

	def __del__(self):
		gl.glDeleteProgram(self.program)

	def find_uniform(self, name):
		return gl.glGetUniformLocation(self.program, ctypes.create_string_buffer(name))

	def uniform_matrix(self, location, matrix):
		gl.glUniformMatrix4fv(location, 1, gl.GL_FALSE, (gl.GLfloat * 16)(*sum(matrix.data, [])))

	def use(self):
		gl.glUseProgram(self.program)

#########################


class RenderPlatform_pyglet(RenderPlatformImp):

	def create_shader(self, vert_path, frag_path):	
		return Shader(vert_path, frag_path)	

	def image_load(self,path):
		return pyglet.image.load(path).get_image_data()
	
	def glBindTexture3D(self,texture_array):
		gl.glBindTexture(gl.GL_TEXTURE_2D_ARRAY, texture_array)

	def glTexSubImage3D(self,texture_index_z,  texture_width, texture_height, data):
		gl.glTexSubImage3D(
				gl.GL_TEXTURE_2D_ARRAY,
				0,
				0,
				0,
				texture_index_z,
				texture_width,
				texture_height,
				1,
				gl.GL_RGBA,
				gl.GL_UNSIGNED_BYTE,
				data,
		)

	def glGenerate_mipmaps3D(self):
		gl.glGenerateMipmap(gl.GL_TEXTURE_2D_ARRAY)

	def getTexture3D(self,texture_width,texture_height,max_textures):

		texture_array = gl.GLuint(0)
		gl.glGenTextures(1, texture_array)
		gl.glBindTexture(gl.GL_TEXTURE_2D_ARRAY, texture_array)

		gl.glTexParameteri(gl.GL_TEXTURE_2D_ARRAY, gl.GL_TEXTURE_MIN_FILTER, gl.GL_NEAREST)
		gl.glTexParameteri(gl.GL_TEXTURE_2D_ARRAY, gl.GL_TEXTURE_MAG_FILTER, gl.GL_NEAREST)

		gl.glTexImage3D(
			gl.GL_TEXTURE_2D_ARRAY,
			0,
			gl.GL_RGBA,
			texture_width,
			texture_height,
			max_textures,
			0,
			gl.GL_RGBA,
			gl.GL_UNSIGNED_BYTE,
			None,
		)
		print(f"Created 3D texture with ID {texture_array.value} (width: {texture_width}, height: {texture_height}, depth: {max_textures})")	
		return texture_array
	
	def createVAO(self):
		vao = gl.GLuint()
		gl.glGenVertexArrays(1,ctypes.byref(vao))
		return vao

	def createVBO(self):
		vbo = gl.GLuint()
		gl.glGenBuffers(1,ctypes.byref(vbo))
		return vbo
	
	def draw_mesh(self,vao,index_count):	
		#print(f"Drawing mesh with VAO {vao.value} and index count {index_count}...")	
		gl.glBindVertexArray(vao)
		gl.glDrawElements(
            gl.GL_TRIANGLES,
            index_count,
            gl.GL_UNSIGNED_INT,
            None
        )


	def send_mesh_data_to_gpu(self,mesh):

		if not mesh.index_count:
			return

		gl.glBindVertexArray(mesh.vao)

		vertices = np.asarray(
			mesh.vertex_data,
			dtype=np.float32
		)

		indices = np.asarray(
			mesh.indices,
			dtype=np.uint32
		)

		gl.glBindBuffer(
			gl.GL_ARRAY_BUFFER,
			mesh.vbo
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
			mesh.ibo
		)

		gl.glBufferData(
			gl.GL_ELEMENT_ARRAY_BUFFER,
			indices.nbytes,
			indices.ctypes.data_as(ctypes.c_void_p),
			gl.GL_STATIC_DRAW
		)
