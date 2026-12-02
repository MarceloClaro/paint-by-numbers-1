"""Exportação dos resultados da pintura, sem arquivos temporários compartilhados."""

import csv
import io
from xml.sax.saxutils import escape

from PIL import Image

from paleta_artistica import LEITURAS, referencia_proxima


def bytes_imagem(imagem, formato="PNG"):
    buf = io.BytesIO()
    opcoes = {"quality": 95} if formato == "JPEG" else {}
    Image.fromarray(imagem).save(buf, format=formato, **opcoes)
    return buf.getvalue()


def csv_paleta(paleta, largura_cm, altura_cm, total_ml, ml_por_cor=None, leitura_artistica=False):
    buf = io.StringIO(newline="")
    writer = csv.writer(buf, lineterminator="\n")
    colunas = [
        "numero", "nome", "hex", "r", "g", "b", "c", "m", "y", "k",
        "ciano_pct", "magenta_pct", "amarelo_pct", "preto_pct", "branco_pct",
        "tinta_cor_ml", "ml_ciano", "ml_magenta", "ml_amarelo", "ml_preto", "ml_branco",
        "area_percentual", "largura_cm", "altura_cm", "area_cm2", "tinta_total_ml",
        "modo_dosagem", "ml_por_cor",
    ]
    if leitura_artistica:
        colunas.extend(("referencia_artistica", "temas"))
    writer.writerow(colunas)
    for cor in paleta:
        volume, partes = cor.dosagem(total_ml, ml_por_cor)
        linha = [
            cor.numero, cor.nome, cor.hex, *cor.rgb, *cor.cmyk, *cor.mistura, f"{volume:.4f}",
            *(f"{v:.4f}" for v in partes), f"{cor.percentual:.2f}", f"{largura_cm:.2f}",
            f"{altura_cm:.2f}", f"{largura_cm * altura_cm:.2f}", f"{total_ml:.2f}",
            "por_area" if ml_por_cor is None else "por_cor", ml_por_cor,
        ]
        if leitura_artistica:
            ref = referencia_proxima(cor.rgb)
            linha.extend((ref.nome, ref.temas))
        writer.writerow(linha)
    return buf.getvalue().encode("utf-8")


