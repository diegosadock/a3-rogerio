"""Carregador de modelos OBJ com suporte a instancing e MTL (textura difusa básica)"""
import numpy as np
from OpenGL.GL import *
import os
import time
import pathlib
import trimesh

CACHE_DIR = pathlib.Path(os.path.dirname(__file__)).parent / 'cache_models'
if not CACHE_DIR.exists():
    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass  # Se não conseguir criar cache, continua sem ele


def _cache_key(filepath: str) -> pathlib.Path:
    """Gera caminho de cache (.npz) para um OBJ específico."""
    name = pathlib.Path(filepath).name
    return CACHE_DIR / f"{name}.npz"


def parse_obj(filepath):
    """Parse simples de arquivo OBJ com cache binário opcional para acelerar reinicializações."""
    cache_path = _cache_key(filepath)
    if cache_path.exists():
        try:
            data = np.load(cache_path)
            verts_array = data['verts']
            norms_array = data['norms']
            texc_array = data['texc']
            mtl_file = str(data['mtl']) if 'mtl' in data else None
            print(f"  Carregando OBJ (cache): {os.path.basename(filepath)} -> {len(verts_array)} vértices")
            return (verts_array, norms_array, texc_array, mtl_file)
        except Exception:
            print("  ! Falha ao ler cache, reparseando OBJ...")
    vertices = []
    normals = []
    texcoords = []
    
    final_vertices = []
    final_normals = []
    final_texcoords = []
    mtl_file = None
    
    t0 = time.time()
    print(f"  Carregando OBJ: {os.path.basename(filepath)}")
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            if line.startswith('mtllib'):
                parts = line.split()
                if len(parts) >= 2:
                    mtl_file = parts[1].strip()
            if line.startswith('v '):
                parts = line.split()
                vertices.append([float(parts[1]), float(parts[2]), float(parts[3])])
            elif line.startswith('vn '):
                parts = line.split()
                normals.append([float(parts[1]), float(parts[2]), float(parts[3])])
            elif line.startswith('vt '):
                parts = line.split()
                texcoords.append([float(parts[1]), float(parts[2]) if len(parts) > 2 else 0.0])
            elif line.startswith('f '):
                parts = line.split()[1:]
                # Suporta formato: v/vt/vn ou v//vn ou v
                face_vertices = []
                try:
                    for part in parts:
                        indices = part.split('/')
                        v_idx = int(indices[0]) - 1
                        vt_idx = int(indices[1]) - 1 if len(indices) > 1 and indices[1] else None
                        vn_idx = int(indices[2]) - 1 if len(indices) > 2 and len(indices[2]) > 0 else None
                        
                        # Valida índices
                        if v_idx < 0 or v_idx >= len(vertices):
                            continue
                        
                        face_vertices.append((v_idx, vt_idx, vn_idx))
                    
                    # Triangula faces (assume convexas)
                    if len(face_vertices) >= 3:
                        for i in range(1, len(face_vertices) - 1):
                            for idx in [0, i, i + 1]:
                                v_idx, vt_idx, vn_idx = face_vertices[idx]
                                final_vertices.append(vertices[v_idx])
                                
                                if vt_idx is not None and 0 <= vt_idx < len(texcoords):
                                    final_texcoords.append(texcoords[vt_idx])
                                else:
                                    final_texcoords.append([0.0, 0.0])
                                
                                if vn_idx is not None and 0 <= vn_idx < len(normals):
                                    final_normals.append(normals[vn_idx])
                                else:
                                    final_normals.append([0.0, 1.0, 0.0])
                except (ValueError, IndexError) as e:
                    # Ignora faces com erro
                    continue
    
    print(f"    -> {len(vertices)} vértices originais, {len(final_vertices)} após triangulação")
    
    # Converte para arrays numpy
    verts_array = np.array(final_vertices, dtype=np.float32)
    norms_array = np.array(final_normals, dtype=np.float32)
    texc_array = np.array(final_texcoords, dtype=np.float32)
    
    # Debug: verifica se há valores inválidos
    if len(verts_array) > 0:
        print(f"    -> Bounds: X[{verts_array[:, 0].min():.2f}, {verts_array[:, 0].max():.2f}] "
              f"Y[{verts_array[:, 1].min():.2f}, {verts_array[:, 1].max():.2f}] "
              f"Z[{verts_array[:, 2].min():.2f}, {verts_array[:, 2].max():.2f}]")
    
    # Persistência em cache para próximo run
    try:
        np.savez_compressed(cache_path, verts=verts_array, norms=norms_array, texc=texc_array, mtl=mtl_file if mtl_file else '')
        print(f"    -> Cache salvo: {cache_path.name}")
    except Exception:
        print("    ! Falha ao salvar cache")

    print(f"    -> Parse tempo: {(time.time()-t0)*1000:.1f} ms")
    return (verts_array, norms_array, texc_array, mtl_file)


