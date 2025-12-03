import os
import sys
import numpy as np

# Add utils to path
sys.path.insert(0, os.path.dirname(__file__))

from utils.model_loader import build_loaded_model

# GLB models directory
glb_dir = r"c:\Users\diego\OneDrive\Documentos\a3-rogerio\models\glb\A3 Extra\GLB models"

# Color schemes
color_schemes = [
    {  # Personagem1
        'hair': (0.98, 0.98, 0.98),
        'face': (0.92, 0.82, 0.74),
        'eyes': (0.18, 0.12, 0.10),
        'beard': (0.98, 0.98, 0.98),
        'torso': (0.52, 0.32, 0.62),
        'arms': (0.88, 0.78, 0.70),
        'legs': (0.48, 0.30, 0.58),
        'feet': (0.38, 0.28, 0.22),
    },
    {  # Personagem2
        'hair': (0.22, 0.22, 0.24),
        'face': (0.40, 0.40, 0.42),
        'eyes': (0.12, 0.12, 0.12),
        'torso': (0.34, 0.36, 0.38),
        'arms': (0.30, 0.32, 0.34),
        'legs': (0.32, 0.32, 0.34),
        'feet': (0.20, 0.20, 0.20),
    },
    {  # Personagem3
        'hair': (0.18, 0.15, 0.12),
        'face': (0.80, 0.70, 0.60),
        'eyes': (0.10, 0.07, 0.05),
        'torso': (0.50, 0.50, 0.52),
        'arms': (0.77, 0.67, 0.57),
        'legs': (0.30, 0.34, 0.50),
        'feet': (0.42, 0.42, 0.44),
    },
    {  # Personagem4
        'hair': (0.12, 0.12, 0.12),
        'face': (0.20, 0.20, 0.22),
        'eyes': (0.08, 0.08, 0.08),
        'torso': (0.72, 0.20, 0.20),
        'arms': (0.70, 0.18, 0.18),
        'legs': (0.72, 0.20, 0.20),
        'feet': (0.14, 0.14, 0.14),
    },
]

try:
    model_files = sorted([f for f in os.listdir(glb_dir) if f.lower().endswith('.glb')])[:4]
    
    print(f"\nEncontrados {len(model_files)} modelos GLB:")
    for f in model_files:
        print(f"  - {f}")
    
    models = []
    for i, filename in enumerate(model_files):
        filepath = os.path.join(glb_dir, filename)
        color_scheme = color_schemes[i % len(color_schemes)]
        npc_instances = 20 if i > 0 else 19  # primeiro tem 19, resto tem 20
        
        print(f"\nCarregando modelo {i+1}/4: {filename}")
        print(f"  Instancias: {npc_instances}")
        
        model = build_loaded_model(filepath, instances=npc_instances, area_size=280.0, seed=100+i, color_scheme=color_scheme)
        models.append(model)
        
        print(f"  Vertices: {len(model.vertices)}")
        print(f"  Vertex colors: {'SIM' if model.vertex_colors is not None else 'NAO'}")
        if model.vertex_colors is not None:
            print(f"  Vertex colors shape: {model.vertex_colors.shape}")
    
    total = sum(m.instance_count for m in models)
    print(f"\n{'='*50}")
    print(f"TOTAL DE PERSONAGENS NPCs: {total}")
    print(f"Esperado: 79 (19 + 20 + 20 + 20)")
    print(f"Com jogador: {total + 1} personagens")
    print(f"{'='*50}")
    
except Exception as e:
    import traceback
    traceback.print_exc()
