
import numpy as np
from .constants import *

class Chunk:
    def __init__(self):
        self.blocks=np.zeros((CHUNK_SIZE,WORLD_HEIGHT,CHUNK_SIZE),dtype=np.uint8)
        self.dirty=True
        self.mesh=None