def relatorio_pdf(tela, nome_arquivo, *, largura_cm=None, altura_cm=None, total_ml=None,
                  ml_por_cor=None, leitura_artistica=False):
    """Monta um guia A4 com comparação, molde em página própria e ficha de tintas."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Image as ImagemPDF
    from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    if tela.canvas is None:
        raise ValueError("Gere a tela antes de exportar o relatório.")
    h, w = tela.canvas.shape
    pagina = landscape(A4) if w > h else A4
    margem = 36
    largura = pagina[0] - 2 * margem - 12  # recuo interno do frame do ReportLab
    altura = pagina[1] - 2 * margem - 12
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=pagina, title="Guia de pintura por números",
                            leftMargin=margem, rightMargin=margem, topMargin=margem, bottomMargin=margem)
    estilos = getSampleStyleSheet()
    conteudo = []

    def paragrafo(texto, estilo="BodyText"):
        return Paragraph(escape(texto), estilos[estilo])

    def figura(matriz, caixa_l, caixa_a, *, molde=False):
        img = Image.fromarray(matriz)
        escala = min(caixa_l / img.width, caixa_a / img.height)
        tamanho = (img.width * escala, img.height * escala)
        # Limita o arquivo embutido à resolução de impressão do espaço que ele ocupa.
        img.thumbnail(tuple(max(1, round(v * 300 / 72)) for v in tamanho), Image.Resampling.LANCZOS)
        dados = io.BytesIO()
        if molde:
            img.save(dados, "PNG")
        else:
            img.convert("RGB").save(dados, "JPEG", quality=90)
        dados.seek(0)
        return ImagemPDF(dados, width=tamanho[0], height=tamanho[1])

    conteudo.append(paragrafo("Guia de pintura por números", "Title"))
    conteudo.append(paragrafo(nome_arquivo))
    paleta = tela.palette_data()
    dominante = tela.cor_dominante()
    conteudo.append(paragrafo(f"Imagem gerada com {w} × {h} px e {len(paleta)} cor(es). "
                              f"Cor dominante: nº {dominante.numero}, {dominante.nome} "
                              f"({dominante.percentual:.2f}% da área)."))
    if largura_cm and altura_cm:
        conteudo.append(paragrafo(f"Pintura planejada para {largura_cm:g} × {altura_cm:g} cm."))
    if ml_por_cor is not None:
        total_ml = ml_por_cor * len(paleta)
        conteudo.append(paragrafo(f"Preparo de {ml_por_cor:g} ml por cor. Total de {total_ml:g} ml."))
    elif total_ml is not None:
        conteudo.append(paragrafo(f"Tinta distribuída por área: {total_ml:.2f} ml no total."))
    conteudo.append(Spacer(1, 14))
    lado = largura / 2
    comparacao = Table([
        [paragrafo("Fotografia original", "Heading3"), paragrafo("Referência de cores", "Heading3")],
        [figura(tela.src, lado - 12, altura * .53), figura(tela.quantified_image, lado - 12, altura * .53)],
    ], colWidths=[lado, lado], style=[("VALIGN", (0, 0), (-1, -1), "TOP")])
    conteudo.extend([comparacao, PageBreak(), paragrafo("Tela para pintar", "Heading1"),
                     figura(tela.canvas, largura - 2, altura - 64, molde=True), PageBreak()])

    def tabela(dados, larguras, estilo_extra=()):
        tabela_pdf = Table(dados, colWidths=larguras, repeatRows=1, hAlign="LEFT")
        tabela_pdf.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#214C4A")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F4")]),
            ("LEFTPADDING", (0, 0), (-1, -1), 3),
            ("RIGHTPADDING", (0, 0), (-1, -1), 3),
            *estilo_extra,
        ]))
        return tabela_pdf

    conteudo.append(paragrafo("Paleta e preparo das tintas", "Heading1"))
    conteudo.append(paragrafo("Cada número corresponde à mesma cor na tela e nas camadas."))
    cabecalho = ["Nº", "Cor", "HEX", "Área (%)"]
    proporcoes = [.07, .47, .25, .21]
    if total_ml is not None:
        conteudo.append(paragrafo("Volumes estimados em ml. C = ciano, M = magenta, "
                                  "Y = amarelo, P = preto e B = branco."))
        cabecalho += ["Total", "C", "M", "Y", "P", "B"]
        proporcoes = [.05, .22, .12, .10, .11, .08, .08, .08, .08, .08]
    linhas = [cabecalho]
    amostras = []
    for i, cor in enumerate(paleta, 1):
        linha = [str(cor.numero), cor.nome, cor.hex, f"{cor.percentual:.2f}"]
        if total_ml is not None:
            volume, partes = cor.dosagem(total_ml, ml_por_cor)
            linha.extend(f"{v:.2f}" for v in (volume, *partes))
        linhas.append(linha)
        amostras.append(("LINEBEFORE", (1, i), (1, i), 4, colors.HexColor(cor.hex)))
    conteudo.extend([Spacer(1, 12), tabela(linhas, [largura * p for p in proporcoes], amostras)])

    if leitura_artistica:
        conteudo.extend([PageBreak(), paragrafo("Leitura artística da paleta", "Heading1"),
                         paragrafo("Associações simbólicas do catálogo de Marcelo Claro para o estudo da obra."),
                         Spacer(1, 10)])
        linhas = [["Nº", "Referência do catálogo", "Temas para a composição"]]
        for cor in paleta:
            ref = referencia_proxima(cor.rgb)
            linhas.append([str(cor.numero), paragrafo(ref.nome), paragrafo(ref.temas)])
        conteudo.append(tabela(linhas, [largura * .07, largura * .31, largura * .62]))
        conteudo.append(paragrafo("Leituras do projeto de origem", "Heading3"))
        conteudo.extend(paragrafo(titulo) for titulo in LEITURAS)

    def rodape(pdf, documento):
        pdf.setFont("Helvetica", 8)
        pdf.drawRightString(pagina[0] - margem, 19, f"Pintura por números  |  {documento.page}")

    doc.build(conteudo, onFirstPage=rodape, onLaterPages=rodape)
    return buf.getvalue()
