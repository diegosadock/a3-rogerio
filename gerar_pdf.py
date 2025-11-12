"""
Script para gerar PDF de instruções
Requer: pip install reportlab
"""
try:
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
except ImportError:
    print("Erro: reportlab não está instalado")
    print("Execute: pip install reportlab")
    exit(1)

def criar_pdf():
    """Cria PDF a partir do arquivo de instruções."""
    
    # Configuração do documento
    pdf_file = "INSTRUCOES.pdf"
    doc = SimpleDocTemplate(pdf_file, pagesize=A4,
                            topMargin=0.5*inch, bottomMargin=0.5*inch,
                            leftMargin=0.75*inch, rightMargin=0.75*inch)
    
    # Estilos
    styles = getSampleStyleSheet()
    
    titulo_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=16,
        textColor='#000000',
        spaceAfter=12,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    
    subtitulo_style = ParagraphStyle(
        'CustomSubtitle',
        parent=styles['Heading2'],
        fontSize=14,
        textColor='#000000',
        spaceAfter=10,
        spaceBefore=15,
        fontName='Helvetica-Bold'
    )
    
    texto_style = ParagraphStyle(
        'CustomBody',
        parent=styles['BodyText'],
        fontSize=10,
        textColor='#000000',
        spaceAfter=6,
        fontName='Courier',
        leftIndent=0
    )
    
    # Conteúdo
    story = []
    
    # Lê o arquivo de instruções
    try:
        with open('INSTRUCOES.txt', 'r', encoding='utf-8') as f:
            conteudo = f.read()
    except:
        print("Erro: Arquivo INSTRUCOES.txt não encontrado")
        return
    
    # Processa o conteúdo linha por linha
    linhas = conteudo.split('\n')
    
    for linha in linhas:
        linha = linha.rstrip()
        
        if linha.startswith('===='):
            # Separador - ignora
            continue
        elif not linha:
            # Linha vazia - adiciona espaço
            story.append(Spacer(1, 0.1*inch))
        elif linha.isupper() and len(linha) > 10 and not linha.startswith(' '):
            # Título de seção
            story.append(Paragraph(linha, subtitulo_style))
        else:
            # Texto normal
            # Escapa caracteres especiais do HTML
            linha = linha.replace('&', '&amp;')
            linha = linha.replace('<', '&lt;')
            linha = linha.replace('>', '&gt;')
            story.append(Paragraph(linha, texto_style))
    
    # Gera o PDF
    try:
        doc.build(story)
        print(f"✓ PDF gerado com sucesso: {pdf_file}")
        print("\nAbra o arquivo INSTRUCOES.pdf para visualizar.")
    except Exception as e:
        print(f"✗ Erro ao gerar PDF: {e}")

if __name__ == '__main__':
    print("Gerando PDF de instruções...")
    print()
    criar_pdf()
