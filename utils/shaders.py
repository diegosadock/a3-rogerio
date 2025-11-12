"""Utilitários para carregar e compilar shaders OpenGL"""
from OpenGL.GL import *


def compile_shader(source, shader_type):
    """Compila um shader a partir do código fonte."""
    shader = glCreateShader(shader_type)
    glShaderSource(shader, source)
    glCompileShader(shader)
    
    if not glGetShaderiv(shader, GL_COMPILE_STATUS):
        error = glGetShaderInfoLog(shader).decode()
        glDeleteShader(shader)
        raise RuntimeError(f"Erro ao compilar shader: {error}")
    
    return shader


def link_program(vertex_shader, fragment_shader):
    """Linka shaders em um programa."""
    program = glCreateProgram()
    glAttachShader(program, vertex_shader)
    glAttachShader(program, fragment_shader)
    glLinkProgram(program)
    
    if not glGetProgramiv(program, GL_LINK_STATUS):
        error = glGetProgramInfoLog(program).decode()
        glDeleteProgram(program)
        raise RuntimeError(f"Erro ao linkar programa: {error}")
    
    glDeleteShader(vertex_shader)
    glDeleteShader(fragment_shader)
    
    return program


def load_program_from_files(vs_path, fs_path):
    """Carrega e compila shaders a partir de arquivos."""
    with open(vs_path, 'r') as f:
        vs_source = f.read()
    with open(fs_path, 'r') as f:
        fs_source = f.read()
    
    vs = compile_shader(vs_source, GL_VERTEX_SHADER)
    fs = compile_shader(fs_source, GL_FRAGMENT_SHADER)
    
    return link_program(vs, fs)
