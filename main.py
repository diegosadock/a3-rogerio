"""
IBMR Centro Universitário - A3
UC: Computação Gráfica e Realidade Virtual
Professor: Rogério Pinheiro de Souza

Projeto: Cenário Virtual com OpenGL Avançado
Integrantes: [ADICIONAR NOMES AQUI]

Controles:
- WASD: Movimentação
- Shift: Correr
- Espaço: Pular
- Mouse: Olhar ao redor
- ESC: Sair
"""

import glfw
from OpenGL.GL import *
import numpy as np
import time
import ctypes
from utils.shaders import load_program_from_files
from utils.camera import FirstPersonCamera, perspective
from utils.terrain import Terrain
from utils.model_loader import build_loaded_model, InstancedModel, parse_obj, parse_mtl, parse_glb
from utils.sun import create_sun_sphere, create_moon_sphere
from utils.stars import create_stars
from PIL import Image, ImageDraw, ImageFont
from PIL import Image
import os
import sys

# Configurações da janela
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720

# Paths
BASE_DIR = os.path.dirname(__file__)
SHADER_DIR = os.path.join(BASE_DIR, 'shaders')
MODELS_DIR = os.path.join(BASE_DIR, 'models')
TEXTURES_DIR = os.path.join(BASE_DIR, 'textures')
# Modelo custom do jogador (arquivo na raiz ou em models/). Prefer GLB if disponível.
PLAYER_OBJ_PATH = None
# Primeiro tenta nomes conhecidos na raiz do projeto
for candidate in ['spidy base texture_1.glb', 'spidy base texture_1.GLb', 'spidy base texture_1.OBJ', 'spidy base texture_1.obj', 'player.glb', 'player.obj']:
    p = os.path.join(BASE_DIR, candidate)
    if os.path.isfile(p):
        PLAYER_OBJ_PATH = p
        break
# Se não encontrou na raiz, procura recursivamente sob MODELS_DIR por arquivos com 'player', 'spidy' ou 'spider' no nome
if PLAYER_OBJ_PATH is None and os.path.isdir(MODELS_DIR):
    for root, _, files in os.walk(MODELS_DIR):
        for fn in files:
            lname = fn.lower()
            if lname.endswith(('.glb', '.obj')) and ('player' in lname or 'spidy' in lname or 'spider' in lname or lname.startswith('player')):
                PLAYER_OBJ_PATH = os.path.join(root, fn)
                break
        if PLAYER_OBJ_PATH:
            break


def load_texture(path):
    """Carrega uma textura de um arquivo de imagem."""
    try:
        tex_id = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, tex_id)
        
        if not os.path.isfile(path):
            # Textura fallback melhor: para terreno, gera ruído suave 512x512; para outros, 1x1 branco
            if 'terrain' in str(path).lower():
                size = 512
                y, x = np.mgrid[0:size, 0:size]
                # Ruído procedural simples (FBM com senos) para evitar listras
                val = np.zeros((size, size), dtype=np.float32)
                for k in range(4):
                    freq = 2 ** k
                    amp = 0.5 ** k
                    val += amp * (
                        np.sin(2*np.pi * x * freq / size) * np.sin(2*np.pi * y * freq / size)
                    )
                val = (val - val.min()) / (val.max() - val.min() + 1e-6)
                # Converte para uma paleta areia/cinza clara
                base = np.stack([
                    200 + (val * 40),
                    195 + (val * 35),
                    190 + (val * 30)
                ], axis=-1).astype(np.uint8)
                glTexImage2D(GL_TEXTURE_2D, 0, GL_RGB, size, size, 0, GL_RGB, GL_UNSIGNED_BYTE, base)
            else:
                # Fallback genérico 1x1 branco
                data = np.array([[255, 255, 255]], dtype=np.uint8)
                glTexImage2D(GL_TEXTURE_2D, 0, GL_RGB, 1, 1, 0, GL_RGB, GL_UNSIGNED_BYTE, data)
        else:
            img = Image.open(path).convert('RGB')
            img_data = np.array(img, dtype=np.uint8)
            glTexImage2D(GL_TEXTURE_2D, 0, GL_RGB, img.width, img.height, 0, GL_RGB, GL_UNSIGNED_BYTE, img_data)
        
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
        glGenerateMipmap(GL_TEXTURE_2D)
        
        glBindTexture(GL_TEXTURE_2D, 0)
        return tex_id
    except Exception as e:
        print(f"Erro ao carregar textura {path}: {e}")
        # Retorna textura branca de emergência
        tex_id = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, tex_id)
        data = np.array([[255, 255, 255, 255]], dtype=np.uint8)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, 1, 1, 0, GL_RGBA, GL_UNSIGNED_BYTE, data)
        glBindTexture(GL_TEXTURE_2D, 0)
        return tex_id


def compute_sun_direction(hour):
    """
    Calcula a direção do sol baseado na hora do dia.
    Sol se move de leste (X+) para oeste (X-) passando pelo alto ao meio-dia.
    """
    # Hora 6: nascer do sol (leste, Y=0)
    # Hora 12: meio-dia (topo, Y máximo)
    # Hora 18: pôr do sol (oeste, Y=0)
    # Hora 0/24: meia-noite (abaixo do horizonte)
    
    # Normaliza hora para 0-1 (ciclo completo)
    normalized_hour = hour / 24.0
    
    # Durante o dia (6h-18h), sol visível
    # Mapeia para ângulo de 0 a π (semicírculo)
    if 6 <= hour <= 18:
        # 6h = 0°, 12h = 90°, 18h = 180°
        day_progress = (hour - 6.0) / 12.0  # 0 a 1
        angle = day_progress * np.pi  # 0 a π
        
        x = np.cos(angle)  # Leste (1) -> Oeste (-1)
        y = np.sin(angle)  # Sobe e desce (sempre >= 0)
        z = -0.2  # Leve inclinação sul
    else:
        # À noite, sol abaixo do horizonte
        # Mas ainda calculamos direção para sombras suaves
        if hour < 6:
            progress = hour / 6.0
        else:  # hour > 18
            progress = (hour - 18.0) / 6.0
        
        angle = progress * np.pi
        x = -np.cos(angle)
        y = -np.sin(angle) - 0.3  # Bem abaixo do horizonte
        z = -0.2
    
    direction = np.array([x, y, z], dtype=np.float32)
    return direction / np.linalg.norm(direction)


def compute_sky_color(hour):
    """Calcula cor do céu baseado na hora do dia."""
    # Cores chave
    night = np.array([0.01, 0.01, 0.05])       # Azul escuro noturno
    sunrise = np.array([1.0, 0.6, 0.4])        # Laranja do amanhecer
    day = np.array([0.53, 0.81, 0.92])         # Azul claro diurno
    sunset = np.array([1.0, 0.5, 0.3])         # Laranja do pôr do sol
    
    def lerp(a, b, t):
        return a + (b - a) * t
    
    h = hour % 24.0
    
    if h < 6.0:  # Noite -> Amanhecer
        t = h / 6.0
        return lerp(night, sunrise, t)
    elif h < 8.0:  # Amanhecer -> Dia
        t = (h - 6.0) / 2.0
        return lerp(sunrise, day, t)
    elif h < 16.0:  # Dia
        return day
    elif h < 18.0:  # Dia -> Pôr do sol
        t = (h - 16.0) / 2.0
        return lerp(day, sunset, t)
    elif h < 20.0:  # Pôr do sol -> Noite
        t = (h - 18.0) / 2.0
        return lerp(sunset, night, t)
    else:  # Noite
        return night


def create_light_space_matrix(sun_dir, center_pos, ortho_size=140.0, near_plane=0.0, far_plane=260.0, shadow_size=4096):
    """Cria matriz light-space ortográfica adaptada ao sol.
    - Frustum centralizado próximo da câmera (XZ) mas ADELANTADO na direção do sol (center += sun_dir*offsetAhead)
    - ortho_size um pouco menor para ganhar precisão; near=0 e far menor para melhorar resolução de depth
    Retorna flatten column-major para glUniformMatrix4fv(GL_FALSE,...)."""
    # Projeção ortográfica
    proj = np.array([
        [2.0/ortho_size, 0, 0, 0],
        [0, 2.0/ortho_size, 0, 0],
        [0, 0, -2.0/(far_plane - near_plane), -(far_plane + near_plane)/(far_plane - near_plane)],
        [0, 0, 0, 1]
    ], dtype=np.float32)

    # Centraliza no plano do terreno próximo da câmera (Y = 0) e avança na direção do sol
    center = np.array([float(center_pos[0]), 0.0, float(center_pos[2])], dtype=np.float32)
    # Posiciona o frustum um pouco NA DIREÇÃO DO SOL (para trás ao longo da luz),
    # para garantir que os receptores (terreno) à frente da câmera fiquem dentro do volume de luz.
    offset_towards_sun = 60.0
    center = center - sun_dir * offset_towards_sun
    # Posição provisória da câmera de luz para calcular base s,u,f
    # Posiciona a "câmera" da luz do lado do sol e olhando PARA o centro (ao longo de -sun_dir)
    eye = center + sun_dir * 180.0
    up = np.array([0.0, 1.0, 0.0], dtype=np.float32)

    f = center - eye
    f = f / np.linalg.norm(f)
    s = np.cross(f, up); s = s / np.linalg.norm(s)
    u = np.cross(s, f)

    # Snap do frustum à grade da shadow map (texel snapping) para reduzir shimmering
    texel_world = ortho_size / float(shadow_size)
    # Coordenadas do centro nos eixos de luz
    x_l = np.dot(center, s)
    y_l = np.dot(center, u)
    x_l_snapped = np.round(x_l / texel_world) * texel_world
    y_l_snapped = np.round(y_l / texel_world) * texel_world
    delta_world = (x_l_snapped - x_l) * s + (y_l_snapped - y_l) * u
    center = center + delta_world
    # Recalcula eye e bases após snap
    eye = center + sun_dir * 180.0
    f = center - eye; f = f / np.linalg.norm(f)
    s = np.cross(f, up); s = s / np.linalg.norm(s)
    u = np.cross(s, f)

    view = np.identity(4, dtype=np.float32)
    view[0, :3] = s; view[1, :3] = u; view[2, :3] = -f
    view[0, 3] = -np.dot(s, eye)
    view[1, 3] = -np.dot(u, eye)
    view[2, 3] = np.dot(f, eye)

    if not hasattr(create_light_space_matrix, 'printed'):
        print("\n🔍 Shadow Frustum Dinâmico:")
        print(f"  Centro (camera.xz): ({center[0]:.1f}, {center[2]:.1f})")
        print(f"  ortho_size = {ortho_size} => escala = {2.0/ortho_size:.4f}")
        print(f"  near/far = {near_plane}/{far_plane}")
        create_light_space_matrix.printed = True

    return (proj @ view).T.flatten()


def create_shadow_fbo(size=2048):
    """Cria framebuffer para shadow mapping."""
    fbo = glGenFramebuffers(1)
    glBindFramebuffer(GL_FRAMEBUFFER, fbo)
    
    # Texture para depth
    depth_tex = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, depth_tex)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_DEPTH_COMPONENT32, size, size, 0, 
                 GL_DEPTH_COMPONENT, GL_FLOAT, None)
    # Para PCF manual, NEAREST evita filtragem dupla e melhora contraste
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_BORDER)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_BORDER)
    
    # Border color branco (sem sombra fora do range)
    border = np.array([1.0, 1.0, 1.0, 1.0], dtype=np.float32)
    glTexParameterfv(GL_TEXTURE_2D, GL_TEXTURE_BORDER_COLOR, border)
    
    # NO hardware shadow comparison - doing it manually in shader for better control
    # glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_COMPARE_MODE, GL_COMPARE_REF_TO_TEXTURE)
    # glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_COMPARE_FUNC, GL_LEQUAL)
    
    glFramebufferTexture2D(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_TEXTURE_2D, depth_tex, 0)
    
    # Sem color attachment
    glDrawBuffer(GL_NONE)
    glReadBuffer(GL_NONE)
    
    if glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE:
        raise RuntimeError("Shadow framebuffer incompleto!")
    
    glBindFramebuffer(GL_FRAMEBUFFER, 0)
    return fbo, depth_tex, size


def create_sky_cube():
    """Cria um cubo para renderizar o céu."""
    vertices = np.array([
        # Posições do cubo (apenas posições, sem normal/texcoord)
        -1, -1, -1,  1, -1, -1,  1,  1, -1, -1,  1, -1,  # Back
        -1, -1,  1,  1, -1,  1,  1,  1,  1, -1,  1,  1,  # Front
        -1, -1, -1, -1,  1, -1, -1,  1,  1, -1, -1,  1,  # Left
         1, -1, -1,  1,  1, -1,  1,  1,  1,  1, -1,  1,  # Right
        -1, -1, -1, -1, -1,  1,  1, -1,  1,  1, -1, -1,  # Bottom
        -1,  1, -1, -1,  1,  1,  1,  1,  1,  1,  1, -1,  # Top
    ], dtype=np.float32)
    
    indices = np.array([
        0, 1, 2, 0, 2, 3,        # Back
        4, 5, 6, 4, 6, 7,        # Front
        8, 9, 10, 8, 10, 11,     # Left
        12, 13, 14, 12, 14, 15,  # Right
        16, 17, 18, 16, 18, 19,  # Bottom
        20, 21, 22, 20, 22, 23   # Top
    ], dtype=np.uint32)
    
    vao = glGenVertexArrays(1)
    glBindVertexArray(vao)
    
    vbo = glGenBuffers(1)
    glBindBuffer(GL_ARRAY_BUFFER, vbo)
    glBufferData(GL_ARRAY_BUFFER, vertices.nbytes, vertices, GL_STATIC_DRAW)
    glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 0, None)
    glEnableVertexAttribArray(0)
    
    ebo = glGenBuffers(1)
    glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, ebo)
    glBufferData(GL_ELEMENT_ARRAY_BUFFER, indices.nbytes, indices, GL_STATIC_DRAW)
    
    glBindVertexArray(0)
    
    return vao, len(indices)


