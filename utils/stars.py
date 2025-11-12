"""Cria estrelas para o céu noturno."""
import numpy as np
from OpenGL.GL import *
import random


def create_stars(count=500, distance=900.0):
    """
    Cria pontos representando estrelas no céu.
    Retorna (vao, star_count, positions_array para atualizar brilho)
    """
    vertices = []
    sizes = []
    
    random.seed(42)  # Seed fixa para estrelas sempre iguais
    
    for _ in range(count):
        # Posição aleatória na esfera celeste
        # Evita estrelas muito próximas do horizonte
        theta = random.uniform(0.2, np.pi * 0.6)  # Altura (evita horizonte)
        phi = random.uniform(0, 2 * np.pi)  # Rotação
        
        # Converte para coordenadas cartesianas
        x = distance * np.sin(theta) * np.cos(phi)
        y = distance * np.cos(theta)  # Sempre positivo (acima do horizonte)
        z = distance * np.sin(theta) * np.sin(phi)
        
        vertices.extend([x, y, z])
        
        # Tamanho variado das estrelas
        size = random.uniform(1.5, 4.0)
        sizes.append(size)
    
    vertices = np.array(vertices, dtype=np.float32)
    sizes = np.array(sizes, dtype=np.float32)
    
    # Cria VAO/VBO
    vao = glGenVertexArrays(1)
    glBindVertexArray(vao)
    
    # VBO vértices
    vbo = glGenBuffers(1)
    glBindBuffer(GL_ARRAY_BUFFER, vbo)
    glBufferData(GL_ARRAY_BUFFER, vertices.nbytes, vertices, GL_STATIC_DRAW)
    glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 0, None)
    glEnableVertexAttribArray(0)
    
    # VBO tamanhos
    vbo_size = glGenBuffers(1)
    glBindBuffer(GL_ARRAY_BUFFER, vbo_size)
    glBufferData(GL_ARRAY_BUFFER, sizes.nbytes, sizes, GL_STATIC_DRAW)
    glVertexAttribPointer(1, 1, GL_FLOAT, GL_FALSE, 0, None)
    glEnableVertexAttribArray(1)
    
    glBindVertexArray(0)
    
    return vao, count
