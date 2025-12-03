# A3 - Computação Gráfica e Realidade Virtual

# Integrantes 
# Diego Sadock Vianna Pereira 
# Erik de Sena Spessatto 
# Silas Tavares Maciel

**IBMR Centro Universitário**  
**UC:** Computação Gráfica e Realidade Virtual  
**Professor:** Rogério Pinheiro de Souza

## 📋 Descrição do Projeto

Cenário virtual 3D desenvolvido com OpenGL avançado em Python, apresentando:

- **Terreno procedural** de 300m x 300m com texturização e névoa atmosférica
- **80+ personagens** distribuídos pelo cenário (suporte para modelos GLB e OBJ)
- **Ciclo dia/noite dinâmico** com sol móvel, cores do céu variáveis e mapeamento de sombras
- **Câmera em primeira pessoa** com controles de movimento (andar, correr, pular) e mouse-look
- **Sistema de sombras** com shadow mapping de alta resolução (4096x4096)
- **Efeitos especiais** incluindo partículas e sistema de teia
# A3 - Computação Gráfica e Realidade Virtual

## ✅ Conformidade com a especificação da tarefa

- Terreno procedural: implementado
   - Terreno de 300m × 300m gerado em `utils/terrain.py`.
   - Textura aplicada ao terreno (arquivo `textures/terrain.jpg`).
   - Névoa (fog) implementada e controlável via parâmetros.

- Personagens (Mixamo → GLB): implementado (adaptado para GLB)
   - O código carrega modelos GLB recursivamente de `models/` e instancia múltiplas cópias.
   - A lógica atual cria até 4 tipos de NPCs (os primeiros 4 GLB encontrados) e configura 20 instâncias por NPC (total 80 NPCs).
   - O jogador é carregado como modelo separado quando houver um GLB/OBJ específico (isso produz 80 NPCs + 1 jogador = 81 personagens, conforme solicitado).

- Sol móvel / ciclo dia-noite: implementado
   - Sol se move Leste (X+) → Oeste (X-) e a cor do céu muda com o horário.
   - Tempo do jogo: 1 minuto real = 1 hora do jogo (configuração no `main.py`).

- Sombras: implementado
   - Shadow mapping com FBO de alta resolução (4096×4096) e controle de debug.

- Câmera em primeira pessoa: implementado
   - Controles de movimento (W/A/S/D), correr (Shift), pular (Space) e mouse-look.

Conclusão: o projeto implementa todos os requisitos funcionais da tarefa. A única mudança em relação ao enunciado original (Mixamo → FBX) é que modelos agora são GLB — o professor autorizou/solicitou isso e o loader suporta GLB via `trimesh`.

## 🔧 Dependências (instalar via `requirements.txt`)
As dependências necessárias estão em `requirements.txt`. Principais pacotes:

```
PyOpenGL>=3.1.0
PyOpenGL_accelerate>=3.1.0
glfw>=2.0.0
numpy>=1.20.0
Pillow>=8.0.0
trimesh>=3.20.0
```

Observação: use um ambiente virtual e instale com `pip install -r requirements.txt`.

## ▶️ Como executar (Windows)

1. Ative o ambiente virtual (se houver):
    ```powershell
    .venv\Scripts\activate
    ```
2. Instale dependências (uma vez):
    ```powershell
    pip install -r requirements.txt
    ```
3. Rode o projeto:
    ```powershell
    python main.py
    ```

## 🗂️ Onde colocar os modelos e texturas (GLB)

- Modelos NPC (recomendado): coloque os `.glb` em qualquer subpasta dentro de `models/`. O carregador procura recursivamente. Exemplo usado no repositório:
   - `models/glb/A3 Extra/GLB models/*.glb`

- Modelo do jogador (opcional, externo): o sistema detecta automaticamente um arquivo de jogador com nomes comuns (`player.glb`, `spidy`, `spider`, etc.) tanto na raiz quanto dentro de `models/`.

- Texturas auxiliares: se o GLB não tiver textura embutida, coloque imagens (`.png/.jpg`) em um diretório `textures/` paralelo ao diretório do modelo, ou em `textures/` raiz. O loader tenta os seguintes locais (em ordem):
   1. Textura embutida no GLB (se houver);
   2. Arquivo com mesmo nome do GLB na mesma pasta;
   3. Pasta `textures/` ascendendo a partir da pasta do GLB (por exemplo, `models/spiderman-2002/.../textures/*.png`);
   4. Pasta global `textures/` (recursiva) procurando por arquivo que contenha o stem do GLB ou palavras-chave como `spider`, `upper`, `lower`.

Isso cobre casos em que modelos e texturas vêm em pacotes com subpastas.

## 🎮 Controles (uso no jogo)

- Movimento: `W/A/S/D`
- Correr: `Shift`
- Pular: `Space`
- Mouse: olhar ao redor
- Alternar 1ª/3ª pessoa: `V`
- Menu: `ESC`
- Debug shadow map: `F2` / `F3` / `F4` / `F5` (ver `main.py` para detalhes)

Observação: os controles também estão documentados no menu em runtime.

## 📦 Empacotamento para entrega (ZIP)

Monte um ZIP contendo exatamente tudo que o avaliador precisa para executar o projeto:

1. Inclua todos os scripts Python (`*.py`) e a pasta `utils/`.
2. Inclua a pasta `shaders/` com todos os arquivos GLSL.
3. Inclua a pasta `models/` com os GLB usados (4 modelos Mixamo convertidos para GLB + modelo do jogador, se houver). Garanta o caminho relativo.
4. Inclua a pasta `textures/` com as texturas necessárias (terreno e texturas de personagem, se não embutidas nos GLB).
5. Inclua `requirements.txt` e `README.md` (com nomes dos integrantes, instruções e bibliotecas necessárias — este arquivo atualizado).
6. Gere um PDF com os nomes dos integrantes, bibliotecas, comando de execução, lista das técnicas usadas (terrain procedural, instancing, shadow mapping, particle systems, etc.) e anexá-lo ao ZIP.

Nome sugerido do ZIP: `A3_<grupo>_nome1_nome2.zip`.

## 🧾 Checklist final (preencha antes de enviar)

- [ ] ZIP contém todos os `*.py`, `shaders/`, `models/`, `textures/`, `requirements.txt`, `README.md` e `PDF` com nomes dos integrantes.
- [ ] Há pelo menos 4 tipos de personagens (GLB) e 20 instâncias de cada no cenário (o jogo atual instancia até 4 modelos e cria 20 instâncias cada).
- [ ] O jogador pode andar, correr e pular e a câmera responde ao mouse.
- [ ] O sol se move e as sombras são renderizadas (verifique F2/F3 debug).
- [ ] Testado em máquina Windows com as dependências instaladas.

## Observações para o avaliador / professor

- Os modelos originais foram convertidos para `GLB` por compatibilidade e pela solicitação do professor — o loader suporta ambos os formatos (GLB e OBJ), mas GLB é o recomendado.

## Integrantes

Adicione os nomes dos integrantes e matriculas no PDF de entrega e no cabeçalho deste README.

---

**Desenvolvido para a disciplina de Computação Gráfica e Realidade Virtual - IBMR**

***Fim do README atualizado***
---