def parse_mtl(mtl_path):
    """Parse simples de um arquivo MTL. Retorna primeira map_Kd e Kd encontrados."""
    kd = np.array([0.8, 0.8, 0.8], dtype=np.float32)
    map_kd = None
    if not mtl_path or not os.path.isfile(mtl_path):
        return kd, map_kd
    current = None
    try:
        with open(mtl_path, 'r', encoding='utf-8', errors='ignore') as f:
            for line in f:
                if line.startswith('newmtl'):
                    current = line.split(maxsplit=1)[1].strip()
                elif line.startswith('Kd '):  # Espaço importante para não confundir com map_Kd
                    parts = line.split()
                    if len(parts) >= 4:
                        kd = np.array([float(parts[1]), float(parts[2]), float(parts[3])], dtype=np.float32)
                elif line.startswith('map_Kd') and map_kd is None:
                    parts = line.split(maxsplit=1)
                    if len(parts) == 2:
                        # Extrai apenas o nome do arquivo (ignora caminho absoluto)
                        full_path = parts[1].strip()
                        map_kd = os.path.basename(full_path)
                        # Pega só o primeiro map_Kd por simplicidade
                        break
    except Exception as e:
        print(f"    ! Erro ao ler MTL: {e}")
    return kd, map_kd


def parse_glb(filepath):
    """
    Parse de arquivo GLB usando trimesh.
    Retorna (vertices, normals, texcoords, texture_path).
    Converte geometria indexada para 'triangle soup' (não indexada) para compatibilidade.
    Extrai texturas embutidas e salva em cache.
    """
    t0 = time.time()
    print(f"  Carregando GLB: {os.path.basename(filepath)}")
    
    try:
        scene = trimesh.load(filepath)
        
        # Se for uma Scene, tenta pegar a primeira geometria ou concatenar
        geometries = []
        if isinstance(scene, trimesh.Scene):
            if len(scene.geometry) == 0:
                raise ValueError("Scene vazia")
            # Pega todas as geometrias da cena
            geometries = list(scene.geometry.values())
        else:
            # É um Trimesh único
            geometries = [scene]
            
        all_verts = []
        all_norms = []
        all_texs = []
        texture_image = None
        
        for geom in geometries:
            # Garante que é trimesh
            if not isinstance(geom, trimesh.Trimesh):
                continue
                
            # Extrai dados não indexados (triangle soup)
            v = geom.vertices[geom.faces].reshape(-1, 3)
            
            # Normais
            if geom.vertex_normals is None:
                geom.fix_normals()
            n = geom.vertex_normals[geom.faces].reshape(-1, 3)
            
            # UVs
            t = np.zeros((len(v), 2), dtype=np.float32)
            if hasattr(geom.visual, 'uv') and geom.visual.uv is not None and len(geom.visual.uv) > 0:
                # UVs também precisam ser desindexados
                t = geom.visual.uv[geom.faces].reshape(-1, 2)
            
            # Tenta extrair textura do material
            if texture_image is None and hasattr(geom.visual, 'material'):
                material = geom.visual.material
                # Tenta pegar a imagem do material
                if hasattr(material, 'image') and material.image is not None:
                    texture_image = material.image
                    print(f"    -> Textura encontrada no material: {texture_image.size if hasattr(texture_image, 'size') else 'unknown'}")
            
            all_verts.append(v)
            all_norms.append(n)
            all_texs.append(t)
            
        if not all_verts:
            raise ValueError("Nenhuma geometria válida encontrada")
            
        # Concatena tudo
        verts_array = np.vstack(all_verts).astype(np.float32)
        norms_array = np.vstack(all_norms).astype(np.float32)
        texc_array = np.vstack(all_texs).astype(np.float32)
        
        # Salva textura em cache se encontrada
        texture_path = None
        if texture_image is not None:
            # Cria diretório de cache de texturas se não existir
            cache_tex_dir = CACHE_DIR / 'textures'
            try:
                cache_tex_dir.mkdir(parents=True, exist_ok=True)
            except Exception:
                pass
            
            # Nome do arquivo de textura baseado no GLB
            glb_name = pathlib.Path(filepath).stem
            texture_path = cache_tex_dir / f"{glb_name}_texture.png"
            
            try:
                # Salva a imagem
                from PIL import Image
                if isinstance(texture_image, Image.Image):
                    texture_image.save(str(texture_path))
                    print(f"    -> Textura salva em cache: {texture_path.name}")
                    texture_path = str(texture_path)
                else:
                    texture_path = None
            except Exception as e:
                print(f"    ! Erro ao salvar textura: {e}")
                texture_path = None
        
        print(f"    -> {len(verts_array)} vértices (triangle soup)")
        print(f"    -> Parse tempo: {(time.time()-t0)*1000:.1f} ms")
        
        return verts_array, norms_array, texc_array, texture_path
        
    except Exception as e:
        print(f"    ! Erro ao carregar GLB: {e}")
        return np.array([]), np.array([]), np.array([]), None


