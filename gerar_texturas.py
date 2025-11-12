"""
Script para gerar texturas procedurais para os personagens
Cria texturas 512x512 com regiões coloridas (cabeça, torso, pernas, sapatos)
"""
from PIL import Image, ImageDraw
import numpy as np
import os

def create_character_texture(output_path, primary_color, secondary_color=None, accent_color=None):
    """
    Cria uma textura mais simples e uniforme para modelos Mixamo.
    Como o UV mapping é complexo, usa cores mais uniformes com variação sutil.
    """
    width, height = 1024, 1024
    img = Image.new('RGB', (width, height))
    draw = ImageDraw.Draw(img)
    
    # Preenche fundo com cor primária
    draw.rectangle([(0, 0), (width, height)], fill=tuple(int(c * 255) for c in primary_color))
    
    if secondary_color:
        # Adiciona faixas/blocos de cor secundária (simula roupas/partes)
        sec_color = tuple(int(c * 255) for c in secondary_color)
        
        # Bloco central (torso)
        draw.rectangle([(width//4, height//4), (3*width//4, 3*height//4)], fill=sec_color)
        
        # Blocos laterais (pernas/braços)
        draw.rectangle([(0, height//2), (width//4, height)], fill=sec_color)
        draw.rectangle([(3*width//4, height//2), (width, height)], fill=sec_color)
    
    if accent_color:
        # Detalhes/acentos
        acc_color = tuple(int(c * 255) for c in accent_color)
        
        # Faixas de detalhe
        draw.rectangle([(width//3, 0), (2*width//3, height//8)], fill=acc_color)
        draw.rectangle([(width//3, 7*height//8), (2*width//3, height)], fill=acc_color)
    
    # Adiciona ruído/textura sutil para realismo
    pixels = img.load()
    for y in range(height):
        for x in range(width):
            r, g, b = pixels[x, y]
            noise = np.random.uniform(0.95, 1.05)
            pixels[x, y] = (
                int(min(255, r * noise)),
                int(min(255, g * noise)),
                int(min(255, b * noise))
            )
    
    img.save(output_path)
    print(f"✓ Textura criada: {os.path.basename(output_path)}")


def main():
    """Gera texturas para os 4 personagens."""
    textures_dir = os.path.join(os.path.dirname(__file__), 'textures')
    os.makedirs(textures_dir, exist_ok=True)
    
    print("Gerando texturas procedurais para personagens...\n")
    
    # Personagem1.obj (Ch39): Monge - roupa roxa uniforme com tons fechados
    create_character_texture(
        os.path.join(textures_dir, 'Ch39_1001_Diffuse.png'),
        primary_color=(0.42, 0.35, 0.55),    # Roupa roxa mais vibrante
        secondary_color=(0.38, 0.32, 0.50),  # Roxa mais escura (unificada)
        accent_color=(0.28, 0.24, 0.40)      # Detalhes roxos escuros
    )
    
    # Personagem2.obj (Ch15): SWAT - equipamento tático cinza escuro uniforme
    create_character_texture(
        os.path.join(textures_dir, 'Ch15_1001_Diffuse.png'),
        primary_color=(0.26, 0.27, 0.25),    # Cinza tático principal
        secondary_color=(0.20, 0.21, 0.20),  # Cinza mais escuro
        accent_color=(0.15, 0.15, 0.15)      # Preto (botas/equipamento)
    )
    
    # Personagem3.obj (Ch31): Civil - moletom cinza escuro uniforme
    create_character_texture(
        os.path.join(textures_dir, 'Ch31_1001_Diffuse.png'),
        primary_color=(0.38, 0.40, 0.42),    # Moletom cinza médio uniforme
        secondary_color=(0.30, 0.32, 0.34),  # Cinza mais escuro (calça)
        accent_color=(0.22, 0.23, 0.25)      # Detalhes escuros (tênis)
    )
    
    # Untitled.obj (Ch20): Motoqueiro - macacão vermelho brilhante
    create_character_texture(
        os.path.join(textures_dir, 'Ch20_1001_Diffuse.png'),
        primary_color=(0.78, 0.20, 0.18),    # Vermelho brilhante principal
        secondary_color=(0.18, 0.18, 0.20),  # Capacete/detalhes pretos
        accent_color=(0.85, 0.25, 0.22)      # Vermelho mais claro (highlights)
    )
    
    print(f"\n✓ Todas as texturas geradas em: {textures_dir}")
    print("Execute 'python main.py' para ver os personagens com texturas!")


if __name__ == '__main__':
    main()
