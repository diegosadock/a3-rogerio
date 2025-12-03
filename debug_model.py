
import sys
import os
import traceback
import glfw
from OpenGL.GL import *

# Add current directory to path
sys.path.append(os.getcwd())

from utils.model_loader import build_loaded_model

def main():
    if not glfw.init():
        print("Failed to init GLFW")
        return

    # Create dummy window for context
    glfw.window_hint(glfw.VISIBLE, glfw.FALSE)
    window = glfw.create_window(640, 480, "Hidden", None, None)
    if not window:
        print("Failed to create window")
        glfw.terminate()
        return
        
    glfw.make_context_current(window)

    # Path to one of the GLB models
    glb_path = r"c:\Users\diego\OneDrive\Documentos\a3-rogerio\models\glb\A3 Extra\GLB models\Ch03_nonPBR.glb"

    try:
        print(f"Testing build_loaded_model with {glb_path}...")
        model = build_loaded_model(glb_path, instances=1)
        print("Success!")
        print(f"Vertices: {len(model.vertices)}")
    except Exception:
        traceback.print_exc()
    finally:
        glfw.terminate()

if __name__ == "__main__":
    main()