class InstancedModel:
    """Modelo com suporte a instanced rendering."""
    
    def __init__(self, vertices, normals, texcoords, instances, kd_color=None, texture_path=None, vertex_colors=None):
        """
        Args:
            vertices: Array Nx3 de posições
            normals: Array Nx3 de normais
            texcoords: Array Nx2 de coordenadas de textura
            instances: Array de matrizes 4x4 de transformação (uma por instância)
            vertex_colors: Array Nx3 de cores RGB por vértice (opcional)
        """
        self.vertices = vertices
        self.normals = normals
        self.texcoords = texcoords
        self.vertex_colors = vertex_colors
        self.instances = instances
        self.instance_count = len(instances)
        # Material básico
        self.kd_color = kd_color if kd_color is not None else np.array([0.8, 0.8, 0.8], dtype=np.float32)
        self.texture_path = texture_path
        self.albedo_tex = 0  # será setado no main se houver textura
        
        self._setup_opengl()
    
    def _setup_opengl(self):
        """Configura VAO com instancing."""
        self.vao = glGenVertexArrays(1)
        glBindVertexArray(self.vao)
        
        # VBO vértices
        vbo_pos = glGenBuffers(1)
        glBindBuffer(GL_ARRAY_BUFFER, vbo_pos)
        glBufferData(GL_ARRAY_BUFFER, self.vertices.nbytes, self.vertices, GL_STATIC_DRAW)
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
        
        # VBO vertex colors (location 7)
        if self.vertex_colors is not None:
            vbo_color = glGenBuffers(1)
            glBindBuffer(GL_ARRAY_BUFFER, vbo_color)
            glBufferData(GL_ARRAY_BUFFER, self.vertex_colors.nbytes, self.vertex_colors, GL_STATIC_DRAW)
            glVertexAttribPointer(7, 3, GL_FLOAT, GL_FALSE, 0, None)
            glEnableVertexAttribArray(7)
        
        # VBO instâncias (matriz 4x4 = 4 vec4)
        # OpenGL espera matrizes em column-major, então transpomos
        instances_transposed = np.array([mat.T for mat in self.instances], dtype=np.float32)
        
        self.vbo_instances = glGenBuffers(1)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo_instances)
        glBufferData(GL_ARRAY_BUFFER, instances_transposed.nbytes, instances_transposed, GL_DYNAMIC_DRAW)
        
        # Configura atributos da matriz (locations 3-6)
        # Cada coluna da matriz transposta é um vec4
        for i in range(4):
            loc = 3 + i
            glVertexAttribPointer(loc, 4, GL_FLOAT, GL_FALSE, 64, ctypes.c_void_p(i * 16))
            glEnableVertexAttribArray(loc)
            glVertexAttribDivisor(loc, 1)  # Uma matriz por instância
        
        glBindVertexArray(0)
    
    def update_instance_transforms(self, new_instances):
        """Atualiza transformações das instâncias."""
        self.instances = new_instances
        # Transpõe para column-major (OpenGL)
        instances_transposed = np.array([mat.T for mat in new_instances], dtype=np.float32)
        glBindBuffer(GL_ARRAY_BUFFER, self.vbo_instances)
        glBufferSubData(GL_ARRAY_BUFFER, 0, instances_transposed.nbytes, instances_transposed)
        glBindBuffer(GL_ARRAY_BUFFER, 0)
    
    def draw(self):
        """Renderiza todas as instâncias."""
        glBindVertexArray(self.vao)
        glDrawArraysInstanced(GL_TRIANGLES, 0, len(self.vertices), self.instance_count)
        glBindVertexArray(0)


