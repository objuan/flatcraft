
import sqlite3,zlib,numpy as np
from .constants import *

class SaveSystem:
    def __init__(self,db='world.db'):
        self.db=sqlite3.connect(db)
        self.db.execute('CREATE TABLE IF NOT EXISTS chunks(cx INT,cz INT,data BLOB,PRIMARY KEY(cx,cz))')

    def save_chunk(self,cx,cz,chunk):
        blob=zlib.compress(chunk.blocks.tobytes())
        self.db.execute('INSERT OR REPLACE INTO chunks VALUES(?,?,?)',(cx,cz,blob))
        self.db.commit()

    def load_chunk(self,cx,cz):
        cur=self.db.execute('SELECT data FROM chunks WHERE cx=? AND cz=?',(cx,cz))
        row=cur.fetchone()
        if not row:
            return None
        data=np.frombuffer(zlib.decompress(row[0]),dtype=np.uint8)
        return data.reshape((CHUNK_SIZE,WORLD_HEIGHT,CHUNK_SIZE))
