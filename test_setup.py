"""
Script de teste para verificar dependências e estrutura do projeto
"""
import sys
import os

def test_imports():
    """Testa se todas as bibliotecas necessárias estão instaladas."""
    print("Testando importações...")
    all_ok = True
    
    try:
        import glfw
        print("✓ glfw")
    except ImportError:
        print("✗ glfw - Execute: pip install glfw")
        all_ok = False
    
    try:
        import OpenGL.GL
        print("✓ PyOpenGL")
    except ImportError:
        print("✗ PyOpenGL - Execute: pip install PyOpenGL PyOpenGL_accelerate")
        all_ok = False
    
    try:
        import numpy
        print("✓ numpy")
    except ImportError:
        print("✗ numpy - Execute: pip install numpy")
        all_ok = False
    
    try:
        from PIL import Image
        print("✓ Pillow (PIL)")
    except ImportError:
        print("✗ Pillow - Execute: pip install Pillow")
        all_ok = False
    
    return all_ok


def test_structure():
    """Verifica se a estrutura de diretórios está correta."""
    print("\nVerificando estrutura do projeto...")
    
    base_dir = os.path.dirname(__file__)
    
    required_dirs = ['shaders', 'utils', 'models', 'textures']
    required_files = [
        'main.py',
        'shaders/terrain.vs',
        'shaders/terrain.fs',
        'shaders/model.vs',
        'shaders/model.fs',
        'shaders/shadow_depth.vs',
        'shaders/shadow_depth.fs',
        'shaders/sky.vs',
        'shaders/sky.fs',
        'utils/__init__.py',
        'utils/shaders.py',
        'utils/camera.py',
        'utils/terrain.py',
        'utils/model_loader.py',
        'textures/terrain.jpg'
    ]
    
    all_ok = True
    
    for dir_name in required_dirs:
        path = os.path.join(base_dir, dir_name)
        if os.path.isdir(path):
            print(f"✓ Diretório {dir_name}/ encontrado")
        else:
            print(f"✗ Diretório {dir_name}/ não encontrado")
            all_ok = False
    
    for file_path in required_files:
        path = os.path.join(base_dir, file_path)
        if os.path.isfile(path):
            print(f"✓ {file_path}")
        else:
            print(f"✗ {file_path} não encontrado")
            all_ok = False
    
    # Verifica modelos GLB/OBJ
    models_dir = os.path.join(base_dir, 'models')
    if os.path.isdir(models_dir):
        model_files = [f for f in os.listdir(models_dir) if f.lower().endswith(('.glb', '.obj'))]
        print(f"\n✓ {len(model_files)} modelo(s) (GLB/OBJ) encontrado(s) em models/:")
        for m in model_files:
            print(f"  - {m}")
        
        if len(model_files) < 4:
            print(f"⚠ Aviso: São necessários pelo menos 4 modelos (encontrados: {len(model_files)})")
    
    return all_ok


def main():
    print("=" * 60)
    print("TESTE DE CONFIGURAÇÃO - A3 OpenGL")
    print("=" * 60)
    print()
    
    imports_ok = test_imports()
    structure_ok = test_structure()
    
    print()
    print("=" * 60)
    
    if imports_ok and structure_ok:
        print("✓ TODOS OS TESTES PASSARAM!")
        print("\nVocê pode executar o projeto com:")
        print("  python main.py")
    else:
        print("✗ ALGUNS TESTES FALHARAM")
        print("\nCorreja os problemas acima antes de executar o projeto.")
        print("\nPara instalar todas as dependências:")
        print("  pip install -r requirements.txt")
    
    print("=" * 60)


if __name__ == '__main__':
    main()