def generate_vertex_colors(vertices, color_scheme):
    """
    Gera cores por vértice usando análise multi-dimensional avançada.
    Combina altura Y, posição lateral X, profundidade Z e densidade local.
    
    color_scheme = {
        'hair': (r, g, b),
        'face': (r, g, b),
        'eyes': (r, g, b),
        'beard': (r, g, b),  # opcional
        'torso': (r, g, b),
        'arms': (r, g, b),
        'legs': (r, g, b),
        'feet': (r, g, b)
    }
    """
    # Normaliza vértices para [0, 1] em cada eixo
    min_bounds = vertices.min(axis=0)
    max_bounds = vertices.max(axis=0)
    ranges = max_bounds - min_bounds
    ranges[ranges == 0] = 1.0  # Evita divisão por zero
    
    normalized = (vertices - min_bounds) / ranges
    
    # Centro normalizado
    center = np.array([0.5, 0.5, 0.5])
    
    colors = np.zeros((len(vertices), 3), dtype=np.float32)
    
    for i in range(len(vertices)):
        nx, ny, nz = normalized[i]  # Coordenadas normalizadas [0, 1]
        
        # Distâncias
        lateral_dist = abs(nx - 0.5)  # Distância do centro em X
        depth_offset = nz - 0.5       # Profundidade relativa
        radial_xz = np.sqrt((nx - 0.5)**2 + (nz - 0.5)**2)
        
        # ==========================================
        # REGIÃO 1: CABEÇA (>82%)
        # ==========================================
        if ny > 0.82:
            # Sub-região: Topo absoluto - CABELO
            if ny > 0.93:
                colors[i] = color_scheme.get('hair', (0.2, 0.2, 0.2))
            
            # Sub-região: Rosto frontal (frontal e central)
            elif radial_xz < 0.15 and depth_offset > -0.1:
                # Faixa dos OLHOS
                if 0.87 < ny < 0.91 and lateral_dist < 0.08 and depth_offset > 0:
                    colors[i] = color_scheme.get('eyes', (0.1, 0.05, 0.0))
                
                # Faixa das SOBRANCELHAS
                elif 0.91 < ny < 0.93 and lateral_dist < 0.08:
                    colors[i] = color_scheme.get('hair', (0.2, 0.2, 0.2))
                
                # BARBA (parte inferior frontal)
                elif ny < 0.86 and 'beard' in color_scheme and depth_offset > 0:
                    colors[i] = color_scheme.get('beard', (0.9, 0.9, 0.9))
                
                # ROSTO (resto da área frontal)
                else:
                    colors[i] = color_scheme.get('face', (0.85, 0.75, 0.68))
            
            # Sub-região: Laterais/traseira - CABELO
            else:
                colors[i] = color_scheme.get('hair', (0.2, 0.2, 0.2))
        
        # ==========================================
        # REGIÃO 2: PESCOÇO/OMBROS (70-82%)
        # ==========================================
        elif ny > 0.70:
            # Ombros largos = início de roupa
            if lateral_dist > 0.25:
                colors[i] = color_scheme.get('torso', (0.4, 0.4, 0.6))
            # Pescoço central = pele
            elif radial_xz < 0.12:
                colors[i] = color_scheme.get('face', (0.85, 0.75, 0.68))
            # Transição
            else:
                colors[i] = color_scheme.get('torso', (0.4, 0.4, 0.6))
        
        # ==========================================
        # REGIÃO 3: TORSO/BRAÇOS SUPERIORES (50-70%)
        # ==========================================
        elif ny > 0.50:
            # BRAÇOS (laterais)
            if lateral_dist > 0.30:
                colors[i] = color_scheme.get('arms', (0.80, 0.70, 0.65))
            # TORSO (centro)
            else:
                colors[i] = color_scheme.get('torso', (0.4, 0.4, 0.6))
        
        # ==========================================
        # REGIÃO 4: QUADRIL/ANTEBRAÇOS/MÃOS (30-50%)
        # ==========================================
        elif ny > 0.30:
            # MÃOS/ANTEBRAÇOS (muito laterais)
            if lateral_dist > 0.28:
                colors[i] = color_scheme.get('arms', (0.80, 0.70, 0.65))
            # QUADRIL/PERNAS SUPERIORES
            else:
                colors[i] = color_scheme.get('legs', (0.2, 0.2, 0.3))
        
        # ==========================================
        # REGIÃO 5: PERNAS (8-30%)
        # ==========================================
        elif ny > 0.08:
            colors[i] = color_scheme.get('legs', (0.2, 0.2, 0.3))
        
        # ==========================================
        # REGIÃO 6: PÉS (<8%)
        # ==========================================
        else:
            colors[i] = color_scheme.get('feet', (0.1, 0.1, 0.1))
    
    return colors


