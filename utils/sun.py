"""Cria uma esfera visual para representar o sol no céu."""
import numpy as np
from OpenGL.GL import *


def create_sun_sphere(radius=5.0, segments=16):
    """
    Cria uma esfera para representar o sol visualmente.
    Usa triangulação direta (sem índices) para evitar problemas de rendering.
    Retorna (vao, vertex_count)
    """
    vertices = []
    
    # Gera triângulos diretamente (sem índices)
    for lat in range(segments):
        theta1 = lat * np.pi / segments
        theta2 = (lat + 1) * np.pi / segments
        
        sin_theta1 = np.sin(theta1)
        cos_theta1 = np.cos(theta1)
        sin_theta2 = np.sin(theta2)
        cos_theta2 = np.cos(theta2)
        
        for lon in range(segments):
            phi1 = lon * 2 * np.pi / segments
            phi2 = (lon + 1) * 2 * np.pi / segments
            
            sin_phi1 = np.sin(phi1)
            cos_phi1 = np.cos(phi1)
            sin_phi2 = np.sin(phi2)
            cos_phi2 = np.cos(phi2)
            
            # Primeiro triângulo do quad
            # Vértice 1
            x = radius * sin_theta1 * cos_phi1
            y = radius * cos_theta1
            z = radius * sin_theta1 * sin_phi1
            vertices.extend([x, y, z])
            
            # Vértice 2
            x = radius * sin_theta2 * cos_phi1
            y = radius * cos_theta2
            z = radius * sin_theta2 * sin_phi1
            vertices.extend([x, y, z])
            
            # Vértice 3
            x = radius * sin_theta2 * cos_phi2
            y = radius * cos_theta2
            z = radius * sin_theta2 * sin_phi2
            vertices.extend([x, y, z])
            
            # Segundo triângulo do quad
            # Vértice 1 (mesmo do primeiro tri)
            x = radius * sin_theta1 * cos_phi1
            y = radius * cos_theta1
            z = radius * sin_theta1 * sin_phi1
            vertices.extend([x, y, z])
            
            # Vértice 3 (mesmo do primeiro tri)
            x = radius * sin_theta2 * cos_phi2
            y = radius * cos_theta2
            z = radius * sin_theta2 * sin_phi2
            vertices.extend([x, y, z])
            
            # Vértice 4
            x = radius * sin_theta1 * cos_phi2
            y = radius * cos_theta1
            z = radius * sin_theta1 * sin_phi2
            vertices.extend([x, y, z])
    
    vertices = np.array(vertices, dtype=np.float32)
    vertex_count = len(vertices) // 3
    
    # Cria VAO/VBO
    vao = glGenVertexArrays(1)
    glBindVertexArray(vao)
    
    # VBO vértices
    vbo = glGenBuffers(1)
    glBindBuffer(GL_ARRAY_BUFFER, vbo)
    glBufferData(GL_ARRAY_BUFFER, vertices.nbytes, vertices, GL_STATIC_DRAW)
    glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 0, None)
    glEnableVertexAttribArray(0)
    
    glBindVertexArray(0)
    
    return vao, vertex_count


def create_moon_sphere(radius=5.0, segments=16):
    """
    Cria uma esfera para representar a lua visualmente.
    Idêntico ao sol, mas será renderizado com cor diferente.
    Retorna (vao, vertex_count)
    """
    return create_sun_sphere(radius, segments)
