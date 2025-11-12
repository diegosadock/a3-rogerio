"""Gerador de terreno procedural com heightmap"""
import numpy as np
from OpenGL.GL import *


class Terrain:
    """Terreno procedural gerado com Perlin noise."""
    
    def __init__(self, size_meters=300.0, resolution=200, height_scale=20.0, seed=42):
        """
        Cria um terreno procedural.
        
        Args:
            size_meters: Tamanho do terreno em metros (quadrado)
            resolution: Número de vértices por lado
            height_scale: Escala de altura do terreno
            seed: Seed para geração procedural
        """
        self.size = size_meters
        self.resolution = resolution
        self.height_scale = height_scale
        self.seed = seed
        
        # Gera o terreno
        self._generate()
        self._setup_opengl()
    
    # ---------- Coherent value-noise FBM (suave e sem listras) ----------
    @staticmethod
    def _fract(v):
        return v - np.floor(v)

    def _rand2(self, ix, iz):
        # Hash determinístico 2D baseado em seno (rápido e reprodutível)
        return self._fract(np.sin(ix * 127.1 + iz * 311.7 + self.seed * 0.12345) * 43758.5453)

    def _value_noise(self, x, z, freq):
        # Converte coordenadas contínuas para grade em frequência 'freq'
        X = np.floor(x * freq)
        Z = np.floor(z * freq)
        fx = self._fract(x * freq)
        fz = self._fract(z * freq)

        # Valores pseudo-aleatórios nos 4 cantos
        v00 = self._rand2(X + 0.0, Z + 0.0)
        v10 = self._rand2(X + 1.0, Z + 0.0)
        v01 = self._rand2(X + 0.0, Z + 1.0)
        v11 = self._rand2(X + 1.0, Z + 1.0)

        # Suavização (Hermite)
        sx = fx * fx * (3.0 - 2.0 * fx)
        sz = fz * fz * (3.0 - 2.0 * fz)

        # Interpolação bilinear suave
        ix0 = v00 * (1.0 - sx) + v10 * sx
        ix1 = v01 * (1.0 - sx) + v11 * sx
        return ix0 * (1.0 - sz) + ix1 * sz  # [0,1]

    def _fbm(self, x, z, base_wavelength=80.0, octaves=5):
        # Comprimento de onda base em metros -> frequência inicial
        freq = 1.0 / max(1e-6, base_wavelength)
        amp = 0.5
        total = 0.0
        norm = 0.0
        for _ in range(octaves):
            n = self._value_noise(x, z, freq) * 2.0 - 1.0  # [-1,1]
            total += n * amp
            norm += amp
            freq *= 2.0
            amp *= 0.5
        return total / max(1e-6, norm)
    
    def _generate(self):
        """Gera vértices, normais e índices do terreno."""
        half_size = self.size / 2.0
        step = self.size / (self.resolution - 1)
        
        vertices = []
        normals = []
        texcoords = []
        
        # Gera grid de vértices
        self.height_map = np.zeros((self.resolution, self.resolution), dtype=np.float32)
        
        for z in range(self.resolution):
            for x in range(self.resolution):
                world_x = -half_size + x * step
                world_z = -half_size + z * step
                
                # Altura com FBM value-noise (natural, sem listras)
                height = self._fbm(world_x, world_z) * self.height_scale
                self.height_map[z, x] = height
                
                vertices.append([world_x, height, world_z])
                texcoords.append([x / (self.resolution - 1), z / (self.resolution - 1)])
        
        # Calcula normais
        for z in range(self.resolution):
            for x in range(self.resolution):
                # Pega altura dos vizinhos
                hL = self.height_map[z, max(x-1, 0)]
                hR = self.height_map[z, min(x+1, self.resolution-1)]
                hD = self.height_map[max(z-1, 0), x]
                hU = self.height_map[min(z+1, self.resolution-1), x]
                
                # Normal via produto vetorial
                normal = np.array([hL - hR, 2.0, hD - hU], dtype=np.float32)
                normal = normal / np.linalg.norm(normal)
                normals.append(normal)
        
        # Gera índices
        indices = []
        for z in range(self.resolution - 1):
            for x in range(self.resolution - 1):
                top_left = z * self.resolution + x
                top_right = top_left + 1
                bottom_left = (z + 1) * self.resolution + x
                bottom_right = bottom_left + 1
                
                # Dois triângulos por quad
                indices.extend([top_left, bottom_left, top_right])
                indices.extend([top_right, bottom_left, bottom_right])
        
        self.positions = np.array(vertices, dtype=np.float32)
        self.normals = np.array(normals, dtype=np.float32)
        self.texcoords = np.array(texcoords, dtype=np.float32)
        self.indices = np.array(indices, dtype=np.uint32)
        self.count = len(indices)
    
    def _setup_opengl(self):
        """Cria VAO, VBOs e EBO."""
        self.vao = glGenVertexArrays(1)
        glBindVertexArray(self.vao)
        
        # VBO posições
        vbo_pos = glGenBuffers(1)
        glBindBuffer(GL_ARRAY_BUFFER, vbo_pos)
        glBufferData(GL_ARRAY_BUFFER, self.positions.nbytes, self.positions, GL_STATIC_DRAW)
        glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 0, None)
        glEnableVertexAttribArray(0)
        
        # VBO normais
        vbo_norm = glGenBuffers(1)
        glBindBuffer(GL_ARRAY_BUFFER, vbo_norm)
        glBufferData(GL_ARRAY_BUFFER, self.normals.nbytes, self.normals, GL_STATIC_DRAW)
        glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, 0, None)
        glEnableVertexAttribArray(1)
        
        # VBO texcoords
        vbo_tex = glGenBuffers(1)
        glBindBuffer(GL_ARRAY_BUFFER, vbo_tex)
        glBufferData(GL_ARRAY_BUFFER, self.texcoords.nbytes, self.texcoords, GL_STATIC_DRAW)
        glVertexAttribPointer(2, 2, GL_FLOAT, GL_FALSE, 0, None)
        glEnableVertexAttribArray(2)
        
        # EBO índices
        self.ebo = glGenBuffers(1)
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, self.ebo)
        glBufferData(GL_ELEMENT_ARRAY_BUFFER, self.indices.nbytes, self.indices, GL_STATIC_DRAW)
        
        glBindVertexArray(0)
    
    def height_at(self, x, z):
        """Retorna altura do terreno em uma posição (x, z)."""
        half_size = self.size / 2.0
        
        # Normaliza para coordenadas do grid
        grid_x = (x + half_size) / self.size * (self.resolution - 1)
        grid_z = (z + half_size) / self.size * (self.resolution - 1)
        
        # Clamp
        grid_x = max(0, min(self.resolution - 1, grid_x))
        grid_z = max(0, min(self.resolution - 1, grid_z))
        
        # Interpolação bilinear
        x0 = int(grid_x)
        z0 = int(grid_z)
        x1 = min(x0 + 1, self.resolution - 1)
        z1 = min(z0 + 1, self.resolution - 1)
        
        fx = grid_x - x0
        fz = grid_z - z0
        
        h00 = self.height_map[z0, x0]
        h10 = self.height_map[z0, x1]
        h01 = self.height_map[z1, x0]
        h11 = self.height_map[z1, x1]
        
        h0 = h00 * (1 - fx) + h10 * fx
        h1 = h01 * (1 - fx) + h11 * fx
        
        return h0 * (1 - fz) + h1 * fz
    
    def draw(self):
        """Renderiza o terreno."""
        glBindVertexArray(self.vao)
        glDrawElements(GL_TRIANGLES, self.count, GL_UNSIGNED_INT, None)
        glBindVertexArray(0)