def build_loaded_model(filepath, instances=20, area_size=300.0, seed=0, color_scheme=None):
    """
    Carrega um modelo OBJ e cria instâncias aleatórias.
    
    Args:
        filepath: Caminho do arquivo OBJ
        instances: Número de instâncias a criar
        area_size: Tamanho da área para distribuir instâncias
        seed: Seed para posições aleatórias
        color_scheme: Dicionário com cores por região (head, torso, arms, legs, feet)
    
    Returns:
        InstancedModel configurado
    """
    # Carrega geometria e mtl/textura
    t_load = time.time()
    
    ext = os.path.splitext(filepath)[1].lower()
    if ext == '.glb':
        vertices, normals, texcoords, texture_from_glb = parse_glb(filepath)
        mtl_file = None
    else:
        vertices, normals, texcoords, mtl_file = parse_obj(filepath)
        texture_from_glb = None
    
    # Debug: tamanho original
    min_y = vertices[:, 1].min()
    max_y = vertices[:, 1].max()
    height = max_y - min_y
    print(f"    -> Altura original: {height:.2f} unidades")
    
    # Normaliza modelo (escala para 1.80m - altura dos olhos)
    if height > 0:
        scale = 1.80 / height  # Altura humana (olhos)
        vertices *= scale
    
    # Centraliza em Y (pés no chão)
    vertices[:, 1] -= vertices[:, 1].min()
    
    # Removido ajuste de "pose" para preservar normais do OBJ e evitar facetas visíveis
    final_height = vertices[:, 1].max()
    print(f"    -> Modelo escalado: altura final = {final_height:.2f}m, escala aplicada = {scale:.6f}")

    # Recalcula normais suavizadas após escala/centralização (mantendo suavidade por posição)
    # Recalcula normais suavizadas (custo moderado); cacheia junto com geometria se desejado.
    if normals.size == 0 or normals.shape != vertices.shape:
        try:
            norms_array = _recompute_smooth_normals(vertices)
            normals = norms_array
            print("    -> Normais suavizadas recalculadas")
        except Exception:
            print("    ! Falha ao recomputar normais suavizadas, usando originais")
    
    # Material/texture pela MTL (OBJ) ou textura extraída (GLB)
    base_dir = os.path.dirname(filepath)
    kd_color = np.array([0.8, 0.8, 0.8], dtype=np.float32)
    tex_path_abs = None
    
    # Se for GLB e tiver textura extraída, usa ela
    if texture_from_glb:
        tex_path_abs = texture_from_glb
        print(f"    -> Usando textura extraída do GLB: {os.path.basename(tex_path_abs)}")
    elif mtl_file:
        mtl_path = os.path.join(base_dir, mtl_file)
        kd_color, map_kd = parse_mtl(mtl_path)
        print(f"    -> MTL encontrado: Kd={kd_color}, map_Kd={map_kd if map_kd else 'NENHUMA'}")
        if map_kd:
            # Procura textura na pasta models primeiro
            candidate = os.path.join(base_dir, map_kd)
            if os.path.isfile(candidate):
                tex_path_abs = candidate
                print(f"    -> Textura encontrada: {map_kd}")
            else:
                # Procura na pasta textures
                textures_dir = os.path.join(os.path.dirname(base_dir), 'textures')
                candidate2 = os.path.join(textures_dir, map_kd)
                if os.path.isfile(candidate2):
                    tex_path_abs = candidate2
                    print(f"    -> Textura encontrada em textures/: {map_kd}")
                else:
                    print(f"    ! Textura NÃO encontrada: {map_kd}")
    
    # Gera transformações aleatórias
    np.random.seed(seed)
    half_area = area_size / 2.0
    
    transforms = []
    for i in range(instances):
        # Posição aleatória
        x = np.random.uniform(-half_area + 20, half_area - 20)
        z = np.random.uniform(-half_area + 20, half_area - 20)
        y = 0.0  # Será ajustado no main para seguir o terreno
        
        # Rotação aleatória em Y
        angle = np.random.uniform(0, 2 * np.pi)
        cos_a = np.cos(angle)
        sin_a = np.sin(angle)
        
        # Matriz de transformação (rotação Y + translação)
        mat = np.array([
            [cos_a, 0.0, sin_a, x],
            [0.0, 1.0, 0.0, y],
            [-sin_a, 0.0, cos_a, z],
            [0.0, 0.0, 0.0, 1.0]
        ], dtype=np.float32)
        
        transforms.append(mat)
        
        # Debug primeira instância
        if i == 0:
            print(f"    -> Primeira matriz de instância:")
            print(f"       Posição: ({x:.2f}, {y:.2f}, {z:.2f})")
            print(f"       Rotação Y: {np.degrees(angle):.1f}°")
    
    transforms = np.array(transforms, dtype=np.float32)
    
    # Gera vertex colors se fornecido color_scheme
    vertex_colors = None
    if color_scheme:
        vertex_colors = generate_vertex_colors(vertices, color_scheme)
        print(f"    -> Vertex colors geradas ({len(vertex_colors)} vértices)")
    
    model = InstancedModel(vertices, normals, texcoords, transforms, kd_color=kd_color, texture_path=tex_path_abs, vertex_colors=vertex_colors)
    print(f"    -> Model build tempo: {(time.time()-t_load)*1000:.1f} ms")
    return model


