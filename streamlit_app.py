#!/usr/bin/env python3
"""Aplicativo Streamlit para gerar pintura por números com paleta identificada."""

import hashlib
import io
import math
from pathlib import Path

import cv2
import numpy as np
import streamlit as st
from PIL import Image, ImageOps, UnidentifiedImageError

from canvas import Canvas
from exportacao import bytes_imagem, csv_paleta, relatorio_pdf
from paleta_artistica import LEITURAS, referencia_proxima


def previa(imagem, max_lado=1200):
    h, w = imagem.shape[:2]
    escala = max_lado / max(h, w)
    if escala >= 1:
        return imagem
    return cv2.resize(imagem, (max(1, round(w * escala)), max(1, round(h * escala))),
                      interpolation=cv2.INTER_AREA)


def abrir_imagem(dados):
    with Image.open(io.BytesIO(dados)) as original:
        resolucao = original.info.get("dpi")
        dpi_origem = None
        if isinstance(resolucao, (list, tuple)) and len(resolucao) == 2:
            x, y = map(float, resolucao)
            if math.isfinite(x) and math.isfinite(y) and min(x, y) > 0:
                dpi_origem = (y, x) if original.getexif().get(274) in (5, 6, 7, 8) else (x, y)
        imagem = ImageOps.exif_transpose(original).convert("RGB")
        return np.asarray(imagem), dpi_origem


st.set_page_config(page_title="Pintura por Números", page_icon="🎨", layout="wide")
st.title("Pintura por Números")
st.caption("Transforme uma imagem em um molde numerado e prepare as tintas com a paleta de cores.")

with st.sidebar:
    st.header("Configurações")
    arquivo = st.file_uploader("Imagem de entrada", type=["jpg", "jpeg", "png", "webp"])
    nb_cores = st.slider("Número de cores", 1, 100, 12)

imagem = None
dpi_origem = None
if arquivo is not None:
    dados = arquivo.getvalue()
    try:
        imagem, dpi_origem = abrir_imagem(dados)
    except (OSError, ValueError, TypeError, UnidentifiedImageError, Image.DecompressionBombError):
        st.session_state.pop("pintura", None)
        st.session_state.pop("pdf_pintura", None)
        st.error("Não foi possível ler a imagem. Envie um arquivo JPG, PNG ou WebP válido.")
        st.stop()

with st.sidebar:
    st.subheader("Dimensões físicas da tela")
    manter_proporcao = st.checkbox("Manter proporção da imagem", value=True)
    largura_cm = st.number_input("Largura (cm)", 10.0, 500.0, 120.0, step=1.0)
    if manter_proporcao:
        altura_cm = 90.0 if imagem is None else largura_cm * imagem.shape[0] / imagem.shape[1]
        if altura_cm > 500:
            altura_cm = 500.0
            largura_cm = altura_cm * imagem.shape[1] / imagem.shape[0]
            st.caption(f"Largura ajustada para {largura_cm:.2f} cm para respeitar a altura máxima de 500 cm.")
        st.write(f"Altura proporcional: **{altura_cm:.2f} cm**")
    else:
        altura_cm = st.number_input("Altura (cm)", 10.0, 500.0, 90.0, step=1.0)

    modo_saida = st.radio("Resolução da imagem gerada", ["Calcular por DPI", "Definir em pixels"])
    dpi = None
    if modo_saida == "Definir em pixels":
        tamanho_px = st.slider("Maior lado (px)", 300, 8000, 800, step=50)
    else:
        dpi = st.select_slider("Resolução de saída (DPI)", options=[72, 96, 150, 200, 300], value=150)
        solicitado = round(max(largura_cm, altura_cm) * dpi / 2.54)
        tamanho_px = max(500, min(8000, solicitado))
        if tamanho_px != solicitado:
            st.caption(f"O tamanho de {solicitado} px foi ajustado para {tamanho_px} px.")
    st.caption(f"A imagem conserva a proporção original. Maior lado da saída: {tamanho_px} px.")

    st.subheader("Preparo da tinta acrílica")
    modo_tinta = st.radio("Dosagem", ["Distribuir pela área", "Volume fixo por cor"])
    ml_por_cor = None
    area_cm2 = largura_cm * altura_cm
    if modo_tinta == "Volume fixo por cor":
        ml_por_cor = st.number_input("Volume de cada cor (ml)", 1.0, 1000.0, 50.0, step=1.0)
        total_ml = None
    else:
        cobertura = st.number_input("Cobertura acrílica (ml/m² por demão)", 50.0, 500.0, 150.0, step=10.0)
        demaos = st.number_input("Número de demãos", 1, 5, 1, step=1)
        total_ml = area_cm2 / 10000 * cobertura * demaos
        st.write(f"Tinta estimada: **{total_ml:.1f} ml**")
    st.caption(f"Área da tela: {area_cm2 / 10000:.3f} m².")
    leitura = st.checkbox("Incluir leitura artística das cores", value=False)
    gerar = st.button("Gerar pintura por números", type="primary", disabled=imagem is None)