def main():
    """Função principal do programa."""
    # Inicializa GLFW
    if not glfw.init():
        print("Erro ao inicializar GLFW")
        sys.exit(1)
    
    # Configura OpenGL 3.3 Core Profile
    glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3)
    glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 3)
    glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
    
    # Cria janela
    window = glfw.create_window(WINDOW_WIDTH, WINDOW_HEIGHT, 
                                 "A3 - Computação Gráfica - OpenGL Avançado", 
                                 None, None)
    if not window:
        print("Erro ao criar janela GLFW")
        glfw.terminate()
        sys.exit(1)
    
    glfw.make_context_current(window)
    glfw.set_input_mode(window, glfw.CURSOR, glfw.CURSOR_DISABLED)
    
    # Configurações OpenGL
    glEnable(GL_DEPTH_TEST)
    glDepthFunc(GL_LESS)
    glEnable(GL_CULL_FACE)  # Habilita face culling para renderização correta
    glCullFace(GL_BACK)  # Culling de faces traseiras
    glFrontFace(GL_CCW)  # Faces frontais no sentido anti-horário
    
    print("=" * 60)
    print("IBMR - A3 - Computação Gráfica e Realidade Virtual")
    print("=" * 60)
    print("\nCarregando recursos...")
    
    # Carrega shaders
    try:
        terrain_prog = load_program_from_files(
            os.path.join(SHADER_DIR, 'terrain.vs'),
            os.path.join(SHADER_DIR, 'terrain.fs')
        )
        model_prog = load_program_from_files(
            os.path.join(SHADER_DIR, 'model.vs'),
            os.path.join(SHADER_DIR, 'model.fs')
        )
        shadow_prog = load_program_from_files(
            os.path.join(SHADER_DIR, 'shadow_depth.vs'),
            os.path.join(SHADER_DIR, 'shadow_depth.fs')
        )
        shadow_instanced_prog = load_program_from_files(
            os.path.join(SHADER_DIR, 'shadow_depth_instanced.vs'),
            os.path.join(SHADER_DIR, 'shadow_depth_instanced.fs')
        )
        sky_prog = load_program_from_files(
            os.path.join(SHADER_DIR, 'sky.vs'),
            os.path.join(SHADER_DIR, 'sky.fs')
        )
        sun_prog = load_program_from_files(
            os.path.join(SHADER_DIR, 'sun.vs'),
            os.path.join(SHADER_DIR, 'sun.fs')
        )
        stars_prog = load_program_from_files(
            os.path.join(SHADER_DIR, 'stars.vs'),
            os.path.join(SHADER_DIR, 'stars.fs')
        )
        debug_quad_prog = load_program_from_files(
            os.path.join(SHADER_DIR, 'debug_quad.vs'),
            os.path.join(SHADER_DIR, 'debug_quad.fs')
        )
        menu_prog = load_program_from_files(
            os.path.join(SHADER_DIR, 'menu.vs'),
            os.path.join(SHADER_DIR, 'menu.fs')
        )
        print("✓ Shaders carregados")
    except Exception as e:
        print(f"✗ Erro ao carregar shaders: {e}")
        glfw.terminate()
        sys.exit(1)
    
    # Cria terreno (300m x 300m)
    try:
        terrain = Terrain(size_meters=300.0, resolution=150, height_scale=15.0, seed=42)
        terrain_tex = load_texture(os.path.join(TEXTURES_DIR, 'terrain.jpg'))
        print("✓ Terreno gerado (300m x 300m)")
    except Exception as e:
        print(f"✗ Erro ao criar terreno: {e}")
        glfw.terminate()
        sys.exit(1)

    # Carrega shaders de partículas (Flash trail)
    try:
        particles_prog = load_program_from_files(
            os.path.join(SHADER_DIR, 'particles.vs'),
            os.path.join(SHADER_DIR, 'particles.fs')
        )
        print("✓ Shader de partículas carregado")
    except Exception as e:
        print(f"✗ Erro ao carregar shader de partículas: {e}")
        particles_prog = None
    # Shader de teia (quad texturizado)
    try:
        web_prog = load_program_from_files(
            os.path.join(SHADER_DIR, 'web.vs'),
            os.path.join(SHADER_DIR, 'web.fs')
        )
        print("✓ Shader de teia carregado")
    except Exception as e:
        print(f"✗ Erro ao carregar shader de teia: {e}")
        web_prog = None
    
    # Carrega modelos NPC (instâncias múltiplas) e prepara player separado
    models = []
    player_model = None  # modelo único que seguirá a câmera (sem mãos procedurais)
    # Obstáculos 2D (colisão do jogador) — definir ANTES de carregar modelos para evitar escopo local não associado
    obstacles_2d = []  # lista de tuplas (x, z, radius)
    try:
        # Prefer GLB models when available (newer assets). Fallback to OBJ.
        # Search recursively under MODELS_DIR to allow nested folders (e.g. models/glb/...)
        glb_files = []
        candidates = []
        for root, _, files in os.walk(MODELS_DIR):
            for fn in files:
                if fn.lower().endswith('.glb'):
                    rel = os.path.relpath(os.path.join(root, fn), MODELS_DIR)
                    glb_files.append(rel)
                elif fn.lower().endswith('.obj'):
                    rel = os.path.relpath(os.path.join(root, fn), MODELS_DIR)
                    candidates.append(rel)

        obj_files = []
        if len(glb_files) >= 4:
            obj_files = sorted(glb_files)[:4]
            print(f"✓ Usando modelos GLB (recursivo): {obj_files}")
        else:
            # fallback: use both GLB and OBJ found recursively
            all_candidates = sorted(glb_files + candidates)
            obj_files = all_candidates[:4]
            print(f"✓ Usando modelos (recursivo glb/obj): {obj_files}")
        
        if len(obj_files) < 4:
            print(f"⚠ Aviso: Apenas {len(obj_files)} modelos OBJ encontrados (necessário 4)")
        
        # Color schemes otimizados com análise normalizada [0-1]
        color_schemes = [
            {  # Personagem1 - Monge (roupa roxa, pele clara, barba/cabelo branco)
                'hair': (0.98, 0.98, 0.98),      # Cabelo/barba branco puro
                'face': (0.92, 0.82, 0.74),      # Rosto pele clara rosada
                'eyes': (0.18, 0.12, 0.10),      # Olhos marrom escuro
                'beard': (0.98, 0.98, 0.98),     # Barba branca
                'torso': (0.52, 0.32, 0.62),     # Túnica roxa vibrante
                'arms': (0.88, 0.78, 0.70),      # Pele clara dos braços
                'legs': (0.48, 0.30, 0.58),      # Robes/calça roxa
                'feet': (0.38, 0.28, 0.22),      # Sandálias marrom
            },
            {  # Personagem2 - SWAT (uniforme cinza tático completo)
                'hair': (0.22, 0.22, 0.24),      # Capacete cinza escuro
                'face': (0.40, 0.40, 0.42),      # Máscara/viseira cinza
                'eyes': (0.12, 0.12, 0.12),      # Equipamento escuro
                'torso': (0.34, 0.36, 0.38),     # Colete tático cinza
                'arms': (0.30, 0.32, 0.34),      # Proteção de braços
                'legs': (0.32, 0.32, 0.34),      # Calças táticas
                'feet': (0.20, 0.20, 0.20),      # Botas pretas
            },
            {  # Personagem3 - Civil (moletom cinza, pele asiática, cabelo preto)
                'hair': (0.18, 0.15, 0.12),      # Cabelo preto natural
                'face': (0.80, 0.70, 0.60),      # Pele asiática
                'eyes': (0.10, 0.07, 0.05),      # Olhos castanho escuro
                'torso': (0.50, 0.50, 0.52),     # Moletom cinza claro
                'arms': (0.77, 0.67, 0.57),      # Pele asiática (braços)
                'legs': (0.30, 0.34, 0.50),      # Jeans azul escuro
                'feet': (0.42, 0.42, 0.44),      # Tênis cinza
            },
            {  # Untitled - Biker (macacão vermelho, capacete preto)
                'hair': (0.12, 0.12, 0.12),      # Capacete preto fosco
                'face': (0.20, 0.20, 0.22),      # Viseira preta
                'eyes': (0.08, 0.08, 0.08),      # Viseira escura
                'torso': (0.72, 0.20, 0.20),     # Macacão vermelho intenso
                'arms': (0.70, 0.18, 0.18),      # Macacão vermelho (braços)
                'legs': (0.72, 0.20, 0.20),      # Macacão vermelho (pernas)
                'feet': (0.14, 0.14, 0.14),      # Botas pretas
            },
        ]
        
        # Cores realistas para cada personagem (tons de pele + roupas)
        model_colors = [
            np.array([0.85, 0.65, 0.50], dtype=np.float32),  # Tom de pele claro
            np.array([0.55, 0.40, 0.30], dtype=np.float32),  # Tom de pele médio
            np.array([0.35, 0.25, 0.20], dtype=np.float32),  # Tom de pele escuro
            np.array([0.70, 0.55, 0.45], dtype=np.float32),  # Tom de pele médio-claro
        ]
        
        # Detect if an external player model file is provided so we don't steal
        # one instance from the first NPC model.
        has_external_player = PLAYER_OBJ_PATH is not None and os.path.isfile(PLAYER_OBJ_PATH)

        for i, filename in enumerate(obj_files):
            filepath = os.path.join(MODELS_DIR, filename)
            color_scheme = color_schemes[i % len(color_schemes)]
            # Se tivermos um player externo, todos os NPCs têm 20 instâncias.
            # Caso contrário, reservamos 1 instância do primeiro modelo para o player.
            npc_instances = 20 if has_external_player else (20 if i > 0 else 19)
            model = build_loaded_model(filepath, instances=npc_instances, area_size=280.0, seed=100+i, color_scheme=color_scheme)

            # Carrega textura se disponível
            if model.texture_path:
                model.albedo_tex = load_texture(model.texture_path)
            else:
                model.kd_color = model_colors[i % len(model_colors)]
                model.albedo_tex = load_texture("__nao_existe__.png")

            # Ajusta posições iniciais para o terreno (NPCs)
            for j in range(model.instance_count):
                x = model.instances[j, 0, 3]
                z = model.instances[j, 2, 3]
                ground_y = terrain.height_at(x, z)
                model.instances[j, 1, 3] = ground_y
            model.update_instance_transforms(model.instances)

            # If no external player model is provided, create player_model from
            # the first loaded NPC mesh (reserve one instance above).
            if not has_external_player and i == 0 and player_model is None:
                pm = np.identity(4, dtype=np.float32)
                pm[1,3] = 0.0
                player_model = InstancedModel(model.vertices, model.normals, model.texcoords,
                                              instances=np.array([pm], dtype=np.float32),
                                              kd_color=model.kd_color, texture_path=model.texture_path,
                                              vertex_colors=model.vertex_colors)
                player_model.albedo_tex = model.albedo_tex
                print(f"✓ Player model criado a partir de {filename} (fallback)")

            models.append(model)
            print(f"✓ Modelo NPC {i+1}/4 carregado: {filename} ({model.instance_count} instâncias)")
            print(f"  - Vértices: {len(model.vertices)}, VAO: {model.vao}")
            print(f"  - Textura: {model.texture_path if model.texture_path else 'NENHUMA'}")
            print(f"  - Cor Kd: {model.kd_color}")
            if model.instance_count > 0:
                print(f"  - Posição exemplo: ({model.instances[0, 0, 3]:.1f}, {model.instances[0, 1, 3]:.1f}, {model.instances[0, 2, 3]:.1f})")
        # (Removido) árvores e casa — solicitado pelo usuário
        obstacles_2d.clear()

        # ==== Substitui player por modelo custom se arquivo existir na raiz ====
        if has_external_player:
            try:
                print(f"\n>> Carregando modelo custom do jogador: {os.path.basename(PLAYER_OBJ_PATH)}")
                # Suporta GLB e OBJ para modelo do jogador
                ext = os.path.splitext(PLAYER_OBJ_PATH)[1].lower()
                if ext == '.glb':
                    verts, norms, texc, tex_from_glb = parse_glb(PLAYER_OBJ_PATH)
                    mtl_file = None
                else:
                    verts, norms, texc, mtl_file = parse_obj(PLAYER_OBJ_PATH)
                # Escala para ~1.80m de altura (como build_loaded_model faz)
                if len(verts) > 0:
                    minY = float(np.min(verts[:,1])); maxY = float(np.max(verts[:,1])); h = maxY - minY
                    if h > 0:
                        scale = 1.80 / h
                        verts *= scale
                        # Re-centraliza pés no chão
                        verts[:,1] -= verts[:,1].min()
                        print(f"   > Escala aplicada: {scale:.6f} | Altura final: {verts[:,1].max():.2f}m")
                kd_color = np.array([0.8,0.8,0.8], dtype=np.float32)
                tex_path_abs = None
                if mtl_file:
                    mtl_path = os.path.join(os.path.dirname(PLAYER_OBJ_PATH), mtl_file)
                    kd_color, map_kd = parse_mtl(mtl_path)
                    if map_kd:
                        cand1 = os.path.join(os.path.dirname(PLAYER_OBJ_PATH), map_kd)
                        cand2 = os.path.join(TEXTURES_DIR, map_kd)
                        if os.path.isfile(cand1):
                            tex_path_abs = cand1
                        elif os.path.isfile(cand2):
                            tex_path_abs = cand2
                        else:
                            print(f"   ! Textura referida no MTL não encontrada: {map_kd}")
                # Fallback: procurar textura com mesmo nome do OBJ (png/jpg/jpeg) no diretório da raiz e em textures/
                if tex_path_abs is None:
                    base_name = os.path.splitext(os.path.basename(PLAYER_OBJ_PATH))[0]
                    candidates = [
                        os.path.join(os.path.dirname(PLAYER_OBJ_PATH), base_name + ext) for ext in ['.png', '.jpg', '.jpeg']
                    ] + [
                        os.path.join(TEXTURES_DIR, base_name + ext) for ext in ['.png', '.jpg', '.jpeg']
                    ]
                    for cpath in candidates:
                        if os.path.isfile(cpath):
                            tex_path_abs = cpath
                            print(f"   > Textura detectada automaticamente: {os.path.basename(cpath)}")
                            break
                # Se for GLB e ainda não encontramos textura, tenta usar textura extraída pelo parser
                if tex_path_abs is None and ext == '.glb' and 'tex_from_glb' in locals() and tex_from_glb:
                    tex_path_abs = tex_from_glb
                    print(f"   > Usando textura extraída do GLB: {os.path.basename(tex_path_abs)}")
                # Se ainda nada e é GLB, primeiro tenta procurar em `textures/` num caminho análogo ao do models/
                if tex_path_abs is None and ext == '.glb' and os.path.isdir(TEXTURES_DIR):
                    try:
                        rel = os.path.relpath(PLAYER_OBJ_PATH, MODELS_DIR)
                        rel_dir = os.path.dirname(rel)
                        candidate_dir = os.path.join(TEXTURES_DIR, rel_dir)
                        if os.path.isdir(candidate_dir):
                            for fn_t in os.listdir(candidate_dir):
                                if fn_t.lower().endswith(('.png', '.jpg', '.jpeg')):
                                    tex_path_abs = os.path.join(candidate_dir, fn_t)
                                    print(f"   > Textura encontrada em textures/ caminho análogo: {os.path.relpath(tex_path_abs, BASE_DIR)}")
                                    break
                        # tenta também um nível acima (alguns pacotes colocam texturas em uma pasta pai)
                        if tex_path_abs is None:
                            parent_dir = os.path.dirname(candidate_dir)
                            if os.path.isdir(parent_dir):
                                for fn_t in os.listdir(parent_dir):
                                    if fn_t.lower().endswith(('.png', '.jpg', '.jpeg')):
                                        tex_path_abs = os.path.join(parent_dir, fn_t)
                                        print(f"   > Textura encontrada em textures/ pai: {os.path.relpath(tex_path_abs, BASE_DIR)}")
                                        break
                    except Exception:
                        pass
                    # Se ainda nada, procura recursivamente por arquivos que contenham o stem do GLB ou 'spider'
                    if tex_path_abs is None:
                        stem = os.path.splitext(os.path.basename(PLAYER_OBJ_PATH))[0].lower()
                        # Também procura em uma subpasta 'textures' ao lado do GLB (ex.: models/.../textures/*)
                        try:
                            # Sobe hierarquia a partir da pasta do GLB procurando uma subpasta 'textures'
                            cur = os.path.dirname(PLAYER_OBJ_PATH)
                            pick = None
                            while True:
                                candidate_textures = os.path.join(cur, 'textures')
                                if os.path.isdir(candidate_textures):
                                    files = sorted(os.listdir(candidate_textures))
                                    # prefira arquivos com 'upper' ou 'lower' no nome
                                    for fn_t in files:
                                        tl = fn_t.lower()
                                        if tl.endswith(('.png', '.jpg', '.jpeg')) and ('upper' in tl or 'lower' in tl or 'body' in tl):
                                            pick = fn_t; break
                                    if pick is None:
                                        for fn_t in files:
                                            if fn_t.lower().endswith(('.png', '.jpg', '.jpeg')):
                                                pick = fn_t; break
                                    if pick:
                                        tex_path_abs = os.path.join(candidate_textures, pick)
                                        print(f"   > Textura encontrada em pasta textures acima do GLB: {os.path.relpath(tex_path_abs, BASE_DIR)}")
                                        break
                                # Se chegamos no MODELS_DIR raiz ou no sistema de arquivos, paramos
                                if os.path.abspath(cur) == os.path.abspath(MODELS_DIR) or os.path.dirname(cur) == cur:
                                    break
                                cur = os.path.dirname(cur)
                        except Exception:
                            pass
                        if tex_path_abs is None:
                            for t_root, _, t_files in os.walk(TEXTURES_DIR):
                                found = False
                                for tfn in t_files:
                                    tl = tfn.lower()
                                    if tl.endswith(('.png', '.jpg', '.jpeg')) and (stem in tl or 'spider' in tl):
                                        tex_path_abs = os.path.join(t_root, tfn)
                                        print(f"   > Textura encontrada em textures/ recursivo: {os.path.relpath(tex_path_abs, BASE_DIR)}")
                                        found = True
                                        break
                                if found:
                                    break
                # Matriz identidade de instância
                pm = np.identity(4, dtype=np.float32)
                pm[1,3] = 0.0
                player_model = InstancedModel(verts, norms, texc, instances=np.array([pm], dtype=np.float32), kd_color=kd_color, texture_path=tex_path_abs)
                if tex_path_abs:
                    player_model.albedo_tex = load_texture(tex_path_abs)
                    print(f"   > Textura carregada: {os.path.basename(tex_path_abs)}")
                else:
                    player_model.albedo_tex = load_texture("__nao_existe__.png")
                print("✓ Player substituído por modelo custom")
            except Exception as e:
                print(f"   ! Falha ao carregar modelo custom: {e}")

    except Exception as e:
        print(f"✗ Erro ao carregar modelos: {e}")
        glfw.terminate()
        sys.exit(1)
    
    # Cria shadow map
    try:
        shadow_fbo, shadow_tex, shadow_size = create_shadow_fbo(4096)
        print("✓ Shadow mapping configurado (4096x4096)")
    except Exception as e:
        print(f"✗ Erro ao criar shadow map: {e}")
        glfw.terminate()
        sys.exit(1)
    
    # Cria sky cube
    try:
        sky_vao, sky_count = create_sky_cube()
        print("✓ Skybox criado")
    except Exception as e:
        print(f"✗ Erro ao criar skybox: {e}")
        glfw.terminate()
        sys.exit(1)
    
    # Cria esfera visual do sol
    try:
        sun_vao, sun_count = create_sun_sphere(radius=1.0, segments=20)
        print("✓ Sol visual criado")
        
        # Cria lua (usa mesma geometria que o sol)
        moon_vao, moon_count = create_moon_sphere(radius=1.0, segments=20)
        print("✓ Lua visual criada")
        
        # Cria estrelas no céu noturno
        stars_vao, stars_count = create_stars(count=500, distance=900.0)
        print("✓ Estrelas criadas (500 pontos)")
        
        # Cria quad para debug do shadow map (canto superior direito) e menu
        quad_vertices = np.array([
            # pos (x, y)     # texcoord (u, v)
            0.5, 0.5,        0.0, 0.0,  # Top-left
            1.0, 0.5,        1.0, 0.0,  # Top-right
            1.0, 1.0,        1.0, 1.0,  # Bottom-right
            
            0.5, 0.5,        0.0, 0.0,  # Top-left
            1.0, 1.0,        1.0, 1.0,  # Bottom-right
            0.5, 1.0,        0.0, 1.0,  # Bottom-left
        ], dtype=np.float32)
        
        debug_quad_vao = glGenVertexArrays(1)
        debug_quad_vbo = glGenBuffers(1)
        glBindVertexArray(debug_quad_vao)
        glBindBuffer(GL_ARRAY_BUFFER, debug_quad_vbo)
        glBufferData(GL_ARRAY_BUFFER, quad_vertices.nbytes, quad_vertices, GL_STATIC_DRAW)
        glEnableVertexAttribArray(0)
        glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 16, ctypes.c_void_p(0))
        glEnableVertexAttribArray(1)
        glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, 16, ctypes.c_void_p(8))
        glBindVertexArray(0)
        # Fullscreen quad for menu (covers full screen)
        menu_quad = np.array([
            -1.0, -1.0,  0.0, 0.0,
             1.0, -1.0,  1.0, 0.0,
             1.0,  1.0,  1.0, 1.0,
            -1.0, -1.0,  0.0, 0.0,
             1.0,  1.0,  1.0, 1.0,
            -1.0,  1.0,  0.0, 1.0,
        ], dtype=np.float32)
        menu_vao = glGenVertexArrays(1)
        menu_vbo = glGenBuffers(1)
        glBindVertexArray(menu_vao)
        glBindBuffer(GL_ARRAY_BUFFER, menu_vbo)
        glBufferData(GL_ARRAY_BUFFER, menu_quad.nbytes, menu_quad, GL_STATIC_DRAW)
        glEnableVertexAttribArray(0)
        glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 16, ctypes.c_void_p(0))
        glEnableVertexAttribArray(1)
        glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, 16, ctypes.c_void_p(8))
        glBindVertexArray(0)
        print("✓ Debug quad criado")
    except Exception as e:
        print(f"✗ Erro ao criar sol: {e}")
    
    # Inicializa câmera (altura ajustada para terreno)
    initial_height = terrain.height_at(0.0, 0.0) + 2.0
    camera = FirstPersonCamera(position=np.array([0.0, initial_height, 0.0], dtype=np.float32))
    
    # Configurações de tempo
    last_time = time.time()
    game_hour = 7.0  # Começa às 7h da manhã (amanhecer, sombras mais longas)
    
    # Fog density
    fog_density = 0.0012
    
    # Debug mode para visualizar shadow map
    debug_shadow_map = False
    debug_terrain_shadow = False  # novo: visualizar fator de sombra no terreno
    debug_clouds = False  # F5: mostra ruído/densidade bruta das nuvens
    menu_active = False  # ESC abre/fecha menu pausa
    menu_selection = 0   # índice da opção atual
    menu_options = []
    waiting_for_key = False  # modo de remap em andamento
    remap_order = ['forward','back','left','right','jump','sprint']
    remap_index = 0
    mouse_prev_left = False

    # ===== Configurações persistentes =====
    SETTINGS_PATH = os.path.join(BASE_DIR, 'settings.json')
    import json
    def load_settings():
        try:
            with open(SETTINGS_PATH, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return {
                'fullscreen': False,
                'window': {'x': 100, 'y': 100, 'w': WINDOW_WIDTH, 'h': WINDOW_HEIGHT},
                'controls': {
                    'forward': 'W', 'back': 'S', 'left': 'A', 'right': 'D',
                    'jump': 'SPACE', 'sprint': 'LEFT_SHIFT'
                }
            }
    def save_settings(s):
        try:
            with open(SETTINGS_PATH, 'w', encoding='utf-8') as f:
                json.dump(s, f, indent=2)
        except Exception:
            pass

    settings = load_settings()
    # Super velocidade e partículas
    super_speed_active = False
    super_speed_multiplier = 3.0  # 3x mais rápido
    particle_trail_enabled = False
    # Terceira pessoa toggle
    third_person = False
    third_person_recoil = 6.0  # Aumentado de 4.5 para 6.0m para melhor visualização
    prev_v_key = glfw.RELEASE
    # Calibração de yaw do modelo (pés apontando na direção da câmera)
    # Offset padrão de -90° (270°) para este modelo específico do Homem-Aranha
    yaw_offset_deg = float(settings.get('yaw_offset_deg', -90.0))
    prev_br_left = glfw.RELEASE
    prev_br_right = glfw.RELEASE
    prev_key_o = glfw.RELEASE
    prev_key_p = glfw.RELEASE
    # Debug de orientação (F6)
    orientation_debug = False
    prev_f6_key = glfw.RELEASE
    last_orient_debug_time = 0.0
    # Guarda offset original para restaurar ao sair da 3ª pessoa
    first_person_yaw_offset_stored = yaw_offset_deg
    # Flag para auto-ajuste simples quando entrar em 3ª pessoa (DESABILITADO - mantém offset do usuário)
    auto_third_person_offset = False
    # Suprimir partículas Flash por curto período após atirar teia (RMB)
    web_fx_suppress_until = 0.0

    def build_menu_options():
        return [
            "Continuar",
            f"Tela Cheia: {'ON' if settings.get('fullscreen', False) else 'OFF'}",
            f"Super Velocidade: {'ON' if super_speed_active else 'OFF'}",
            "Config Controles",
            "Teleportar",
            "Toggle ShadowMap",
            "Toggle TerrainShadow",
            "Toggle CloudDebug",
            "Sair"
        ]
    menu_options = build_menu_options()

    # Helpers para mapear string -> glfw key const
    def key_from_name(name: str):
        name = name.upper()
        if len(name) == 1 and 'A' <= name <= 'Z':
            return getattr(glfw, f'KEY_{name}')
        special = {
            'SPACE': glfw.KEY_SPACE,
            'LEFT_SHIFT': glfw.KEY_LEFT_SHIFT,
            'RIGHT_SHIFT': glfw.KEY_RIGHT_SHIFT,
            'LEFT_CONTROL': glfw.KEY_LEFT_CONTROL,
            'RIGHT_CONTROL': glfw.KEY_RIGHT_CONTROL,
            'UP': glfw.KEY_UP,
            'DOWN': glfw.KEY_DOWN,
            'LEFT': glfw.KEY_LEFT,
            'RIGHT': glfw.KEY_RIGHT,
        }
        return special.get(name, glfw.KEY_UNKNOWN)

    def name_from_key(code: int):
        # Reverse for a few known keys
        rev = {
            glfw.KEY_SPACE: 'SPACE',
            glfw.KEY_LEFT_SHIFT: 'LEFT_SHIFT',
            glfw.KEY_RIGHT_SHIFT: 'RIGHT_SHIFT',
            glfw.KEY_LEFT_CONTROL: 'LEFT_CONTROL',
            glfw.KEY_RIGHT_CONTROL: 'RIGHT_CONTROL',
            glfw.KEY_UP: 'UP', glfw.KEY_DOWN: 'DOWN',
            glfw.KEY_LEFT: 'LEFT', glfw.KEY_RIGHT: 'RIGHT',
        }
        if code in rev: return rev[code]
        for ch in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
            if code == getattr(glfw, f'KEY_{ch}'): return ch
        return str(code)

    # Controles do jogador (glfw codes)
    controls = {
        'forward': key_from_name(settings['controls'].get('forward', 'W')),
        'back': key_from_name(settings['controls'].get('back', 'S')),
        'left': key_from_name(settings['controls'].get('left', 'A')),
        'right': key_from_name(settings['controls'].get('right', 'D')),
        'jump': key_from_name(settings['controls'].get('jump', 'SPACE')),
        'sprint': key_from_name(settings['controls'].get('sprint', 'LEFT_SHIFT')),
    }

    # Estado de janela para fullscreen toggle
    windowed_pos = [settings['window']['x'], settings['window']['y']]
    windowed_size = [settings['window']['w'], settings['window']['h']]
    is_fullscreen = False
    def apply_fullscreen(enable: bool):
        nonlocal is_fullscreen, windowed_pos, windowed_size
        if enable and not is_fullscreen:
            # salva pos/size atuais
            xpos, ypos = glfw.get_window_pos(window)
            ww, wh = glfw.get_window_size(window)
            windowed_pos = [xpos, ypos]
            windowed_size = [ww, wh]
            monitor = glfw.get_primary_monitor()
            mode = glfw.get_video_mode(monitor)
            glfw.set_window_monitor(window, monitor, 0, 0, mode.size.width, mode.size.height, mode.refresh_rate)
            is_fullscreen = True
        elif not enable and is_fullscreen:
            glfw.set_window_monitor(window, None, windowed_pos[0], windowed_pos[1], windowed_size[0], windowed_size[1], 0)
            is_fullscreen = False
        settings['fullscreen'] = is_fullscreen
        settings['window'] = {'x': windowed_pos[0], 'y': windowed_pos[1], 'w': windowed_size[0], 'h': windowed_size[1]}
        save_settings(settings)

    # ===== Menu overlay texture (PIL -> OpenGL) =====
    menu_tex = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, menu_tex)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
    glBindTexture(GL_TEXTURE_2D, 0)
    menu_dirty = True

    def menu_image():
        # Build a 1024x576 transparent RGBA image with text
        W, H = 1024, 576
        img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        try:
            font_title = ImageFont.truetype("arial.ttf", 40)
            font_item = ImageFont.truetype("arial.ttf", 28)
            font_small = ImageFont.truetype("arial.ttf", 20)
        except Exception:
            font_title = ImageFont.load_default()
            font_item = ImageFont.load_default()
            font_small = ImageFont.load_default()

        # Panel
        panel_w, panel_h = 720, 420
        px = (W - panel_w) // 2
        py = (H - panel_h) // 2
        # Semi-transparent panel background
        draw.rectangle([px, py, px + panel_w, py + panel_h], fill=(15, 18, 24, 220), outline=(220, 220, 220, 180))

        # Title
        title = "Menu de Pausa"
        draw.text((px + 20, py + 16), title, font=font_title, fill=(255, 255, 255, 255))

        # If in remap mode, show prompt under title
        if waiting_for_key:
            prompt = f"Remapeando: {remap_order[remap_index]} — pressione nova tecla (ESC para cancelar)"
            draw.text((px + 20, py + 56), prompt, font=font_small, fill=(255, 230, 120, 255))

        # Options
        oy = py + 80 if not waiting_for_key else py + 100
        for i, opt in enumerate(menu_options):
            sel = (i == menu_selection)
            prefix = "> " if sel else "  "
            color = (255, 255, 255, 255) if sel else (200, 200, 200, 255)
            if sel:
                # highlight bar
                draw.rectangle([px + 12, oy - 6, px + panel_w - 12, oy + 28], fill=(80, 120, 255, 80))
            draw.text((px + 24, oy), prefix + opt, font=font_item, fill=color)
            oy += 40

        # Controls summary on the right
        cx = px + panel_w - 260
        cy = py + 80
        draw.text((cx, cy), "Controles:", font=font_item, fill=(255, 255, 255, 255))
        cy += 32
        labels = [
            ("Frente", 'forward'), ("Trás", 'back'), ("Esquerda", 'left'), ("Direita", 'right'),
            ("Pular", 'jump'), ("Correr", 'sprint')
        ]
        for label, keyname in labels:
            key_text = name_from_key(controls.get(keyname, glfw.KEY_UNKNOWN))
            draw.text((cx, cy), f"{label}: {key_text}", font=font_small, fill=(210, 210, 210, 255))
            cy += 24

        # Footer help
        foot = "W/S ou ↑/↓ ou Mouse para navegar • Enter/Clique para selecionar • ESC para fechar"
        draw.text((px + 20, py + panel_h - 36), foot, font=font_small, fill=(180, 180, 180, 255))
        return img

    def upload_menu_texture():
        nonlocal menu_dirty
        if not menu_dirty:
            return
        img = menu_image().transpose(Image.FLIP_TOP_BOTTOM)
        data = np.frombuffer(img.tobytes(), dtype=np.uint8)
        glBindTexture(GL_TEXTURE_2D, menu_tex)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, img.width, img.height, 0, GL_RGBA, GL_UNSIGNED_BYTE, data)
        glBindTexture(GL_TEXTURE_2D, 0)
        menu_dirty = False
    time_paused = False  # F4: pausa a hora do jogo para estabilizar sombras
    frame_count = 0
    elapsed_time = 0.0  # tempo contínuo para animar nuvens
    shadow_debug_printed = False
    # (obstacles_2d já definido no início antes do try de modelos)
    # Partículas Flash (buffers dinâmicos)
    MAX_PARTICLES = 2000
    particle_count = 0
    # Estrutura: pos(x,y,z), size, color(r,g,b,aSeed), vel(x,y,z) = 3+1+4+3 = 11 floats
    particle_stride = 11
    particle_data = np.zeros(MAX_PARTICLES * particle_stride, dtype=np.float32)
    # OpenGL buffers
    particles_vao = glGenVertexArrays(1)
    particles_vbo = glGenBuffers(1)
    glBindVertexArray(particles_vao)
    glBindBuffer(GL_ARRAY_BUFFER, particles_vbo)
    glBufferData(GL_ARRAY_BUFFER, particle_data.nbytes, particle_data, GL_DYNAMIC_DRAW)
    # Layout
    offset = 0
    glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, particle_stride*4, ctypes.c_void_p(offset))
    glEnableVertexAttribArray(0)
    offset += 12
    glVertexAttribPointer(1, 1, GL_FLOAT, GL_FALSE, particle_stride*4, ctypes.c_void_p(offset))
    glEnableVertexAttribArray(1)
    offset += 4
    glVertexAttribPointer(2, 4, GL_FLOAT, GL_FALSE, particle_stride*4, ctypes.c_void_p(offset))
    glEnableVertexAttribArray(2)
    offset += 16
    glVertexAttribPointer(3, 3, GL_FLOAT, GL_FALSE, particle_stride*4, ctypes.c_void_p(offset))
    glEnableVertexAttribArray(3)
    glBindVertexArray(0)
    last_emit_time = 0.0
    emit_interval = 0.005  # 200 Hz emissão em super velocidade (mais suave)

    def spawn_particle(px, py, pz, vx, vy, vz, size_override=None, color=None):
        nonlocal particle_count
        if particle_count >= MAX_PARTICLES:
            # recicla (circular)
            particle_count = 0
        idx = particle_count
        base = idx * particle_stride
        particle_data[base:base+3] = (px, py, pz)
        particle_data[base+3] = (size_override if size_override is not None else np.random.uniform(12.0, 20.0))  # tamanho base maior
        # color seed (store seed in alpha channel) - permite override para teia
        if color is None:
            # Flash: amarelo elétrico brilhante (amarelo puro com toque de branco)
            particle_data[base+4:base+8] = (1.0, 1.0, 0.3, np.random.uniform(0.0, 1.0))
        else:
            particle_data[base+4:base+8] = color
        particle_data[base+8:base+11] = (vx, vy, vz)
        particle_count += 1

    def update_particles(dt):
        # Integrar e aplicar fade / alongamento
        for i in range(particle_count):
            base = i * particle_stride
            # posição
            px, py, pz = particle_data[base:base+3]
            vx, vy, vz = particle_data[base+8:base+11]
            # damping leve
            vx *= (1.0 - 1.5*dt)
            vy *= (1.0 - 1.5*dt)
            vz *= (1.0 - 1.5*dt)
            px += vx * dt
            py += vy * dt
            pz += vz * dt
            particle_data[base:base+3] = (px, py, pz)
            particle_data[base+8:base+11] = (vx, vy, vz)
            # fade tamanho
            particle_data[base+3] *= (1.0 - 0.9*dt)
            # fade cor
            particle_data[base+4] *= (1.0 - 0.5*dt)  # r
            particle_data[base+5] *= (1.0 - 0.6*dt)  # g
            particle_data[base+6] *= (1.0 - 0.4*dt)  # b
        # Atualiza VBO
        glBindBuffer(GL_ARRAY_BUFFER, particles_vbo)
        glBufferSubData(GL_ARRAY_BUFFER, 0, particle_data.nbytes, particle_data)
        glBindBuffer(GL_ARRAY_BUFFER, 0)

    # Teia: quad dinâmico com textura
    def create_web_texture(size=64):
        # Gera textura RGBA com padrão de "teia" (linhas transversais)
        import numpy as _np
        tex = _np.zeros((size, size, 4), dtype=_np.uint8)
        # bordas verticais (fios laterais)
        for x in range(size):
            for y in range(size):
                u = x / float(size-1)
                v = y / float(size-1)
                # Linhas horizontais a cada 1/8
                band = 8
                is_line = (y % band == 0) or (y % band == 1)
                # fios laterais mais grossos
                side = (x < 2) or (x > size-3)
                alpha = 0
                if side:
                    alpha = 255
                elif is_line:
                    # afunila no centro (mais fino)
                    w = abs(u-0.5)
                    alpha = int(200 * (1.0 - _np.clip(w*2.0, 0.0, 1.0)))
                if alpha>0:
                    tex[y, x, :] = (255, 255, 255, alpha)
        # leve suavização vertical
        glId = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, glId)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, size, size, 0, GL_RGBA, GL_UNSIGNED_BYTE, tex)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
        glGenerateMipmap(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, 0)
        return glId

    web_tex = create_web_texture(64)
    # VBO/VAO para quad (4 vértices) pos+uv
    web_vao = glGenVertexArrays(1)
    web_vbo = glGenBuffers(1)
    glBindVertexArray(web_vao)
    glBindBuffer(GL_ARRAY_BUFFER, web_vbo)
    web_stride = 5 * 4
    glBufferData(GL_ARRAY_BUFFER, 4*web_stride, None, GL_DYNAMIC_DRAW)
    glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, web_stride, ctypes.c_void_p(0))
    glEnableVertexAttribArray(0)
    glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, web_stride, ctypes.c_void_p(12))
    glEnableVertexAttribArray(1)
    glBindVertexArray(0)

    # Estado da teia/swing
    web_active = False
    web_swinging = False
    web_anchor = np.array([0.0,0.0,0.0], dtype=np.float32)
    web_fade = 0.0
    web_shot_time = 0.0
    web_hold = False
    web_rope_len = 10.0
    web_vel = np.zeros(3, dtype=np.float32)
    prev_lmb = glfw.RELEASE
    # Projéteis de teia (não-swing)
    web_projectiles = []  # lista de dicts: {'pos':np.array3, 'vel':np.array3, 'life':float}
    MAX_WEB_PROJ = 200
    prev_rmb = glfw.RELEASE
    
    # TESTE: Mudar para 12h (meio-dia) para testar sombras com sol alto
    # game_hour = 12.0  # Descomente para testar ao meio-dia
    
    print("\n" + "=" * 60)
    print("CONTROLES:")
    print("  WASD       - Movimentação")
    print("  Shift      - Correr")
    print("  Espaço     - Pular")
    print("  Mouse      - Olhar ao redor")
    print("  T          - Teleportar para modelo")
    print("  F1         - Info de debug")
    print("  F2         - Visualizar Shadow Map")
    print("  F3         - Terrain Shadow Factor")
    print("  F4         - Pausar Tempo do Jogo")
    print("  F5         - Debug Nuvens (ruído)")
    print("  O          - Aumentar hora (avançar 1h)")
    print("  P          - Reduzir hora (voltar 1h)")
    print("  Botão Esq  - Teia e Swing (segurar)")
    print("  Botão Dir  - Atirar teia (projétil)")
    print("  ESC        - Sair")
    print("=" * 60)
    
    print(f"\n{'SISTEMA INICIADO':^60}")
    print("=" * 60)
    print(f"⏰ Hora inicial: 07:00 (amanhecer)")
    print(f"   → 1 minuto real = 1 hora no jogo (ciclo completo: 24min)")
    print(f"\n☀️  Sol dinâmico: ATIVO")
    print(f"   → Movimento: Leste (X+) → Oeste (X-)")
    print(f"   → Amanhecer: 06:00 | Meio-dia: 12:00 | Pôr do sol: 18:00")
    print(f"\n🎨 Céu dinâmico: ATIVO")
    print(f"   → Noite: Azul escuro | Amanhecer: Laranja")
    print(f"   → Dia: Azul claro | Pôr do sol: Laranja/vermelho")
    print(f"\n🌫️  Neblina (Fog): ATIVA")
    print(f"   → Densidade: {fog_density:.4f}")
    print(f"   → Cor ajustada ao céu automaticamente")
    print(f"\n🗺️  Shadow Mapping: ATIVO")
    print(f"   → Resolução: 4096x4096")
    print(f"   → Sombras projetadas do sol dinâmico")
    total_npc = sum(m.instance_count for m in models)
    print(f"\n👤 NPCs: {total_npc} instâncias")
    print(f"   → {len(models)} tipos de modelos com vertex colors")
    if 'has_external_player' in locals() and has_external_player:
        print(f"   → Player usa modelo custom (GLB/OBJ) e segue a câmera")
    else:
        print(f"   → Player usa mesh do primeiro modelo e segue a câmera")
    print(f"\n📍 Posição inicial: ({camera.position[0]:.1f}, {camera.position[1]:.1f}, {camera.position[2]:.1f})")
    print("=" * 60 + "\n")
    
    # Loop principal
    last_hour_print = -1  # Para imprimir mudança de hora

    # Inicializa direção do sol e cor do céu para evitar NameError em debug precoce
    sun_dir = compute_sun_direction(game_hour)
    sky_color = compute_sky_color(game_hour)

    # (Removido sistema de mãos e disco de sombra; player usa modelo 3D seguindo câmera)
    
    # Estado para animação/orientação do player
    last_cam_pos = camera.position.copy()
    smoothed_speed = 0.0
    # Controle de orientação "humana": corpo (pés) gira com limite de velocidade
    model_yaw = float(camera.yaw)  # inicial, será sobreescrito após camera.update a cada frame
    player_body_yaw = float(camera.yaw)  # yaw do corpo/pés que segue a câmera com taxa limitada
    MAX_TURN_SPEED_IDLE = 120.0   # graus/seg, parado
    MAX_TURN_SPEED_MOVE = 240.0   # graus/seg, andando/correndo
    def shortest_angle_deg(d):
        return (d + 180.0) % 360.0 - 180.0
    player_state = 0  # 0 idle,1 walk,2 run,3 jump
    # Yaw offset agora é configurável em tempo de execução (yaw_offset_deg)
    player_jump_offset = 0.0  # elevação do corpo durante pulo, desacoplada da câmera
    # Sistema de tiers de super velocidade (aceleração progressiva visual)
    speed_tier = 0            # 0..5
    tier_charge_time = 0.0    # acumula tempo acima do limiar para subir tier
    TIER_CHARGE_SECONDS = 1.2
    TIER_SPEED_THRESHOLD = 8.0  # velocidade suavizada mínima para carregar próximo tier
    # Posição lógica do jogador (independente da câmera em 3ª pessoa)
    player_pos = camera.position.copy()
    last_player_pos = camera.position.copy()
    player_visual_pos = camera.position.copy()  # Posição VISUAL do modelo (pode ser diferente em 3ª pessoa)
    # Sistema de teias
    last_web_time = 0.0
    WEB_INTERVAL = 0.35
    def raycast_terrain(origin, direction, max_dist=60.0, step=0.5):
        # Retorna ponto de impacto no terreno ou ponto a max_dist
        dirn = direction / (np.linalg.norm(direction) + 1e-6)
        t = step
        hit = None
        while t <= max_dist:
            p = origin + dirn * t
            gy = terrain.height_at(p[0], p[2]) + 0.02
            if p[1] <= gy:
                hit = np.array([p[0], gy, p[2]], dtype=np.float32)
                break
            t += step
        if hit is None:
            hit = origin + dirn * max_dist
        return hit

    def lerp_angle(a, b, t):
        d = (b - a + 180.0) % 360.0 - 180.0
        return a + d * t

    def build_player_matrix(player_pos, model_yaw, yaw_offset_deg, third_person, smoothed_speed,
                             elapsed_time, player_jump_offset, terrain, player_model):
        """Constrói a matriz de transformação do player de forma consistente para qualquer passe.

        Regras:
        - Usa yaw da câmera (model_yaw) + yaw_offset do modelo (sempre aplicado)
        - Amostra altura do terreno um pouco à frente dos pés (corrige declives)
        - Aplica leve inclinação proporcional à velocidade
        - Mantém a sola ~3 cm acima do solo, com base no minY do mesh
        """
        # Offset do modelo (ex.: -90° para OBJs cuja frente é +Z)
        local_yaw_offset = yaw_offset_deg

        # ROTAÇÃO: Usa a mesma convenção da câmera
        # Câmera em camera.py linha 50-52:
        #   front.x = cos(yaw) * cos(pitch)
        #   front.z = sin(yaw) * cos(pitch)
        # Isso significa: yaw=0° aponta para +X, yaw=90° aponta para +Z
        # 
        # Matriz de rotação Y corrigida para essa convenção:
        # Para rotacionar de +X (yaw=0) no sentido anti-horário:
        yaw_radians = np.radians(model_yaw + local_yaw_offset)
        c, s = np.cos(yaw_radians), np.sin(yaw_radians)
        
        # Matriz de rotação Y adaptada à convenção da câmera
        # Quando yaw=0: forward=(1,0,0), quando yaw=90: forward=(0,0,1)
        float_speed = min(smoothed_speed / 30.0, 1.0)
        lean = np.radians(4.0) * float_speed
        cx, sx = np.cos(lean), np.sin(lean)
        
        # Rotação em Y (convenção: +X para yaw=0, gira no sentido anti-horário)
        R_y = np.array([
            [c, 0.0, -s],
            [0.0, 1.0, 0.0],
            [s, 0.0, c]
        ], dtype=np.float32)
        
        # Lean suave ao correr (rotação em X)
        R_x = np.array([
            [1.0, 0.0, 0.0],
            [0.0, cx, -sx],
            [0.0, sx, cx]
        ], dtype=np.float32)
        
        # Combina rotações
        R = R_y @ R_x

        pm_mat = np.identity(4, dtype=np.float32)
        pm_mat[0,0], pm_mat[0,1], pm_mat[0,2] = R[0,0], R[0,1], R[0,2]
        pm_mat[1,0], pm_mat[1,1], pm_mat[1,2] = R[1,0], R[1,1], R[1,2]
        pm_mat[2,0], pm_mat[2,1], pm_mat[2,2] = R[2,0], R[2,1], R[2,2]

        # Vetor forward: mesma convenção da câmera
        # yaw=0° → frente=(1,0,0), yaw=90° → frente=(0,0,1)
        fwd = np.array([np.cos(yaw_radians), 0.0, np.sin(yaw_radians)], dtype=np.float32)
        
        # SEMPRE posiciona o modelo em player_pos (sem offset)
        # A câmera é que recua em terceira pessoa
        FEET_FWD = 0.0
        
        feet_x = player_pos[0] + fwd[0] * FEET_FWD
        feet_z = player_pos[2] + fwd[2] * FEET_FWD
        pm_mat[0,3] = feet_x
        pm_mat[2,3] = feet_z

        # Altura do solo na posição dos pés
        ground_y = terrain.height_at(feet_x, feet_z)

        # Bob suave enquanto anda/corre
        is_moving = smoothed_speed > 0.3
        base_amp = 0.03 if smoothed_speed < 7.0 else 0.06
        bob = (np.sin(elapsed_time * (6.0 if smoothed_speed < 7.0 else 9.0)) * base_amp) if is_moving else 0.0

        # Offset de pulo desacoplado da câmera
        air_offset = player_jump_offset

        # Usa minY do modelo para manter sola acima do solo
        if not hasattr(player_model, 'y_range_cached'):
            verts = player_model.vertices
            minY = float(np.min(verts[:,1]))
            maxY = float(np.max(verts[:,1]))
            player_model.y_range_cached = (minY, maxY)
        minY, _maxY = player_model.y_range_cached
        sole_clearance = 0.03
        cy = cx
        pm_mat[1,3] = ground_y + bob + air_offset - cy * minY + sole_clearance

        return pm_mat
    while not glfw.window_should_close(window):
        frame_count += 1
        
        # Delta time
        current_time = time.time()
        dt = current_time - last_time
        last_time = current_time
        elapsed_time += dt  # animações independentes da hora do jogo
        
        # Atualiza hora do dia (1 minuto real = 1 hora game) — pode ser pausado com F4
        prev_hour = int(game_hour)
        if not time_paused:
            game_hour = (game_hour + dt / 60.0) % 24.0
        
        # Imprime mudança de hora a cada hora do jogo
        if int(game_hour) != last_hour_print:
            last_hour_print = int(game_hour)
            hour_str = f"{int(game_hour):02d}:{int((game_hour % 1) * 60):02d}"
            if 6 <= game_hour < 7:
                print(f"🌅 {hour_str} - Amanhecer")
            elif 11 <= game_hour < 13:
                print(f"☀️  {hour_str} - Meio-dia")
            elif 18 <= game_hour < 19:
                print(f"🌆 {hour_str} - Pôr do sol")
            elif game_hour < 6 or game_hour >= 20:
                print(f"🌙 {hour_str} - Noite")
        
        # Input
        glfw.poll_events()
        # Ajuste fino do yaw offset do modelo: [ diminui, ] aumenta (5°) • R reseta para -90°
        br_left = glfw.get_key(window, glfw.KEY_LEFT_BRACKET)
        br_right = glfw.get_key(window, glfw.KEY_RIGHT_BRACKET)
        key_reset = glfw.get_key(window, glfw.KEY_R)
        if br_left == glfw.PRESS and prev_br_left == glfw.RELEASE and not menu_active:
            yaw_offset_deg -= 5.0
            print(f">> YawOffset = {yaw_offset_deg:.1f}°")
            settings['yaw_offset_deg'] = yaw_offset_deg
            save_settings(settings)
        if br_right == glfw.PRESS and prev_br_right == glfw.RELEASE and not menu_active:
            yaw_offset_deg += 5.0
            print(f">> YawOffset = {yaw_offset_deg:.1f}°")
            settings['yaw_offset_deg'] = yaw_offset_deg
            save_settings(settings)
        if key_reset == glfw.PRESS and not menu_active:
            yaw_offset_deg = -90.0
            print(f">> YawOffset reset: -90.0°")
            settings['yaw_offset_deg'] = yaw_offset_deg
            save_settings(settings)
        prev_br_left, prev_br_right = br_left, br_right
        # Toggle terceira pessoa (V) - edge detect
        v_state = glfw.get_key(window, glfw.KEY_V)
        if v_state == glfw.PRESS and prev_v_key == glfw.RELEASE and not menu_active:
            third_person = not third_person
            print(f">> Modo {'3ª pessoa' if third_person else '1ª pessoa'}")
            # Ajuste automático de orientação do modelo ao alternar modo
            if third_person and auto_third_person_offset:
                # Salva offset da 1ª pessoa e usa 0° para não ficar de lado
                first_person_yaw_offset_stored = yaw_offset_deg
                yaw_offset_deg = 0.0
                settings['yaw_offset_deg'] = yaw_offset_deg
                save_settings(settings)
                print("   > Offset de yaw ajustado automaticamente para 0° (frente do modelo segue câmera)")
            elif (not third_person) and auto_third_person_offset:
                # Restaura valor anterior da 1ª pessoa
                yaw_offset_deg = first_person_yaw_offset_stored
                settings['yaw_offset_deg'] = yaw_offset_deg
                save_settings(settings)
                print(f"   > Offset de yaw restaurado: {yaw_offset_deg:.1f}°")
        prev_v_key = v_state
        # Toggle debug orientação (F6)
        f6_state = glfw.get_key(window, glfw.KEY_F6)
        if f6_state == glfw.PRESS and prev_f6_key == glfw.RELEASE and not menu_active:
            orientation_debug = not orientation_debug
            print(f">> Debug orientação {'ATIVO' if orientation_debug else 'DESLIGADO'}")
        prev_f6_key = f6_state
        if glfw.get_key(window, glfw.KEY_ESCAPE) == glfw.PRESS:
            menu_active = not menu_active
            print(f"\n>> Menu {'ABERTO' if menu_active else 'FECHADO'}")
            menu_dirty = True
            # Alterna captura do mouse
            glfw.set_input_mode(window, glfw.CURSOR, glfw.CURSOR_NORMAL if menu_active else glfw.CURSOR_DISABLED)
            time.sleep(0.25)

        # Navegação de menu (simples) se ativo
        if menu_active:
            # Mouse hover/click navigation
            try:
                win_w, win_h = glfw.get_window_size(window)
                cx, cy = glfw.get_cursor_pos(window)  # y=0 no topo
                # Map para coordenadas da imagem do menu (1024x576)
                W, H = 1024.0, 576.0
                u, v = (cx / max(1.0, win_w)) * W, (cy / max(1.0, win_h)) * H
                # Painel e layout (espelhar o usado em menu_image)
                panel_w, panel_h = 720.0, 420.0
                px = (W - panel_w) * 0.5
                py = (H - panel_h) * 0.5
                oy = py + (80.0 if not waiting_for_key else 100.0)
                # Verifica hover nas opções
                if (px <= u <= px + panel_w) and (py <= v <= py + panel_h) and not waiting_for_key:
                    idx = int((v - oy) // 40.0)
                    if 0 <= idx < len(menu_options):
                        if menu_selection != idx:
                            menu_selection = idx
                            menu_dirty = True
                # Click para selecionar
                left = glfw.get_mouse_button(window, glfw.MOUSE_BUTTON_LEFT) == glfw.PRESS
                if left and not mouse_prev_left and not waiting_for_key:
                    # Se clicar em uma opção válida, simula Enter
                    if (px <= u <= px + panel_w) and (py <= v <= py + panel_h):
                        idx = int((v - oy) // 40.0)
                        if 0 <= idx < len(menu_options):
                            choice = menu_options[idx]
                            print(f"   >> Selecionado: {choice}")
                            if choice == "Continuar":
                                menu_active = False
                                glfw.set_input_mode(window, glfw.CURSOR, glfw.CURSOR_DISABLED)
                            elif choice.startswith("Tela Cheia"):
                                apply_fullscreen(not is_fullscreen)
                                menu_options = build_menu_options(); menu_dirty = True
                            elif choice.startswith("Super Velocidade"):
                                super_speed_active = not super_speed_active
                                particle_trail_enabled = super_speed_active
                                print(f"   > Super Velocidade: {'ON' if super_speed_active else 'OFF'}")
                                menu_options = build_menu_options(); menu_dirty = True
                            elif choice == "Config Controles":
                                waiting_for_key = True
                                remap_index = 0
                                print(f"   > Remap sequência iniciada. Pressione nova tecla para '{remap_order[remap_index]}' (ESC para cancelar)")
                                menu_dirty = True
                            elif choice == "Teleportar":
                                if len(models) > 0 and models[0].instance_count > 0:
                                    target_x = models[0].instances[0, 0, 3]
                                    target_z = models[0].instances[0, 2, 3]
                                    target_y = terrain.height_at(target_x, target_z) + 1.7
                                    camera.position = np.array([target_x - 5, target_y, target_z - 5], dtype=np.float32)
                                    camera.yaw = 45.0
                                    camera.pitch = 0.0
                                    camera.update_vectors()
                                    print(f"      Teleportado via menu.")
                            elif choice == "Toggle ShadowMap":
                                debug_shadow_map = not debug_shadow_map; menu_dirty = True
                                print(f"      ShadowMap Debug: {'ATIVO' if debug_shadow_map else 'DESATIVADO'}")
                            elif choice == "Toggle TerrainShadow":
                                debug_terrain_shadow = not debug_terrain_shadow; menu_dirty = True
                                print(f"      Terrain Shadow Debug: {'ATIVO' if debug_terrain_shadow else 'DESATIVADO'}")
                            elif choice == "Toggle CloudDebug":
                                debug_clouds = not debug_clouds; menu_dirty = True
                                print(f"      Cloud Debug: {'ATIVO' if debug_clouds else 'DESATIVADO'}")
                            elif choice == "Sair":
                                save_settings(settings)
                                break
                            time.sleep(0.18)
                mouse_prev_left = left
            except Exception:
                pass
            # Bloqueia atualização da câmera enquanto no menu (evita movimento indesejado)
            # Também limpa estado de remap se usuário fechar o menu
            if not waiting_for_key:
                # Navegação somente se não estiver aguardando tecla para remap
                if glfw.get_key(window, glfw.KEY_W) == glfw.PRESS or glfw.get_key(window, glfw.KEY_UP) == glfw.PRESS:
                    menu_selection = (menu_selection - 1) % len(menu_options)
                    print(f"   > {menu_options[menu_selection]}")
                    menu_dirty = True
                    time.sleep(0.18)
                elif glfw.get_key(window, glfw.KEY_S) == glfw.PRESS or glfw.get_key(window, glfw.KEY_DOWN) == glfw.PRESS:
                    menu_selection = (menu_selection + 1) % len(menu_options)
                    print(f"   > {menu_options[menu_selection]}")
                    menu_dirty = True
                    time.sleep(0.18)
            # Se estamos aguardando remap, capturamos a próxima tecla pressionada
            if waiting_for_key:
                # Lista de teclas permitidas para remap (letras + espaço + shift + control + arrows)
                allowed_special = [
                    glfw.KEY_SPACE, glfw.KEY_LEFT_SHIFT, glfw.KEY_RIGHT_SHIFT,
                    glfw.KEY_LEFT_CONTROL, glfw.KEY_RIGHT_CONTROL,
                    glfw.KEY_UP, glfw.KEY_DOWN, glfw.KEY_LEFT, glfw.KEY_RIGHT
                ]
                # Constrói lista completa de candidatos (A-Z)
                candidates = allowed_special + [getattr(glfw, f'KEY_{ch}') for ch in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ']
                # Evita captura imediata de teclas mantidas: requer novo PRESS após pequeno delay
                captured = False
                for key_code in candidates:
                    if glfw.get_key(window, key_code) == glfw.PRESS:
                        # Ignora ESC para não quebrar menu
                        if key_code == glfw.KEY_ESCAPE:
                            continue
                        target = remap_order[remap_index]
                        controls[target] = key_code
                        settings['controls'][target] = name_from_key(key_code)
                        save_settings(settings)
                        print(f"     -> {target} agora em {name_from_key(key_code)}")
                        remap_index += 1
                        menu_dirty = True
                        captured = True
                        time.sleep(0.25)  # debounce
                        break
                if captured and remap_index >= len(remap_order):
                    waiting_for_key = False
                    print("   > Remap finalizado")
                    menu_dirty = True
                elif captured:
                    # Próxima ação a ser mapeada
                    next_target = remap_order[remap_index] if remap_index < len(remap_order) else None
                    if next_target:
                        print(f"   > Pressione nova tecla para '{next_target}' (ESC para cancelar)")
                # Cancelar com ESC sem fechar menu totalmente
                if glfw.get_key(window, glfw.KEY_ESCAPE) == glfw.PRESS:
                    waiting_for_key = False
                    remap_index = 0
                    menu_dirty = True
                    print("   > Remap cancelado")
                    time.sleep(0.25)
            if glfw.get_key(window, glfw.KEY_W) == glfw.PRESS or glfw.get_key(window, glfw.KEY_UP) == glfw.PRESS:
                pass  # substituído acima
            elif glfw.get_key(window, glfw.KEY_S) == glfw.PRESS or glfw.get_key(window, glfw.KEY_DOWN) == glfw.PRESS:
                pass  # substituído acima
            # Opções extras de configuração
            # F: toggle fullscreen rapidamente dentro do menu
            if not waiting_for_key and glfw.get_key(window, glfw.KEY_F) == glfw.PRESS:
                apply_fullscreen(not is_fullscreen)
                print(f"   > Fullscreen: {'ON' if is_fullscreen else 'OFF'}")
                menu_options = build_menu_options()
                menu_dirty = True
                time.sleep(0.25)
            # R: remap próxima ação (ciclo forward->back->left->right->jump->sprint)
            if not waiting_for_key and glfw.get_key(window, glfw.KEY_R) == glfw.PRESS:
                # Inicia modo remap de toda a sequência
                waiting_for_key = True
                remap_index = 0
                print(f"   > Remap sequência iniciada. Pressione nova tecla para '{remap_order[remap_index]}' (ESC para cancelar)")
                menu_dirty = True
                time.sleep(0.3)
            elif not waiting_for_key and (glfw.get_key(window, glfw.KEY_ENTER) == glfw.PRESS or glfw.get_key(window, glfw.KEY_SPACE) == glfw.PRESS):
                choice = menu_options[menu_selection]
                print(f"   >> Selecionado: {choice}")
                if choice == "Continuar":
                    menu_active = False
                    glfw.set_input_mode(window, glfw.CURSOR, glfw.CURSOR_DISABLED)
                elif choice.startswith("Tela Cheia"):
                    apply_fullscreen(not is_fullscreen)
                    menu_options = build_menu_options(); menu_dirty = True
                elif choice == "Config Controles":
                    waiting_for_key = True
                    remap_index = 0
                    print(f"   > Remap sequência iniciada. Pressione nova tecla para '{remap_order[remap_index]}' (ESC para cancelar)")
                    menu_dirty = True
                elif choice == "Teleportar":
                    if len(models) > 0 and models[0].instance_count > 0:
                        target_x = models[0].instances[0, 0, 3]
                        target_z = models[0].instances[0, 2, 3]
                        target_y = terrain.height_at(target_x, target_z) + 1.7
                        camera.position = np.array([target_x - 5, target_y, target_z - 5], dtype=np.float32)
                        camera.yaw = 45.0
                        camera.pitch = 0.0
                        camera.update_vectors()
                        print(f"      Teleportado via menu.")
                elif choice == "Toggle ShadowMap":
                    debug_shadow_map = not debug_shadow_map; menu_dirty = True
                    print(f"      ShadowMap Debug: {'ATIVO' if debug_shadow_map else 'DESATIVADO'}")
                elif choice == "Toggle TerrainShadow":
                    debug_terrain_shadow = not debug_terrain_shadow; menu_dirty = True
                    print(f"      Terrain Shadow Debug: {'ATIVO' if debug_terrain_shadow else 'DESATIVADO'}")
                elif choice == "Toggle CloudDebug":
                    debug_clouds = not debug_clouds; menu_dirty = True
                    print(f"      Cloud Debug: {'ATIVO' if debug_clouds else 'DESATIVADO'}")
                elif choice == "Sair":
                    save_settings(settings)
                    break
                time.sleep(0.25)
            # Overlay será desenhado no final do frame sem interromper lógica restante
        
        # Teleport para modelo mais próximo (tecla T)
        if glfw.get_key(window, glfw.KEY_T) == glfw.PRESS:
            if len(models) > 0 and models[0].instance_count > 0:
                # Pega posição do primeiro modelo da primeira instância
                target_x = models[0].instances[0, 0, 3]
                target_z = models[0].instances[0, 2, 3]
                target_y = terrain.height_at(target_x, target_z) + 1.7  # Altura dos olhos
                # Posiciona câmera 5m na frente e olhando para o modelo
                camera.position = np.array([target_x - 5, target_y, target_z - 5], dtype=np.float32)
                camera.yaw = 45.0  # Olhar na direção do modelo
                camera.pitch = 0.0
                camera.update_vectors()
                print(f"\n>> Teleportado para perto do personagem VERMELHO")
                print(f"   Posição personagem: ({target_x:.1f}, {models[0].instances[0, 1, 3]:.1f}, {target_z:.1f})")
                print(f"   Posição câmera: ({camera.position[0]:.1f}, {camera.position[1]:.1f}, {camera.position[2]:.1f})")
                print(f"   Você está a ~5m de distância, olhe ao redor!")
        
        # Toggle shadow map debug (tecla F2)
        if glfw.get_key(window, glfw.KEY_F2) == glfw.PRESS:
            debug_shadow_map = not debug_shadow_map
            print(f"\n>> Shadow Map Debug: {'ATIVADO' if debug_shadow_map else 'DESATIVADO'}")
            time.sleep(0.3)  # Debounce

        # Toggle terreno shadow factor debug (tecla F3)
        if glfw.get_key(window, glfw.KEY_F3) == glfw.PRESS:
            debug_terrain_shadow = not debug_terrain_shadow
            print(f"\n>> Terrain Shadow Debug: {'ATIVADO' if debug_terrain_shadow else 'DESATIVADO'}")
            time.sleep(0.3)

        # Pausar/retomar tempo (tecla F4)
        if glfw.get_key(window, glfw.KEY_F4) == glfw.PRESS:
            time_paused = not time_paused
            print(f"\n>> Tempo do jogo: {'PAUSADO' if time_paused else 'RODANDO'}")
            time.sleep(0.3)
        
        # Toggle cloud debug (tecla F5)
        if glfw.get_key(window, glfw.KEY_F5) == glfw.PRESS:
            debug_clouds = not debug_clouds
            print(f"\n>> Cloud Debug: {'ATIVADO' if debug_clouds else 'DESATIVADO'} (mostra densidade bruta)")
            time.sleep(0.3)
        # Tempo: O avança 1h, P volta 1h (edge detect)
        key_o = glfw.get_key(window, glfw.KEY_O)
        key_p = glfw.get_key(window, glfw.KEY_P)
        if key_o == glfw.PRESS and prev_key_o == glfw.RELEASE:
            game_hour = (game_hour + 1.0) % 24.0
            print(f"\n>> Hora avançada para {int(game_hour):02d}:{int((game_hour % 1)*60):02d}")
        if key_p == glfw.PRESS and prev_key_p == glfw.RELEASE:
            game_hour = (game_hour - 1.0) % 24.0
            print(f"\n>> Hora retrocedida para {int(game_hour):02d}:{int((game_hour % 1)*60):02d}")
        prev_key_o = key_o
        prev_key_p = key_p
        # (Removido: arma / ativação por G)
        
        # Debug info instantâneo (F1)
        if glfw.get_key(window, glfw.KEY_F1) == glfw.PRESS:
            print(f"\n=== DEBUG INFO ===")
            print(f"Hora: {int(game_hour):02d}:{int((game_hour % 1) * 60):02d}")
            print(f"Câmera: ({camera.position[0]:.1f}, {camera.position[1]:.1f}, {camera.position[2]:.1f})")
            print(f"Yaw câmera: {camera.yaw:.1f}°, Yaw modelo: {model_yaw:.1f}°, Offset: {yaw_offset_deg:.1f}°, 3ª pessoa: {third_person}")
            print(f"Direção Sol: {sun_dir}")
            print(f"Cor Céu: {sky_color}")
            print(f"Modelos carregados: {len(models)}")
            for i, model in enumerate(models):
                print(f"  Modelo {i+1}: {model.instance_count} instâncias, {len(model.vertices)} vértices")
                # Mostra posições das 3 primeiras instâncias
                for j in range(min(3, model.instance_count)):
                    x, y, z = model.instances[j, 0, 3], model.instances[j, 1, 3], model.instances[j, 2, 3]
                    print(f"    Inst {j+1}: ({x:.1f}, {y:.1f}, {z:.1f})")
        
        # Atualiza câmera
        # Atualiza câmera somente se menu não está ativo
        if not menu_active:
            effective_speed_multiplier = (super_speed_multiplier if super_speed_active else 1.0) + (0.5 * speed_tier if super_speed_active else 0.0)
            if third_person:
                # TERCEIRA PESSOA:
                # 1. Atualiza física/movimento normalmente
                camera.position = player_pos.copy()
                camera.update(window, dt, terrain.height_at, controls, obstacles=obstacles_2d, speed_multiplier=effective_speed_multiplier)
                # 2. Player_pos é onde o jogador REALMENTE está (para física/colisão)
                player_pos = camera.position.copy()
                
                # 3. Calcula posição VISUAL do modelo (à frente da câmera)
                ang = np.radians(camera.yaw)
                fwd_camera = np.array([np.cos(ang), 0.0, np.sin(ang)], dtype=np.float32)
                
                # Modelo aparece 3.5m à frente da câmera
                distancia_modelo = 3.5
                player_visual_pos = camera.position + fwd_camera * distancia_modelo
                player_visual_pos[1] = terrain.height_at(player_visual_pos[0], player_visual_pos[2]) + 2.0
                
                # 4. Ajusta altura da câmera
                cam_minY = terrain.height_at(camera.position[0], camera.position[2]) + 1.6
                camera.position[1] = max(camera.position[1], cam_minY)
            else:
                # PRIMEIRA PESSOA: posição visual = posição real
                camera.update(window, dt, terrain.height_at, controls, obstacles=obstacles_2d, speed_multiplier=effective_speed_multiplier)
                player_pos = camera.position.copy()
                player_visual_pos = player_pos.copy()

            # Alinha SEMPRE o yaw do modelo APÓS atualizar a câmera
            model_yaw = float(camera.yaw)
            # Não força mais offset=0 todo frame; apenas depende do toggle automático.
            if orientation_debug and (elapsed_time - last_orient_debug_time) > 0.25:
                last_orient_debug_time = elapsed_time
                cam_yaw = float(camera.yaw)
                local_off = 0.0 if third_person else yaw_offset_deg
                diff = ((model_yaw + local_off) - cam_yaw + 180.0) % 360.0 - 180.0
                warn = " !DESVIO!" if abs(diff) > 2.0 else ""
                print(f"[ORI] cam={cam_yaw:.1f}°, model={model_yaw:.1f}°, off={local_off:.1f}°, diff={diff:.2f}°{warn}")
            # LMB/RMB: teia/swing ou projétil
            mbtn = glfw.get_mouse_button(window, glfw.MOUSE_BUTTON_LEFT)
            rmbtn = glfw.get_mouse_button(window, glfw.MOUSE_BUTTON_RIGHT)
            if mbtn == glfw.PRESS and prev_lmb == glfw.RELEASE and not web_swinging:
                # Dispara teia NA DIREÇÃO DO OLHAR (usa front da câmera diretamente)
                last_web_time = elapsed_time
                # Usa o vetor front da câmera (já está na direção correta!)
                dir3 = camera.front.copy()
                dir3 = dir3 / (np.linalg.norm(dir3) + 1e-6)
                muzzle = player_pos + np.array([dir3[0]*0.6, 1.45, dir3[2]*0.6], dtype=np.float32)
                # Raycast até terreno
                anchor_hit = raycast_terrain(muzzle, dir3, max_dist=55.0, step=0.5)
                # Eleva levemente o ponto de ancoragem para permitir swing num mundo sem prédios
                web_anchor = np.array([anchor_hit[0], max(anchor_hit[1]+10.0, player_pos[1]+8.0), anchor_hit[2]], dtype=np.float32)
                web_rope_len = float(np.linalg.norm(web_anchor - muzzle))
                web_rope_len = np.clip(web_rope_len, 8.0, 28.0)
                web_active = True
                web_fade = 1.0
                web_shot_time = elapsed_time
                web_hold = True
                # Inicializa velocidade do swing
                web_vel = np.array([dir3[0], 0.0, dir3[2]], dtype=np.float32) * 8.0
                web_swinging = True
            elif mbtn == glfw.RELEASE and prev_lmb == glfw.PRESS:
                # Solta teia: inicia fade rápido e mantém inércia
                web_hold = False
                web_swinging = False
                web_shot_time = elapsed_time
                # transfere parte da vel de swing para câmera no eixo Y
                camera.velocity_y = float(web_vel[1])
            prev_lmb = mbtn
            # Disparo de projétil de teia (RMB, sem swing)
            if rmbtn == glfw.PRESS and prev_rmb == glfw.RELEASE:
                # Dispara projétil de teia NA DIREÇÃO DO OLHAR
                dir3 = camera.front.copy()
                dir3 = dir3 / (np.linalg.norm(dir3) + 1e-6)
                muzzle = player_pos + np.array([dir3[0]*0.6, 1.45, dir3[2]*0.6], dtype=np.float32)
                speed = 75.0
                proj = {
                    'pos': muzzle.copy(),
                    'vel': dir3 * speed,
                    'life': 0.0
                }
                if len(web_projectiles) < MAX_WEB_PROJ:
                    web_projectiles.append(proj)
                
                # Partículas de LANÇAMENTO DA TEIA: poucas partículas brancas rápidas
                for _ in range(5):
                    spread = 0.08
                    jx = muzzle[0] + np.random.uniform(-spread, spread)
                    jy = muzzle[1] + np.random.uniform(-spread, spread)
                    jz = muzzle[2] + np.random.uniform(-spread, spread)
                    # Velocidade ALTA na direção do disparo (seguindo a teia)
                    speed_mult = np.random.uniform(25.0, 40.0)
                    vx = dir3[0] * speed_mult + np.random.uniform(-1.0, 1.0)
                    vy = dir3[1] * speed_mult + np.random.uniform(-0.5, 0.5)
                    vz = dir3[2] * speed_mult + np.random.uniform(-1.0, 1.0)
                    # Branco puro (teia)
                    white = np.random.uniform(0.94, 1.0)
                    spawn_particle(jx, jy, jz, vx, vy, vz,
                                 size_override=np.random.uniform(0.4, 0.9),  # Partículas pequenas de teia
                                 color=(white, white, white, np.random.uniform(0.7, 0.95)))
                
                # Suprime partículas "Flash" temporariamente para não poluir visual da teia
                web_fx_suppress_until = elapsed_time + 0.6
            prev_rmb = rmbtn

    # SWING physics (fora da câmera.update) quando ativo
        if not menu_active and web_swinging and web_active and web_hold:
            # Desliga gravidade da câmera enquanto controlamos via web
            old_g = camera.gravity
            camera.gravity = 0.0
            # Integra um passo simples de pêndulo
            g = 20.0
            # Aplica gravidade na nossa vel "web_vel"
            web_vel[1] -= g * dt
            # Controles de swing: W/S ajustam o comprimento; A/D empurram lateralmente
            if glfw.get_key(window, controls.get('forward', glfw.KEY_W)) == glfw.PRESS:
                web_rope_len = max(6.0, web_rope_len - 8.0 * dt)
                # pequeno impulso tangencial na direção do movimento
                to_anchor = web_anchor - player_pos
                n = to_anchor / (np.linalg.norm(to_anchor)+1e-6)
                tang = web_vel - np.dot(web_vel, n) * n
                if np.linalg.norm(tang) > 1e-6:
                    tang = tang / np.linalg.norm(tang)
                    web_vel += tang * 12.0 * dt
            if glfw.get_key(window, controls.get('back', glfw.KEY_S)) == glfw.PRESS:
                web_rope_len = min(34.0, web_rope_len + 8.0 * dt)
            if glfw.get_key(window, controls.get('left', glfw.KEY_A)) == glfw.PRESS or glfw.get_key(window, glfw.KEY_Q) == glfw.PRESS:
                # força perpendicular
                to_anchor = web_anchor - player_pos
                n = to_anchor / (np.linalg.norm(to_anchor)+1e-6)
                side = np.cross(n, np.array([0.0,1.0,0.0], dtype=np.float32))
                side = side / (np.linalg.norm(side)+1e-6)
                web_vel += side * 10.0 * dt
            if glfw.get_key(window, controls.get('right', glfw.KEY_D)) == glfw.PRESS or glfw.get_key(window, glfw.KEY_E) == glfw.PRESS:
                to_anchor = web_anchor - player_pos
                n = to_anchor / (np.linalg.norm(to_anchor)+1e-6)
                side = np.cross(np.array([0.0,1.0,0.0], dtype=np.float32), n)
                side = side / (np.linalg.norm(side)+1e-6)
                web_vel += side * 10.0 * dt
            # Move posição pela vel
            player_pos = player_pos + web_vel * dt
            # Enforce corda
            to_anchor = web_anchor - player_pos
            dist = np.linalg.norm(to_anchor) + 1e-6
            n = to_anchor / dist
            if dist > web_rope_len:
                # move para a circunferência
                player_pos = web_anchor - n * web_rope_len
                # remove componente radial da velocidade (mantém tangencial)
                radial = np.dot(web_vel, n)
                web_vel = web_vel - radial * n
            # Arrasto leve
            web_vel *= 0.995
            # Colisão com o chão
            gy = terrain.height_at(player_pos[0], player_pos[2]) + 2.0
            if player_pos[1] < gy:
                player_pos[1] = gy
                web_vel[1] = max(0.0, web_vel[1]*-0.2)
            # Atualiza câmera para seguir player_pos
            camera.position = player_pos.copy()
            # Restaura gravidade padrão
            camera.gravity = old_g

        # Atualiza projéteis de teia
        if not menu_active and len(web_projectiles) > 0:
            to_remove = []
            for i, pr in enumerate(web_projectiles):
                pr['life'] += dt
                # Ajusta trajetória para aspecto de fio acelerado que mantém direção
                # Menos gravidade e um pequeno "drag" para alongar percurso
                pr['vel'][1] -= 3.0 * dt
                pr['vel'] *= (1.0 - 0.01)
                pr['pos'] += pr['vel'] * dt
                # colisão com terreno
                gy = terrain.height_at(pr['pos'][0], pr['pos'][2]) + 0.05
                if pr['pos'][1] <= gy:
                    # IMPACTO DA TEIA: mancha branca espalhada no chão (poucas partículas)
                    for _ in range(12):
                        j = np.random.uniform(-0.18, 0.18, size=3)
                        # Partículas de teia: branco puro, semi-transparente, dispersão circular
                        white = np.random.uniform(0.92, 1.0)
                        spawn_particle(pr['pos'][0]+j[0], gy+0.01, pr['pos'][2]+j[2], 
                                     np.random.uniform(-0.4, 0.4), np.random.uniform(0.08, 0.3), np.random.uniform(-0.4, 0.4),
                                     size_override=np.random.uniform(0.5, 1.0),  # Pequenas manchas de teia
                                     color=(white, white, white, np.random.uniform(0.7, 0.95)))
                    to_remove.append(i)
                    continue
                if pr['life'] > 1.4:
                    to_remove.append(i)
            if to_remove:
                for idx in reversed(to_remove):
                    web_projectiles.pop(idx)

        # Atualiza player_jump_offset baseado no estado da câmera após update
        if camera.is_jumping:
            player_jump_offset = max(0.0, player_jump_offset + camera.velocity_y * dt)
        else:
            # Diminui rapidamente para zero quando no chão
            player_jump_offset = max(0.0, player_jump_offset - 10.0 * dt)
        # Atualiza velocidade suavizada da câmera (magnitude m/s)
        cam_delta = player_pos - last_player_pos
        inst_speed = float(np.linalg.norm(cam_delta) / max(dt, 1e-6))
        smoothed_speed = 0.85 * smoothed_speed + 0.15 * inst_speed
        last_player_pos = player_pos.copy()

        # Atualiza tiers de super velocidade (carrega quando mantém alta velocidade)
        if super_speed_active and smoothed_speed > TIER_SPEED_THRESHOLD:
            tier_charge_time += dt
            while tier_charge_time >= TIER_CHARGE_SECONDS and speed_tier < 5:
                tier_charge_time -= TIER_CHARGE_SECONDS
                speed_tier += 1
                print(f">> Nível Super Velocidade {speed_tier}")
        else:
            # Decaimento suave quando reduz velocidade ou desativa
            tier_charge_time = 0.0
            if speed_tier > 0 and (not super_speed_active or smoothed_speed < 1.0):
                speed_tier = max(0, speed_tier - 1)
        # Corpo gira acompanhando a câmera imediatamente (1ª e 3ª pessoa seguem o mouse)
        # Usamos diretamente o yaw da câmera para manter as costas sempre alinhadas ao centro do enquadramento
        # Força alinhamento imediato do corpo à câmera (redundância segura)
        desired_yaw = float(camera.yaw)
        player_body_yaw = desired_yaw
        model_yaw = desired_yaw
        # Pequeno auto-diagnóstico: se em 3ª pessoa e offset deixa modelo lateral (>60° de diferença), corrige para 0°
        if third_person and auto_third_person_offset:
            # Vetor forward da câmera (XZ)
            cam_fwd = np.array([camera.front[0], 0.0, camera.front[2]], dtype=np.float32)
            if np.linalg.norm(cam_fwd) > 1e-6:
                cam_fwd /= np.linalg.norm(cam_fwd)
                # Aplica offset atual ao forward para estimar frente do modelo
                ang = np.radians(yaw_offset_deg)
                c,s = np.cos(ang), np.sin(ang)
                # Rotação Y simples
                model_fwd = np.array([c*cam_fwd[0] + s*cam_fwd[2], 0.0, -s*cam_fwd[0] + c*cam_fwd[2]], dtype=np.float32)
                # Ângulo entre vetores
                dot = np.clip(np.dot(cam_fwd, model_fwd), -1.0, 1.0)
                diff_deg = np.degrees(np.arccos(dot))
                if diff_deg > 65.0:  # modelo claramente de lado
                    yaw_offset_deg = 0.0
                    settings['yaw_offset_deg'] = yaw_offset_deg
                    save_settings(settings)
                    print(f"   > Auto-correção yaw_offset -> 0° (diferença {diff_deg:.1f}°)")
        # Determina estado de animação
        if camera.is_jumping:
            player_state = 3
        else:
            speed2d = inst_speed
            if speed2d < 0.2:
                player_state = 0
            elif speed2d < 7.0:
                player_state = 1
            else:
                player_state = 2
        
        # Calcula direção do sol e cor do céu
        sun_dir = compute_sun_direction(game_hour)
        sky_color = compute_sky_color(game_hour)
        
        # Debug: print direção do sol a cada hora
        if int(game_hour) != last_hour_print:
            print(f"   Sol direção: X={sun_dir[0]:.2f}, Y={sun_dir[1]:.2f}, Z={sun_dir[2]:.2f}")
        
        # Cor da luz do sol e intensidade ambiente variam com a hora do dia
        if 6 <= game_hour < 8:  # Amanhecer - luz alaranjada
            sun_light_color = np.array([1.0, 0.8, 0.6], dtype=np.float32)
            ambient_strength = 0.22  # Menos ambiente para destacar sombras
        elif 8 <= game_hour < 17:  # Dia - luz branca/amarelada forte
            sun_light_color = np.array([1.0, 1.0, 0.95], dtype=np.float32)
            ambient_strength = 0.10  # Um pouco mais de luz ambiente para evitar terreno escuro
        elif 17 <= game_hour < 19:  # Por do sol - luz alaranjada/avermelhada
            sun_light_color = np.array([1.0, 0.7, 0.5], dtype=np.float32)
            ambient_strength = 0.25  # Moderado
        else:  # Noite - luz azulada fraca da lua
            sun_light_color = np.array([0.4, 0.4, 0.6], dtype=np.float32)
            ambient_strength = 0.4  # Ainda alto à noite
        
        # Atualiza viewport dinâmico (corrige fullscreen azul)
        fb_w, fb_h = glfw.get_framebuffer_size(window)
        if fb_w <= 0: fb_w = WINDOW_WIDTH
        if fb_h <= 0: fb_h = WINDOW_HEIGHT
        # Matrizes de projeção e view com aspecto real do framebuffer
        # FOV dinâmico aumenta com velocidade e tiers (efeito de túnel)
        dynamic_fov = 60.0 + min(smoothed_speed * 0.4, 10.0) + speed_tier * 3.0
        proj = perspective(dynamic_fov, fb_w / fb_h, 0.5, 500.0)
        view = camera.get_view_matrix()
        # Shadow frustum centralizado na câmera (XZ) para sombras visíveis no chão
        light_space = create_light_space_matrix(
            sun_dir,
            camera.position,
            ortho_size=180.0,
            near_plane=0.0,
            far_plane=260.0,
            shadow_size=shadow_size,
        )
        
        # ===== SHADOW PASS =====
        glViewport(0, 0, shadow_size, shadow_size)
        glBindFramebuffer(GL_FRAMEBUFFER, shadow_fbo)
        glClearDepth(1.0)  # Depth buffer começa em 1.0 (longe)
        glClear(GL_DEPTH_BUFFER_BIT)

    # 1) Renderiza o TERRENO no shadow map (sem polygon offset para manter precisão)
        glUseProgram(shadow_prog)
        glUniformMatrix4fv(glGetUniformLocation(shadow_prog, 'uLightSpace'), 1, GL_FALSE, light_space)
        glUniformMatrix4fv(glGetUniformLocation(shadow_prog, 'uModel'), 1, GL_FALSE, np.identity(4, dtype=np.float32))
        terrain.draw()

    # 2) Renderiza MODELOS com pequeno polygon offset negativo para garantir oclusão sobre o terreno
        glUseProgram(shadow_instanced_prog)
        glUniformMatrix4fv(glGetUniformLocation(shadow_instanced_prog, 'uLightSpace'), 1, GL_FALSE, light_space)
        glEnable(GL_POLYGON_OFFSET_FILL)
        glPolygonOffset(-1.0, -1.0)
        
        # Debug: verificar se modelos têm dados
        if len(models) == 0:
            print("⚠ AVISO: Nenhum modelo carregado para shadow pass!")
        
        # Verifica erros OpenGL antes do draw
        err = glGetError()
        if err != GL_NO_ERROR:
            print(f"⚠ Erro OpenGL antes shadow draw: {err}")
        
        for i, model in enumerate(models):
            if hasattr(model, 'instance_count') and model.instance_count > 0:
                # Debug primeira vez
                if not shadow_debug_printed and i == 0:
                    print(f"\n🔍 Shadow Pass Debug (Frame {frame_count}):")
                    print(f"  - Modelo {i+1}: {model.instance_count} instâncias, {len(model.vertices)} vértices")
                    print(f"  - VAO: {model.vao}, Program: {shadow_instanced_prog}")
                    print(f"  - Light Space Matrix (flattened 16 valores):")
                    print(f"    {light_space[:8]}")
                    print(f"    {light_space[8:]}")
                    shadow_debug_printed = True
                
                model.draw()
                
                # Verifica erros após draw
                err = glGetError()
                if err != GL_NO_ERROR:
                    print(f"⚠ Erro OpenGL após shadow draw modelo {i+1}: {err}")
            else:
                print(f"⚠ Modelo sem instâncias: {model}")
        glDisable(GL_POLYGON_OFFSET_FILL)

        # Player model (shadow pass) - posicionado ligeiramente acima do terreno para não clipar
        if player_model is not None:
            glUseProgram(shadow_instanced_prog)
            glUniformMatrix4fv(glGetUniformLocation(shadow_instanced_prog, 'uLightSpace'), 1, GL_FALSE, light_space)
            # Usa função unificada de construção da matriz
            pm_mat = build_player_matrix(player_pos, model_yaw, yaw_offset_deg, third_person,
                                         smoothed_speed, elapsed_time, player_jump_offset, terrain, player_model)
            player_model.update_instance_transforms(np.array([pm_mat], dtype=np.float32))
            player_model.draw()

        glBindFramebuffer(GL_FRAMEBUFFER, 0)

        # ===== SCENE PASS =====
        glViewport(0, 0, fb_w, fb_h)
        glClearColor(sky_color[0], sky_color[1], sky_color[2], 1.0)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

        # Renderiza céu com nuvens
        glDepthMask(GL_FALSE)
        glUseProgram(sky_prog)
        # Inversa da projeção já calculada (usa 'proj')
        inv_proj = np.linalg.inv(proj)
        glUniformMatrix4fv(glGetUniformLocation(sky_prog, 'uInvProj'), 1, GL_FALSE, inv_proj)
        # Inversa da rotação da view (mat3) para world-space anchoring das nuvens
        view_rot = view[:3,:3]
        inv_view_rot = np.linalg.inv(view_rot)
        glUniformMatrix3fv(glGetUniformLocation(sky_prog, 'uInvViewRot'), 1, GL_FALSE, inv_view_rot)
        glUniform3fv(glGetUniformLocation(sky_prog, 'uSkyColor'), 1, sky_color)
        # Uniforms de nuvem
        loc = glGetUniformLocation(sky_prog, 'uTime')
        if loc != -1:
            glUniform1f(loc, elapsed_time)
        loc = glGetUniformLocation(sky_prog, 'uCloudCoverage')
        if loc != -1:
            glUniform1f(loc, 0.5)
        loc = glGetUniformLocation(sky_prog, 'uCloudSpeed')
        if loc != -1:
            glUniform1f(loc, 0.02)
        loc = glGetUniformLocation(sky_prog, 'uCloudOpacity')
        if loc != -1:
            glUniform1f(loc, 0.75)  # aumentar opacidade base
        loc = glGetUniformLocation(sky_prog, 'uCloudSoftness')
        if loc != -1:
            glUniform1f(loc, 0.22)
        loc = glGetUniformLocation(sky_prog, 'uCloudDebug')
        if loc != -1:
            glUniform1i(loc, GL_TRUE if debug_clouds else GL_FALSE)
        # Fullscreen triangle draw (bind any VAO to satisfy core profile requirements)
        glBindVertexArray(sky_vao)
        glDrawArrays(GL_TRIANGLES, 0, 3)
        glBindVertexArray(0)
        glDepthMask(GL_TRUE)

        # Renderiza SOL VISUAL
        # Só renderiza se o sol está acima do horizonte
        if sun_dir[1] > 0.05:  # Y > 0 = acima do horizonte
            glDisable(GL_DEPTH_TEST)  # Sol sempre visível
            glUseProgram(sun_prog)

            # Posição do sol no céu (muito distante, seguindo a direção da luz)
            sun_distance = 800.0  # Bem mais longe
            sun_position = camera.position + sun_dir * sun_distance

            # Matriz de transformação do sol com escala pequena
            sun_scale = 12.0  # Tamanho visual do sol mais realista
            sun_model = np.identity(4, dtype=np.float32)
            sun_model[0, 0] = sun_scale
            sun_model[1, 1] = sun_scale
            sun_model[2, 2] = sun_scale
            sun_model[:3, 3] = sun_position

            # TRANSPOR matriz (row-major -> column-major)
            glUniformMatrix4fv(glGetUniformLocation(sun_prog, 'uModel'), 1, GL_FALSE, sun_model.T)
            glUniformMatrix4fv(glGetUniformLocation(sun_prog, 'uView'), 1, GL_FALSE, view)
            glUniformMatrix4fv(glGetUniformLocation(sun_prog, 'uProj'), 1, GL_FALSE, proj)

            # Cor do sol baseada na hora
            if 6 <= game_hour < 8:  # Amanhecer
                sun_color = np.array([1.0, 0.7, 0.4], dtype=np.float32)
            elif 8 <= game_hour < 17:  # Dia
                sun_color = np.array([1.0, 1.0, 0.9], dtype=np.float32)
            elif 17 <= game_hour < 19:  # Pôr do sol
                sun_color = np.array([1.0, 0.5, 0.2], dtype=np.float32)
            else:  # Noite (lua?)
                sun_color = np.array([0.8, 0.8, 1.0], dtype=np.float32)

            glUniform3fv(glGetUniformLocation(sun_prog, 'uSunColor'), 1, sun_color)

            # Desabilita face culling para o sol ser visível de todos os ângulos
            glDisable(GL_CULL_FACE)
            glBindVertexArray(sun_vao)
            glDrawArrays(GL_TRIANGLES, 0, sun_count)
            glBindVertexArray(0)
            glEnable(GL_CULL_FACE)

            glEnable(GL_DEPTH_TEST)

        # Renderiza LUA VISUAL (lado oposto ao sol, apenas à noite)
        # Lua visível quando sol está abaixo do horizonte
        if sun_dir[1] < -0.05:  # Y < 0 = sol abaixo do horizonte = noite
            glDisable(GL_DEPTH_TEST)
            glUseProgram(sun_prog)  # Usa mesmo shader do sol

            # Posição da lua: oposta ao sol
            moon_dir = -sun_dir  # Direção oposta
            moon_distance = 800.0
            moon_position = camera.position + moon_dir * moon_distance

            # Matriz de transformação da lua (menor que o sol)
            moon_scale = 18.0  # Lua um pouco menor que o sol
            moon_model = np.identity(4, dtype=np.float32)
            moon_model[0, 0] = moon_scale
            moon_model[1, 1] = moon_scale
            moon_model[2, 2] = moon_scale
            moon_model[:3, 3] = moon_position

            # TRANSPOR matriz (row-major -> column-major)
            glUniformMatrix4fv(glGetUniformLocation(sun_prog, 'uModel'), 1, GL_FALSE, moon_model.T)
            glUniformMatrix4fv(glGetUniformLocation(sun_prog, 'uView'), 1, GL_FALSE, view)
            glUniformMatrix4fv(glGetUniformLocation(sun_prog, 'uProj'), 1, GL_FALSE, proj)

            # Cor da lua: branco prateado/azulado
            moon_color = np.array([0.9, 0.9, 1.0], dtype=np.float32)
            glUniform3fv(glGetUniformLocation(sun_prog, 'uSunColor'), 1, moon_color)

            glDisable(GL_CULL_FACE)
            glBindVertexArray(moon_vao)
            glDrawArrays(GL_TRIANGLES, 0, moon_count)
            glBindVertexArray(0)
            glEnable(GL_CULL_FACE)

            glEnable(GL_DEPTH_TEST)

        # Renderiza ESTRELAS (apenas à noite)
        # Calcula brilho das estrelas baseado na hora
        if game_hour < 6 or game_hour > 18:
            # Totalmente visíveis à noite
            star_brightness = 1.0
        elif 6 <= game_hour < 8:
            # Desaparecem ao amanhecer
            star_brightness = 1.0 - (game_hour - 6.0) / 2.0
        elif 17 <= game_hour <= 18:
            # Aparecem ao anoitecer
            star_brightness = (game_hour - 17.0) / 1.0
        else:
            # Invisíveis durante o dia
            star_brightness = 0.0

        if star_brightness > 0.01:
            glDisable(GL_DEPTH_TEST)  # Estrelas sempre atrás de tudo
            glEnable(GL_BLEND)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            glEnable(GL_PROGRAM_POINT_SIZE)  # Permite tamanhos variados

            glUseProgram(stars_prog)
            glUniformMatrix4fv(glGetUniformLocation(stars_prog, 'uView'), 1, GL_FALSE, view)
            glUniformMatrix4fv(glGetUniformLocation(stars_prog, 'uProj'), 1, GL_FALSE, proj)
            glUniform1f(glGetUniformLocation(stars_prog, 'uBrightness'), star_brightness)

            glBindVertexArray(stars_vao)
            glDrawArrays(GL_POINTS, 0, stars_count)
            glBindVertexArray(0)

            glDisable(GL_PROGRAM_POINT_SIZE)
            glDisable(GL_BLEND)
            glEnable(GL_DEPTH_TEST)

        # Renderiza terreno
        glUseProgram(terrain_prog)
        glUniformMatrix4fv(glGetUniformLocation(terrain_prog, 'uModel'), 1, GL_FALSE, np.identity(4, dtype=np.float32))
        glUniformMatrix4fv(glGetUniformLocation(terrain_prog, 'uView'), 1, GL_FALSE, view)
        glUniformMatrix4fv(glGetUniformLocation(terrain_prog, 'uProj'), 1, GL_FALSE, proj)
        glUniformMatrix4fv(glGetUniformLocation(terrain_prog, 'uLightSpace'), 1, GL_FALSE, light_space)
        glUniform3fv(glGetUniformLocation(terrain_prog, 'uLightDir'), 1, sun_dir)
        glUniform3fv(glGetUniformLocation(terrain_prog, 'uLightColor'), 1, sun_light_color)
        glUniform1f(glGetUniformLocation(terrain_prog, 'uAmbientStrength'), ambient_strength)
        glUniform3fv(glGetUniformLocation(terrain_prog, 'uCameraPos'), 1, camera.position)
        glUniform3fv(glGetUniformLocation(terrain_prog, 'uFogColor'), 1, sky_color * 0.8)
        glUniform1f(glGetUniformLocation(terrain_prog, 'uFogDensity'), fog_density)
        glUniform1i(glGetUniformLocation(terrain_prog, 'uShadowDebug'), GL_TRUE if debug_terrain_shadow else GL_FALSE)

        # Bind textura do terreno
        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D, terrain_tex)
        glUniform1i(glGetUniformLocation(terrain_prog, 'uTexture'), 0)

        # Bind shadow map
        glActiveTexture(GL_TEXTURE1)
        glBindTexture(GL_TEXTURE_2D, shadow_tex)
        glUniform1i(glGetUniformLocation(terrain_prog, 'uShadowMap'), 1)

        terrain.draw()

    # Renderiza modelos NPC
        glUseProgram(model_prog)
        glUniformMatrix4fv(glGetUniformLocation(model_prog, 'uView'), 1, GL_FALSE, view)
        glUniformMatrix4fv(glGetUniformLocation(model_prog, 'uProj'), 1, GL_FALSE, proj)
        glUniformMatrix4fv(glGetUniformLocation(model_prog, 'uLightSpace'), 1, GL_FALSE, light_space)
        glUniform3fv(glGetUniformLocation(model_prog, 'uLightDir'), 1, sun_dir)
        glUniform3fv(glGetUniformLocation(model_prog, 'uLightColor'), 1, sun_light_color)
        glUniform1f(glGetUniformLocation(model_prog, 'uAmbientStrength'), ambient_strength)
        glUniform3fv(glGetUniformLocation(model_prog, 'uCameraPos'), 1, camera.position)
        glUniform3fv(glGetUniformLocation(model_prog, 'uFogColor'), 1, sky_color * 0.8)
        glUniform1f(glGetUniformLocation(model_prog, 'uFogDensity'), fog_density)

    # Bind shadow map
        glActiveTexture(GL_TEXTURE1)
        glBindTexture(GL_TEXTURE_2D, shadow_tex)
        glUniform1i(glGetUniformLocation(model_prog, 'uShadowMap'), 1)

        # Preparar uniforms comuns
        kd_loc = glGetUniformLocation(model_prog, 'uKdColor')
        use_tex_loc = glGetUniformLocation(model_prog, 'uUseTexture')
        albedo_loc = glGetUniformLocation(model_prog, 'uAlbedo')
        glUniform1i(albedo_loc, 0)  # textura difusa na unidade 0

        # Ajusta posições dos modelos para seguir o terreno (a cada frame para evitar flutuação)
        for model in models:
            # Atualiza altura das instâncias conforme terreno e levanta levemente para footprint de sombra
            for i_inst in range(model.instance_count):
                x = model.instances[i_inst, 0, 3]
                z = model.instances[i_inst, 2, 3]
                ground_y = terrain.height_at(x, z)
                model.instances[i_inst, 1, 3] = ground_y  # sem elevação para garantir oclusão real no shadow map
            model.update_instance_transforms(model.instances)

            # Bind textura difusa
            glActiveTexture(GL_TEXTURE0)
            glBindTexture(GL_TEXTURE_2D, model.albedo_tex)
            glUniform1i(use_tex_loc, GL_TRUE if model.texture_path else GL_FALSE)
            glUniform3fv(kd_loc, 1, model.kd_color)
            # NPCs não usam recorte de câmera nem anim procedural específica
            glUniform1i(glGetUniformLocation(model_prog, 'uIsPlayer'), GL_FALSE)
            loc = glGetUniformLocation(model_prog, 'uPlayerSpeed')
            if loc != -1:
                glUniform1f(loc, 0.0)
            loc = glGetUniformLocation(model_prog, 'uTime')
            if loc != -1:
                glUniform1f(loc, elapsed_time)
            loc = glGetUniformLocation(model_prog, 'uIsJumping')
            if loc != -1:
                glUniform1f(loc, 0.0)
            model.draw()

        # Partículas de super velocidade (placeholder)
        if particles_prog is not None:
            # Emissão Flash (super velocidade)
            if super_speed_active and smoothed_speed > 0.6 and elapsed_time >= web_fx_suppress_until:
                # Emissão com taxa e quantidade proporcionais à velocidade
                float_speed = min(smoothed_speed / 15.0, 2.0)
                dynamic_interval = emit_interval / max(1.5, (float_speed * 2.0))
                if (elapsed_time - last_emit_time) >= dynamic_interval:
                    last_emit_time = elapsed_time
                    # Spawn das COSTAS do personagem (usa CAMERA.YAW diretamente)
                    ang = np.radians(camera.yaw)
                    fwd = np.array([np.cos(ang), 0.0, np.sin(ang)], dtype=np.float32)
                    
                    # Usa player_visual_pos (onde o modelo está renderizado)
                    # Partículas das COSTAS (altura das costas do modelo = chão + 1.0m)
                    spawn_x = player_visual_pos[0] - fwd[0] * 0.35
                    spawn_z = player_visual_pos[2] - fwd[2] * 0.35
                    spawn_y = terrain.height_at(spawn_x, spawn_z) + 1.0  # 1m acima do chão = costas
                    
                    # FLASH ELÉTRICO: Rastros de RAIOS contínuos (poucas partículas GRANDES e rápidas)
                    jitter = 0.08  # Spawn concentrado
                    count = int(2 + 3 * float_speed)  # POUCAS partículas (2-5)
                    sv_base = max(18.0, smoothed_speed * 1.5) * (super_speed_multiplier)
                    
                    for _ in range(count):
                        jx = spawn_x + np.random.uniform(-jitter, jitter)
                        jz = spawn_z + np.random.uniform(-jitter, jitter)
                        jy = spawn_y + np.random.uniform(-0.12, 0.12)
                        
                        # Rastro elétrico LONGO e rápido (quase sem variação lateral)
                        sv = sv_base * np.random.uniform(1.2, 2.0)
                        vx = -fwd[0] * sv + np.random.uniform(-1.0, 1.0)  # Pouca variação lateral
                        vy = np.random.uniform(-0.3, 0.8)  # Pouca variação vertical
                        vz = -fwd[2] * sv + np.random.uniform(-1.0, 1.0)
                        
                        # Amarelo elétrico puro e BRILHANTE
                        r = np.random.uniform(0.98, 1.0)
                        g = np.random.uniform(0.92, 1.0)
                        b = np.random.uniform(0.05, 0.20)
                        
                        # Partículas MAIORES para criar rastros alongados (linhas de raio)
                        spawn_particle(jx, jy, jz, vx, vy, vz, 
                                     size_override=np.random.uniform(3.5, 6.0),  # MAIOR para criar linhas!
                                     color=(r, g, b, np.random.uniform(0.7, 1.0)))
            # Atualiza partículas sempre (para projéteis também usaremos draw separado)
            update_particles(dt)
    # Renderiza corpo do player com recorte próximo à câmera (ver pés ao olhar para baixo)
        if player_model is not None:
            # Usa player_visual_pos para renderizar (diferente da posição lógica em 3ª pessoa)
            pm_mat = build_player_matrix(player_visual_pos, model_yaw, yaw_offset_deg, third_person,
                                         smoothed_speed, elapsed_time, player_jump_offset, terrain, player_model)
            player_model.update_instance_transforms(np.array([pm_mat], dtype=np.float32))

            # Usa os mesmos uniforms já setados
            glActiveTexture(GL_TEXTURE0)
            glBindTexture(GL_TEXTURE_2D, player_model.albedo_tex)
            glUniform1i(use_tex_loc, GL_TRUE if player_model.texture_path else GL_FALSE)
            glUniform3fv(kd_loc, 1, player_model.kd_color)
            # Define recorte e animação procedural (desliga recorte em 3ª pessoa)
            glUniform1i(glGetUniformLocation(model_prog, 'uIsPlayer'), GL_FALSE if third_person else GL_TRUE)
            if not third_person:
                glUniform1f(glGetUniformLocation(model_prog, 'uClipInnerRadius'), 0.55)
                glUniform1f(glGetUniformLocation(model_prog, 'uClipY'), -0.10)
            # Calcula range real Y do modelo (apenas uma vez seria melhor; aqui simplificado)
            if not hasattr(player_model, 'y_range_cached'):
                verts = player_model.vertices
                minY = float(np.min(verts[:,1]))
                maxY = float(np.max(verts[:,1]))
                player_model.y_range_cached = (minY, maxY)
            minY, maxY = player_model.y_range_cached
            loc = glGetUniformLocation(model_prog, 'uPlayerYRange')
            if loc != -1:
                glUniform2f(loc, minY, maxY)
            loc = glGetUniformLocation(model_prog, 'uPlayerSpeed')
            if loc != -1:
                glUniform1f(loc, smoothed_speed)
            loc = glGetUniformLocation(model_prog, 'uTime')
            if loc != -1:
                glUniform1f(loc, elapsed_time)
            loc = glGetUniformLocation(model_prog, 'uIsJumping')
            if loc != -1:
                glUniform1f(loc, 1.0 if camera.is_jumping else 0.0)
            # Player state & pitch
            loc = glGetUniformLocation(model_prog, 'uPlayerState')
            if loc != -1:
                glUniform1i(loc, player_state)
            loc = glGetUniformLocation(model_prog, 'uCameraPitch')
            if loc != -1:
                glUniform1f(loc, camera.pitch)
            player_model.draw()

        # Desenha partículas de super velocidade (aditivo)
        if particles_prog is not None and particle_count > 0:
            glEnable(GL_BLEND)
            glBlendFunc(GL_ONE, GL_ONE)
            glDepthMask(GL_FALSE)
            glEnable(GL_PROGRAM_POINT_SIZE)
            glUseProgram(particles_prog)
            glUniformMatrix4fv(glGetUniformLocation(particles_prog, 'uView'), 1, GL_FALSE, view)
            glUniformMatrix4fv(glGetUniformLocation(particles_prog, 'uProj'), 1, GL_FALSE, proj)
            glUniform1f(glGetUniformLocation(particles_prog, 'uTime'), elapsed_time)
            # valores mais agressivos de anisotropia para alongar como "raios"
            glUniform1f(glGetUniformLocation(particles_prog, 'uAnisoA'), 0.85)
            glUniform1f(glGetUniformLocation(particles_prog, 'uAnisoB'), 1.55)
            glBindVertexArray(particles_vao)
            # Passo 1: núcleo intenso
            glUniform1f(glGetUniformLocation(particles_prog, 'uSizeScale'), 2.2)
            glUniform1f(glGetUniformLocation(particles_prog, 'uColorScale'), 1.8)
            glDrawArrays(GL_POINTS, 0, particle_count)
            # Passo 2: halo externo mais amplo
            glUniform1f(glGetUniformLocation(particles_prog, 'uSizeScale'), 3.6)
            glUniform1f(glGetUniformLocation(particles_prog, 'uColorScale'), 0.65)
            glUniform1f(glGetUniformLocation(particles_prog, 'uAnisoA'), 1.10)
            glUniform1f(glGetUniformLocation(particles_prog, 'uAnisoB'), 1.90)
            glDrawArrays(GL_POINTS, 0, particle_count)
            glBindVertexArray(0)
            glDepthMask(GL_TRUE)
            glDisable(GL_PROGRAM_POINT_SIZE)
            glDisable(GL_BLEND)
    # Desenha teia (quad) com fade rápido
        if web_active and web_prog is not None and web_fade > 0.01:
            # Atualiza fade
            # Se segurando, fade =1; se solto decai em 0.25s
            if not web_hold:
                web_fade -= dt * 4.0
                if web_fade <= 0.0:
                    web_fade = 0.0
                    web_active = False
            # Monta quad sempre billboard orientado em direção ao anchor
            mid = (player_pos + web_anchor) * 0.5
            dir_vec = web_anchor - player_pos
            seg_len = np.linalg.norm(dir_vec) + 1e-6
            d = dir_vec / seg_len
            # Vetor up aproximado
            up = np.array([0.0,1.0,0.0], dtype=np.float32)
            side = np.cross(d, up)
            if np.linalg.norm(side) < 1e-6:
                side = np.array([1.0,0.0,0.0], dtype=np.float32)
            side /= np.linalg.norm(side)
            thickness = 0.15
            p0 = player_pos - side*thickness
            p1 = player_pos + side*thickness
            p2 = web_anchor + side*thickness
            p3 = web_anchor - side*thickness
            # repete a textura ao longo do comprimento
            vrep = seg_len / 1.2
            quad = np.array([
                p0[0], p0[1], p0[2], 0.0, 0.0,
                p1[0], p1[1], p1[2], 1.0, 0.0,
                p2[0], p2[1], p2[2], 1.0, vrep,
                p3[0], p3[1], p3[2], 0.0, vrep
            ], dtype=np.float32)
            glBindBuffer(GL_ARRAY_BUFFER, web_vbo)
            glBufferSubData(GL_ARRAY_BUFFER, 0, quad.nbytes, quad)
            glBindBuffer(GL_ARRAY_BUFFER, 0)
            glDisable(GL_CULL_FACE)
            glEnable(GL_BLEND)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            glUseProgram(web_prog)
            glUniformMatrix4fv(glGetUniformLocation(web_prog, 'uView'), 1, GL_FALSE, view)
            glUniformMatrix4fv(glGetUniformLocation(web_prog, 'uProj'), 1, GL_FALSE, proj)
            glUniform1f(glGetUniformLocation(web_prog, 'uFade'), web_fade)
            glActiveTexture(GL_TEXTURE0)
            glBindTexture(GL_TEXTURE_2D, web_tex)
            glUniform1i(glGetUniformLocation(web_prog, 'uWebTex'), 0)
            glBindVertexArray(web_vao)
            glDrawArrays(GL_TRIANGLE_FAN, 0, 4)
            glBindVertexArray(0)
            glBindTexture(GL_TEXTURE_2D, 0)
            glDisable(GL_BLEND)
            glEnable(GL_CULL_FACE)
        # Desenha projéteis de teia como tiras alongadas na direção da velocidade
        if len(web_projectiles) > 0 and web_prog is not None:
            glEnable(GL_BLEND)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            glUseProgram(web_prog)
            glUniformMatrix4fv(glGetUniformLocation(web_prog, 'uView'), 1, GL_FALSE, view)
            glUniformMatrix4fv(glGetUniformLocation(web_prog, 'uProj'), 1, GL_FALSE, proj)
            glActiveTexture(GL_TEXTURE0)
            glBindTexture(GL_TEXTURE_2D, web_tex)
            glUniform1i(glGetUniformLocation(web_prog, 'uWebTex'), 0)
            for pr in web_projectiles:
                fade = max(0.0, 1.0 - pr['life']/2.0)
                if fade < 0.05: continue
                glUniform1f(glGetUniformLocation(web_prog, 'uFade'), fade)
                # Ribbon orientada pela velocidade
                vel = pr['vel']
                speed = float(np.linalg.norm(vel) + 1e-6)
                dirv = vel / speed
                # comprimento baseado na velocidade (curto)
                length = np.clip(speed * 0.035, 0.9, 3.0)
                thickness = 0.035  # mais fino
                # eixo lateral perpendicular à direção, usando 'up' global
                upv = np.array([0.0, 1.0, 0.0], dtype=np.float32)
                side = np.cross(dirv, upv)
                if np.linalg.norm(side) < 1e-6:
                    side = np.cross(dirv, np.array([1.0,0.0,0.0], dtype=np.float32))
                side = side / (np.linalg.norm(side) + 1e-6)
                head = pr['pos']
                tail = pr['pos'] - dirv * length

                vec_side = side * thickness
                p0 = tail - vec_side
                p1 = tail + vec_side
                p2 = head + vec_side
                p3 = head - vec_side
                quad = np.array([
                    p0[0], p0[1], p0[2], 0.0, 1.0,
                    p1[0], p1[1], p1[2], 1.0, 1.0,
                    p2[0], p2[1], p2[2], 1.0, 0.0,
                    p3[0], p3[1], p3[2], 0.0, 0.0
                ], dtype=np.float32)
                glBindBuffer(GL_ARRAY_BUFFER, web_vbo)
                glBufferSubData(GL_ARRAY_BUFFER, 0, quad.nbytes, quad)
                glBindBuffer(GL_ARRAY_BUFFER, 0)
                glBindVertexArray(web_vao)
                glDrawArrays(GL_TRIANGLE_FAN, 0, 4)
                glBindVertexArray(0)
                # desenha também um fio do muzzle para a cabeça do projétil por poucos frames para parecer teia lançada
                if pr['life'] < 0.20:
                    muzzle_hint = head + dirv * (-0.6)  # pequeno recuo
                    p0 = muzzle_hint - vec_side * (0.6)
                    p1 = muzzle_hint + vec_side * (0.6)
                    p2 = head + vec_side * (0.6)
                    p3 = head - vec_side * (0.6)
                    quad2 = np.array([
                        p0[0], p0[1], p0[2], 0.0, 1.0,
                        p1[0], p1[1], p1[2], 1.0, 1.0,
                        p2[0], p2[1], p2[2], 1.0, 0.0,
                        p3[0], p3[1], p3[2], 0.0, 0.0
                    ], dtype=np.float32)
                    glBindBuffer(GL_ARRAY_BUFFER, web_vbo)
                    glBufferSubData(GL_ARRAY_BUFFER, 0, quad2.nbytes, quad2)
                    glBindBuffer(GL_ARRAY_BUFFER, 0)
                    glBindVertexArray(web_vao)
                    glDrawArrays(GL_TRIANGLE_FAN, 0, 4)
                    glBindVertexArray(0)
            glBindTexture(GL_TEXTURE_2D, 0)
            glDisable(GL_BLEND)
        # Sistema de projéteis removido (substituído por teias)

        # Renderiza shadow map debug (canto superior direito) se ativado
        if debug_shadow_map:
            glDisable(GL_DEPTH_TEST)
            glUseProgram(debug_quad_prog)
            glActiveTexture(GL_TEXTURE0)
            glBindTexture(GL_TEXTURE_2D, shadow_tex)
            glUniform1i(glGetUniformLocation(debug_quad_prog, 'uDepthMap'), 0)
            glUniform1i(glGetUniformLocation(debug_quad_prog, 'uMode'), 0)
            glBindVertexArray(debug_quad_vao)
            glDrawArrays(GL_TRIANGLES, 0, 6)
            glBindVertexArray(0)
            glEnable(GL_DEPTH_TEST)

        # Desenha overlay de menu se ativo (após cena) - com textura dinâmica
        if menu_active:
            upload_menu_texture()
            glDisable(GL_DEPTH_TEST)
            glUseProgram(menu_prog)
            glUniform1f(glGetUniformLocation(menu_prog, 'uDim'), 0.75)
            glActiveTexture(GL_TEXTURE0)
            glBindTexture(GL_TEXTURE_2D, menu_tex)
            glUniform1i(glGetUniformLocation(menu_prog, 'uText'), 0)
            glBindVertexArray(menu_vao)
            glEnable(GL_BLEND)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            glDrawArrays(GL_TRIANGLES, 0, 6)
            glDisable(GL_BLEND)
            glBindVertexArray(0)
            glBindTexture(GL_TEXTURE_2D, 0)
            glEnable(GL_DEPTH_TEST)
        else:
            # Sem overlay de mãos; corpo do player não é desenhado na cena para não bloquear a visão
            pass

        # Swap buffers
        glfw.swap_buffers(window)

    # Cleanup (após sair do loop principal)
    print("\nEncerrando...")
    glfw.terminate()


if __name__ == '__main__':
    main()
