import trimesh
import numpy as np
from PIL import Image
import os

# Path to one of the GLB models
glb_path = r"c:\Users\diego\OneDrive\Documentos\a3-rogerio\models\glb\A3 Extra\GLB models\Ch03_nonPBR.glb"

try:
    print(f"Loading {glb_path}...")
    scene = trimesh.load(glb_path)
    
    if isinstance(scene, trimesh.Scene):
        print("Loaded as Scene")
        for name, geom in scene.geometry.items():
            print(f"\nGeometry: {name}")
            print(f"  Visual type: {type(geom.visual)}")
            
            # Check for texture
            if hasattr(geom.visual, 'material'):
                print(f"  Has material: {geom.visual.material}")
                material = geom.visual.material
                
                # Check for base color texture
                if hasattr(material, 'baseColorTexture'):
                    print(f"  Base color texture: {material.baseColorTexture}")
                
                # Check for image
                if hasattr(material, 'image'):
                    print(f"  Image: {material.image}")
                    
            # Check visual attributes
            if hasattr(geom.visual, 'uv'):
                print(f"  UVs: {geom.visual.uv.shape}")
                
            # Try to get texture image
            if hasattr(geom.visual, 'material') and hasattr(geom.visual.material, 'image'):
                img = geom.visual.material.image
                print(f"  Texture image found: {img.size if hasattr(img, 'size') else 'unknown size'}")
                
            # Check for vertex colors
            if hasattr(geom.visual, 'vertex_colors'):
                print(f"  Vertex colors: {geom.visual.vertex_colors.shape if hasattr(geom.visual.vertex_colors, 'shape') else 'exists'}")
                
except Exception as e:
    import traceback
    traceback.print_exc()