if imagem is None:
    st.session_state.pop("pintura", None)
    st.session_state.pop("pdf_pintura", None)
    st.info("Carregue uma imagem na barra lateral para começar.")
    st.stop()

original, resultado = st.columns(2)
with original:
    st.subheader("Imagem original")
    st.image(previa(imagem))
    h, w = imagem.shape[:2]
    if dpi_origem:
        dx, dy = dpi_origem
        st.caption(f"{w} × {h} px · DPI de origem: {dx:g} × {dy:g} · "
                   f"Cada pixel mede {25.4 / dx:.3f} × {25.4 / dy:.3f} mm segundo o arquivo.")
    else:
        st.caption(f"{w} × {h} px · O arquivo não informa o DPI.")

chave = (hashlib.sha256(dados).digest(), nb_cores, tamanho_px)
registro = st.session_state.get("pintura")
if registro is None or registro[0] != chave:
    st.session_state.pop("pintura", None)
    st.session_state.pop("pdf_pintura", None)
    if not gerar:
        st.info("Clique em **Gerar pintura por números** para aplicar estas configurações.")
        st.stop()
    with st.spinner("Gerando a tela e identificando as cores..."):
        tela = Canvas(imagem, nb_cores, save=False, pixel_size=tamanho_px)
        tela.generate()
    st.session_state["pintura"] = (chave, tela)
else:
    tela = registro[1]

paleta = tela.palette_data()
if ml_por_cor is not None:
    total_ml = ml_por_cor * len(paleta)
    st.sidebar.write(f"Total a preparar: **{total_ml:g} ml** para {len(paleta)} cor(es).")
with resultado:
    st.subheader("Imagem quantizada")
    st.image(previa(tela.quantified_image))
    h, w = tela.canvas.shape
    st.caption(f"Saída: {w} × {h} px · {len(paleta)} cor(es) na pintura.")

st.subheader("Tela para pintar")
st.image(previa(tela.canvas), clamp=True)
st.subheader("Paleta de cores identificada")
dominante = tela.cor_dominante()
st.write(f"Cor dominante: **nº {dominante.numero} · {dominante.nome}** "
         f"({dominante.percentual:.2f}% da imagem).")
st.caption(f"Tela de {largura_cm:.2f} × {altura_cm:.2f} cm · {total_ml:.2f} ml de tinta. "
           "As misturas de ciano, magenta, amarelo, preto e branco são aproximações para pintura manual.")
linhas = []
for cor in paleta:
    volume, partes = cor.dosagem(total_ml, ml_por_cor)
    linha = {
        "Nº": cor.numero, "Cor": cor.nome, "HEX": cor.hex, "RGB": ", ".join(map(str, cor.rgb)),
        "CMYK (%)": ", ".join(f"{v:.0f}" for v in cor.cmyk),
        "Mistura C,M,Y,P,B (%)": ", ".join(f"{v:.1f}" for v in cor.mistura),
        "Tinta cor (ml)": round(volume, 2), "Área (%)": round(cor.percentual, 2),
    }
    linha.update({f"ml {nome}": round(v, 2) for nome, v in zip(("Ciano", "Magenta", "Amarelo", "Preto", "Branco"), partes)})
    linhas.append(linha)
st.dataframe(linhas, hide_index=True)

with st.expander("Amostras de tinta por número"):
    colunas_cores = st.columns(min(4, len(paleta)))
    for i, cor in enumerate(paleta):
        volume, _ = cor.dosagem(total_ml, ml_por_cor)
        amostra = np.full((60, 140, 3), cor.rgb, dtype=np.uint8)
        colunas_cores[i % len(colunas_cores)].image(
            amostra, caption=f"{cor.numero}. {cor.nome} · {cor.hex} · {volume:.1f} ml",
        )

