"""
Script para analisar coordenadas UV dos modelos e criar texturas mapeadas
"""
import os
import numpy as np
from PIL import Image, ImageDraw

def analyze_obj_uv(filepath):
    """Analisa as coordenadas UV de um arquivo OBJ."""
    vertices = []
    texcoords = []
    faces = []
    
    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            if line.startswith('v '):
                parts = line.split()
                vertices.append([float(parts[1]), float(parts[2]), float(parts[3])])
            elif line.startswith('vt '):
                parts = line.split()
                texcoords.append([float(parts[1]), float(parts[2]) if len(parts) > 2 else 0.0])
            elif line.startswith('f '):
                parts = line.split()[1:]
                face = []
                for part in parts:
                    indices = part.split('/')
                    v_idx = int(indices[0]) - 1
                    vt_idx = int(indices[1]) - 1 if len(indices) > 1 and indices[1] else None
                    if vt_idx is not None:
                        face.append((v_idx, vt_idx))
                if len(face) >= 3:
                    faces.append(face)
    
    vertices = np.array(vertices)
    texcoords = np.array(texcoords)
    
    print(f"\nAnálise de {os.path.basename(filepath)}:")
    print(f"  Vértices: {len(vertices)}")
    print(f"  Coordenadas UV: {len(texcoords)}")
    print(f"  Faces: {len(faces)}")
    
    if len(vertices) > 0:
        print(f"  Bounds Y (altura): [{vertices[:, 1].min():.3f}, {vertices[:, 1].max():.3f}]")
    
    if len(texcoords) > 0:
        print(f"  UV Range: U[{texcoords[:, 0].min():.3f}, {texcoords[:, 0].max():.3f}] "
              f"V[{texcoords[:, 1].min():.3f}, {texcoords[:, 1].max():.3f}]")
    
    return vertices, texcoords, faces


def create_uv_map_visualization(vertices, texcoords, faces, output_path, size=1024):
    """Cria uma visualização do mapeamento UV."""
    img = Image.new('RGB', (size, size), color=(50, 50, 50))
    draw = ImageDraw.Draw(img)
    
    # Desenha cada face no espaço UV
    for face in faces[:1000]:  # Limita para não travar
        if len(face) >= 3:
            uv_points = []
            for v_idx, vt_idx in face:
                if vt_idx < len(texcoords):
                    u, v = texcoords[vt_idx]
                    # Converte UV (0-1) para coordenadas de pixel
                    x = int(u * size)
                    y = int((1.0 - v) * size)  # Inverte V
                    uv_points.append((x, y))
            
            if len(uv_points) >= 3:
                draw.polygon(uv_points, outline=(255, 255, 255))
    
    img.save(output_path)
    print(f"  → Mapa UV salvo: {os.path.basename(output_path)}")


def create_smart_texture_from_uv(vertices, texcoords, faces, output_path, colors, size=2048):
    """
    Cria textura inteligente baseada na análise de UV e geometria.
    Rasteriza triângulos UV corretamente com proteção contra overflow.
    """
    # Cria array numpy para manipulação rápida
    texture = np.ones((size, size, 3), dtype=np.uint8) * 128
    
    # Mapeia cada face para regiões baseadas na altura Y do vértice
    height_min = vertices[:, 1].min()
    height_max = vertices[:, 1].max()
    height_range = height_max - height_min
    
    print(f"  Processando {len(faces)} faces...")
    
    for i, face in enumerate(faces):
        if i % 5000 == 0:
            print(f"    {i}/{len(faces)} faces processadas...")
        
        # Pega vértices e UVs da face
        if len(face) < 3:
            continue
        
        # Calcula altura média da face
        face_verts = []
        face_uvs = []
        
        for v_idx, vt_idx in face[:3]:  # Pega só os 3 primeiros (triângulo)
            if v_idx < len(vertices) and vt_idx < len(texcoords):
                face_verts.append(vertices[v_idx])
                face_uvs.append(texcoords[vt_idx])
        
        if len(face_verts) < 3:
            continue
        
        avg_height = np.mean([v[1] for v in face_verts])
        height_ratio = (avg_height - height_min) / height_range if height_range > 0 else 0.5
        
        # Determina cor baseada na altura com transições suaves
        if height_ratio > 0.9:
            color = np.array(colors.get('head', (200, 180, 160)))
        elif height_ratio > 0.7:
            # Transição cabeça -> torso
            t = (height_ratio - 0.7) / 0.2
            color = np.array(colors.get('torso', (100, 100, 150))) * (1-t) + np.array(colors.get('head', (200, 180, 160))) * t
        elif height_ratio > 0.5:
            color = np.array(colors.get('torso', (100, 100, 150)))
        elif height_ratio > 0.4:
            # Transição torso -> braços/pernas
            t = (height_ratio - 0.4) / 0.1
            color = np.array(colors.get('legs', (50, 50, 80))) * (1-t) + np.array(colors.get('torso', (100, 100, 150))) * t
        elif height_ratio > 0.15:
            color = np.array(colors.get('legs', (50, 50, 80)))
        else:
            color = np.array(colors.get('feet', (30, 30, 30)))
        
        color = color.astype(np.uint8)
        
        # Rasteriza triângulo UV
        uv_tri = np.array(face_uvs[:3])
        
        # Converte UV para coordenadas de pixel
        px_tri = np.zeros((3, 2), dtype=np.int32)
        for j in range(3):
            px_tri[j, 0] = int(np.clip(uv_tri[j, 0] * (size - 1), 0, size - 1))
            px_tri[j, 1] = int(np.clip((1.0 - uv_tri[j, 1]) * (size - 1), 0, size - 1))
        
        # Bounding box do triângulo
        min_x = max(0, px_tri[:, 0].min())
        max_x = min(size - 1, px_tri[:, 0].max())
        min_y = max(0, px_tri[:, 1].min())
        max_y = min(size - 1, px_tri[:, 1].max())
        
        # Preenche triângulo usando coordenadas baricêntricas
        for y in range(min_y, max_y + 1):
            for x in range(min_x, max_x + 1):
                # Testa se ponto está dentro do triângulo
                p = np.array([x, y], dtype=np.float64)
                v0 = px_tri[2].astype(np.float64) - px_tri[0].astype(np.float64)
                v1 = px_tri[1].astype(np.float64) - px_tri[0].astype(np.float64)
                v2 = p - px_tri[0].astype(np.float64)
                
                # Usa float64 para evitar overflow
                dot00 = np.dot(v0, v0)
                dot01 = np.dot(v0, v1)
                dot02 = np.dot(v0, v2)
                dot11 = np.dot(v1, v1)
                dot12 = np.dot(v1, v2)
                
                denom = dot00 * dot11 - dot01 * dot01
                if abs(denom) < 1e-10:
                    continue
                
                inv_denom = 1.0 / denom
                u = (dot11 * dot02 - dot01 * dot12) * inv_denom
                v = (dot00 * dot12 - dot01 * dot02) * inv_denom
                
                if u >= -0.01 and v >= -0.01 and u + v <= 1.01:
                    texture[y, x] = color
    
    # Converte para imagem PIL
    img = Image.fromarray(texture, 'RGB')
    
    # Suaviza levemente
    from PIL import ImageFilter
    img = img.filter(ImageFilter.GaussianBlur(radius=1))
    
    img.save(output_path)
    print(f"  → Textura criada: {os.path.basename(output_path)}")