def _recompute_smooth_normals(verts: np.ndarray) -> np.ndarray:
    """Recalcula normais suavizadas por vértice considerando adjacência por posição.
    Espera que os vértices venham como lista de triângulos (3 a cada face).
    """
    n = len(verts)
    if n % 3 != 0:
        # Garante múltiplo de 3
        n = n - (n % 3)
        verts = verts[:n]

    # Acumula normais por posição quantizada
    quant = 1e-5
    key = lambda v: (float(np.round(v[0]/quant)*quant), float(np.round(v[1]/quant)*quant), float(np.round(v[2]/quant)*quant))
    accum = {}
    counts = {}

    # Primeiro passe: acumula face normals
    for i in range(0, n, 3):
        v0 = verts[i]
        v1 = verts[i+1]
        v2 = verts[i+2]
        e1 = v1 - v0
        e2 = v2 - v0
        fn = np.cross(e1, e2)
        norm = fn / (np.linalg.norm(fn) + 1e-12)
        for v in (v0, v1, v2):
            k = key(v)
            accum[k] = accum.get(k, np.zeros(3, dtype=np.float32)) + norm
            counts[k] = counts.get(k, 0) + 1

    # Segundo passe: gera normal por vértice a partir do acumulado
    out = np.zeros_like(verts)
    for i in range(n):
        k = key(verts[i])
        nn = accum.get(k, np.array([0.0, 1.0, 0.0], dtype=np.float32))
        nn_norm = nn / (np.linalg.norm(nn) + 1e-12)
        out[i] = nn_norm

    return out
