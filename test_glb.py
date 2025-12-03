
import trimesh
import numpy as np
import os

# Path to one of the GLB models
glb_path = r"c:\Users\diego\OneDrive\Documentos\a3-rogerio\models\glb\A3 Extra\GLB models\Ch03_nonPBR.glb"

try:
    print(f"Loading {glb_path}...")
    scene = trimesh.load(glb_path)
    
    # GLB might load as a Scene or a Trimesh
    if isinstance(scene, trimesh.Scene):
        print("Loaded as Scene")
        # Dump all geometries
        for name, geom in scene.geometry.items():
            print(f"Geometry: {name}")
            print(f"  Vertices: {geom.vertices.shape}")
            print(f"  Faces: {geom.faces.shape}")
            if hasattr(geom, 'visual') and hasattr(geom.visual, 'uv'):
                 print(f"  UVs: {geom.visual.uv.shape}")
            else:
                 print("  No UVs found")
            
            # Check if we can convert to triangle soup
            # vertices[faces].reshape(-1, 3)
            soup = geom.vertices[geom.faces].reshape(-1, 3)
            print(f"  Triangle Soup Vertices: {soup.shape}")
            
    else:
        print("Loaded as Trimesh")
        print(f"  Vertices: {scene.vertices.shape}")
        print(f"  Faces: {scene.faces.shape}")

except Exception as e:
    print(f"Error: {e}")