if leitura:
    st.subheader("Leitura artística da paleta")
    ref_dominante = referencia_proxima(dominante.rgb)
    st.write(f"No catálogo de Marcelo Claro, a cor dominante se aproxima de **{ref_dominante.nome}**. "
             f"{ref_dominante.temas}")
    st.caption("As associações de inspiração junguiana servem como pistas para interpretar a composição.")
    with st.expander("Temas por cor e leituras do projeto de origem"):
        for cor in paleta:
            ref = referencia_proxima(cor.rgb)
            st.write(f"**{cor.numero}. {ref.nome}** — {ref.temas}")
        st.markdown("\n".join(f"- {titulo}" for titulo in LEITURAS))

paleta_bgr = tela.display_colormap(total_ml, largura_cm, altura_cm, dpi, ml_por_cor=ml_por_cor)
paleta_rgb = cv2.cvtColor(paleta_bgr, cv2.COLOR_BGR2RGB)
st.subheader("Mapa de paleta (imagem)")
st.image(paleta_rgb)

st.subheader("Downloads")
prefixo = "".join(c if c.isalnum() or c in "-_" else "_" for c in Path(arquivo.name).stem) or "imagem"
formato = st.radio("Formato da tela e da imagem quantizada", ["PNG", "JPEG"], horizontal=True)
ext = "png" if formato == "PNG" else "jpg"
mime = "image/png" if formato == "PNG" else "image/jpeg"
d1, d2, d3, d4 = st.columns(4)
d1.download_button(f"Baixar tela ({formato})", bytes_imagem(tela.canvas, formato),
                   f"{prefixo}-tela.{ext}", mime)
d2.download_button(f"Baixar quantizada ({formato})", bytes_imagem(tela.quantified_image, formato),
                   f"{prefixo}-quantizada.{ext}", mime)
d3.download_button("Baixar paleta (PNG)", bytes_imagem(paleta_rgb), f"{prefixo}-paleta.png", "image/png")
d4.download_button("Baixar paleta (CSV)", csv_paleta(paleta, largura_cm, altura_cm, total_ml, ml_por_cor, leitura),
                   f"{prefixo}-paleta.csv", "text/csv")

chave_pdf = (chave, arquivo.name, largura_cm, altura_cm, total_ml, ml_por_cor, leitura)
pdf = st.session_state.get("pdf_pintura")
if pdf is None or pdf[0] != chave_pdf:
    st.session_state.pop("pdf_pintura", None)
    if st.button("Preparar relatório PDF"):
        with st.spinner("Montando o guia A4..."):
            conteudo = relatorio_pdf(tela, arquivo.name, largura_cm=largura_cm, altura_cm=altura_cm,
                                     total_ml=total_ml, ml_por_cor=ml_por_cor, leitura_artistica=leitura)
            pdf = (chave_pdf, conteudo)
            st.session_state["pdf_pintura"] = pdf
if pdf is not None and pdf[0] == chave_pdf:
    st.download_button("Baixar relatório (PDF)", pdf[1], f"{prefixo}-guia.pdf", "application/pdf")

st.subheader("Camadas separadas por cor")
nomes = {0: "Todas as camadas", **{cor.numero: f"{cor.numero}. {cor.nome} ({cor.hex})" for cor in paleta}}
numero = st.selectbox("Camada para visualizar e baixar", list(nomes), index=1, format_func=nomes.get)
colunas = st.columns(3) if numero == 0 else [st.container()]
for i, camada in enumerate(tela.color_layers(largura_cm=largura_cm, altura_cm=altura_cm,
                                            incluir_svg=True, numero=numero or None)):
    n = camada["numero"]
    with colunas[i % len(colunas)]:
        st.image(previa(camada["imagem"], 800), caption=f"Camada {n} · {camada['nome']} · {camada['hex']}")
        st.download_button(f"PNG {n}", bytes_imagem(camada["imagem"]), f"{prefixo}-camada-{n:02d}.png",
                           "image/png", key=f"dl_camada_png_{n}")
        st.download_button(f"SVG {n}", camada["svg"].encode(), f"{prefixo}-camada-{n:02d}.svg",
                           "image/svg+xml", key=f"dl_camada_svg_{n}")
