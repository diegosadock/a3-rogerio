import os

BASE_DIR = os.path.dirname(__file__)
PDF_PATH = os.path.join(BASE_DIR, "relatorio_a3.pdf")

lines = [
    "Projeto A3 - Relatorio Tecnico",
    "",
    "Integrantes: <preencher nomes aqui>",
    "",
    "Bibliotecas Python Necessarias:",
    "- PyOpenGL 3.1 ou superior",
    "- PyOpenGL_accelerate",
    "- glfw",
    "- numpy",
    "- Pillow",
    "",
    "Script Inicial:",
    "- python main.py",
    "",
    "Tecnicas Utilizadas:",
    "- Terreno procedural 300m x 300m com textura e altura via FBM",
    "- Instanced rendering com 4 modelos Mixamo (OBJ) x 20 instancias",
    "- Luz direcional dinamica simulando o sol com ciclo dia/noite",
    "- Shadow mapping 4096 com PCF",
    "- Fog exponencial dependente da cor do ceu",
    "- Sistema de particulas e efeitos atmosfericos",
    "",
    "Orientacoes de Uso:",
    "- W A S D: mover",
    "- Shift: correr",
    "- Espaco: pular",
    "- Mouse: olhar",
    "- ESC: menu/sair",
    "",
    "Observacoes:",
    "- Cada minuto real avanca 1 hora no mundo",
    "- Modelos Mixamo convertidos para OBJ",
    "- Requer suporte a OpenGL 3.3 Core Profile",
]

# Helper to escape parentheses in PDF text strings

def escape_pdf_text(s: str) -> str:
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

content_lines = []
y = 780
line_height = 16
for line in lines:
    safe = escape_pdf_text(line)
    content_lines.append(f"BT /F1 12 Tf 72 {y} Td ({safe}) Tj ET")
    y -= line_height

stream = "\n".join(content_lines).encode("latin-1")
stream_length = len(stream)

objects = [
    b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
    b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
    b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n",
    f"4 0 obj\n<< /Length {stream_length} >>\nstream\n".encode("latin-1") + stream + b"\nendstream\nendobj\n",
    b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
]

header = b"%PDF-1.4\n"
offsets = [0]  # object 0 is free
current_offset = len(header)
parts = [header]

for obj in objects:
    offsets.append(current_offset)
    parts.append(obj)
    current_offset += len(obj)

xref_start = current_offset

xref_entries = [b"0000000000 65535 f \n"]
for off in offsets[1:]:
    xref_entries.append(f"{off:010d} 00000 n \n".encode("latin-1"))

xref_table = b"xref\n0 %d\n" % (len(offsets)) + b"".join(xref_entries)
trailer = b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%EOF\n" % (len(offsets), xref_start)

parts.extend([xref_table, trailer])

with open(PDF_PATH, "wb") as f:
    for part in parts:
        f.write(part)

print(f"PDF gerado em {PDF_PATH}")