def main():
    models_dir = os.path.join(os.path.dirname(__file__), 'models')
    textures_dir = os.path.join(os.path.dirname(__file__), 'textures')
    os.makedirs(textures_dir, exist_ok=True)
    
    print("Analisando modelos e criando texturas inteligentes...\n")
    
    # Personagem1 (Monge) - roupa roxa com pele e barba branca
    v1, uv1, f1 = analyze_obj_uv(os.path.join(models_dir, 'Personagem1.obj'))
    create_smart_texture_from_uv(v1, uv1, f1, 
        os.path.join(textures_dir, 'Ch39_1001_Diffuse.png'),
        colors={
            'head': (230, 220, 210),  # Pele clara cabeça
            'torso': (100, 80, 140),   # Roupa roxa
            'arms': (200, 180, 160),   # Braços (pele)
            'legs': (90, 75, 130),     # Calça roxa
            'feet': (60, 50, 45)       # Sapatos marrom
        }
    )
    
    # Personagem2 (SWAT) - uniforme tático cinza
    v2, uv2, f2 = analyze_obj_uv(os.path.join(models_dir, 'Personagem2.obj'))
    create_smart_texture_from_uv(v2, uv2, f2,
        os.path.join(textures_dir, 'Ch15_1001_Diffuse.png'),
        colors={
            'head': (40, 42, 40),     # Capacete/máscara
            'torso': (65, 68, 64),    # Colete tático
            'arms': (55, 58, 54),     # Braços equipamento
            'legs': (50, 53, 50),     # Calça tática
            'feet': (35, 35, 35)      # Botas
        }
    )
    
    # Personagem3 (Civil) - moletom cinza com pele
    v3, uv3, f3 = analyze_obj_uv(os.path.join(models_dir, 'Personagem3.obj'))
    create_smart_texture_from_uv(v3, uv3, f3,
        os.path.join(textures_dir, 'Ch31_1001_Diffuse.png'),
        colors={
            'head': (220, 190, 165),  # Pele asiática
            'torso': (95, 100, 105),  # Moletom cinza
            'arms': (200, 175, 155),  # Braços (pele)
            'legs': (45, 48, 52),     # Calça jeans
            'feet': (38, 38, 40)      # Tênis
        }
    )
    
    # Untitled (Motoqueiro) - macacão vermelho
    v4, uv4, f4 = analyze_obj_uv(os.path.join(models_dir, 'Untitled.obj'))
    create_smart_texture_from_uv(v4, uv4, f4,
        os.path.join(textures_dir, 'Ch20_1001_Diffuse.png'),
        colors={
            'head': (45, 45, 50),     # Capacete preto
            'torso': (195, 45, 40),   # Macacão vermelho
            'arms': (190, 42, 38),    # Braços vermelho
            'legs': (185, 40, 35),    # Pernas vermelho
            'feet': (180, 38, 33)     # Botas vermelho
        }
    )
    
    print("\n✓ Texturas inteligentes geradas com base no UV mapping!")
    print("Execute 'python main.py' para ver os personagens!")


if __name__ == '__main__':
    main()
