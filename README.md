# A3 - Computação Gráfica e Realidade Virtual

Projeto de cenário virtual 3D utilizando OpenGL Avançado desenvolvido para a disciplina de Computação Gráfica e Realidade Virtual do IBMR Centro Universitário.

## 🎮 Características

- **Terreno procedural** de 300m x 300m com textura
- **80 personagens** (4 modelos × 20 instâncias cada)
- **Sistema dia/noite** com sol móvel (1 min real = 1 hora no jogo)
- **Shadow mapping** em tempo real
- **Fog** atmosférico
- **Câmera em primeira pessoa** com corrida e pulo
- **OpenGL 3.3 Core Profile**

## 📋 Requisitos

- Python 3.7 ou superior
- PyOpenGL
- GLFW
- NumPy
- Pillow

## 🚀 Instalação

```bash
pip install -r requirements.txt
```

## ▶️ Como Executar

```bash
python main.py
```

## 🎮 Controles

| Tecla | Ação |
|-------|------|
| W, A, S, D | Movimentação |
| Shift | Correr |
| Espaço | Pular |
| Mouse | Olhar ao redor |
| ESC | Sair |

## 📁 Estrutura do Projeto

```
a3-rogerio/
├── main.py              # Script principal
├── requirements.txt     # Dependências
├── shaders/            # Shaders GLSL
├── utils/              # Módulos Python
├── models/             # Modelos 3D (.obj)
└── textures/           # Texturas
```

## 🎓 Desenvolvido por

[ADICIONAR NOMES DOS INTEGRANTES]

## 👨‍🏫 Professor

Rogério Pinheiro de Souza

## 🏫 Instituição

IBMR Centro Universitário - Campus Barra
