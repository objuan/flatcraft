import pyglet
import pyglet.gl as gl
import ctypes
import numpy as np
from world.common import CHUNK_HEIGHT, CHUNK_LENGTH, CHUNK_WIDTH, SUBCHUNK_HEIGHT, SUBCHUNK_LENGTH, SUBCHUNK_WIDTH

class ShaderError(Exception): ...

class Shader:
	
	def find_uniform(self, name):
		pass

	def uniform_matrix(self, location, matrix):
		pass

	def use(self):
		pass

#########################

class RenderPlatformImp:

	def create_shader(self, vert_path, frag_path):	
		pass

	def image_load(self,path):
		pass
	
	def glBindTexture3D(self,texture_array):
		pass

	def glTexSubImage3D(self,texture_index_z,  texture_width, texture_height, data):
		pass

	def glGenerate_mipmaps3D(self):
		pass

	def getTexture3D(self,texture_width,texture_height,max_textures):

		pass
	
	def createVAO(self):
		pass
	def createVBO(self):
		pass
	
	def draw_mesh(self,vao,index_count):	
		pass


	def send_mesh_data_to_gpu(self,mesh):

		pass

################

class RenderPlatform:

	imp = None

	def create_shader( vert_path, frag_path):	
		return RenderPlatform.imp.create_shader( vert_path, frag_path)	


	def image_load(path):
		return RenderPlatform.imp.image_load(path)	
	
	def glBindTexture3D(texture_array):
		return RenderPlatform.imp.glBindTexture3D(texture_array)	

	def glTexSubImage3D(texture_index_z,  texture_width, texture_height, data):
		return RenderPlatform.imp.glTexSubImage3D(texture_index_z,  texture_width, texture_height, data)

	def glGenerate_mipmaps3D():
		RenderPlatform.imp.glGenerate_mipmaps3D()	

	def getTexture3D(texture_width,texture_height,max_textures):

		return RenderPlatform.imp.getTexture3D(texture_width,texture_height,max_textures)	
	
	def createVAO():
		return RenderPlatform.imp.createVAO()	
	def createVBO():
		return RenderPlatform.imp.createVBO()	
	
	def draw_mesh(vao,index_count):	
		return RenderPlatform.imp.draw_mesh(vao,index_count)	

	def send_mesh_data_to_gpu(mesh):

		return RenderPlatform.imp.send_mesh_data_to_gpu(mesh)	
