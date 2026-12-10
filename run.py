#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CLI para gerar pintura por números."""

from __future__ import annotations

import argparse
import math
import os
from pathlib import Path

from canvas import Canvas
from exportacao import relatorio_pdf
from paleta_artistica import referencia_proxima


def str_para_bool(valor: str) -> bool:
    return str(valor).lower() in {"1", "true", "t", "sim", "s", "yes", "y"}


def main():
    parser = argparse.ArgumentParser(description="Gera uma tela de pintura por números a partir de uma imagem.")
    parser.add_argument("caminho", help="Caminho da imagem de entrada")
    parser.add_argument("cores", type=int, help="Número de cores (ex.: 10 a 20)")
    parser.add_argument("--plot", default="false", help="Mostrar gráficos (true/false)")
    parser.add_argument("--salvar", default="true", help="Salvar resultados (true/false)")
    parser.add_argument("--tamanho", type=int, default=4000, help="Maior dimensão da saída em pixels (padrão: 4000)")
    parser.add_argument("--saida", default="./outputs", help="Pasta de saída")
    parser.add_argument("--largura-cm", type=float, default=None, help="Largura física da pintura em cm (até 500)")
    parser.add_argument("--altura-cm", type=float, default=None, help="Altura física da pintura em cm (até 500)")
    tinta = parser.add_mutually_exclusive_group()
    tinta.add_argument("--tinta-ml", type=float, help="Tinta total a distribuir pela área de cada cor")
    tinta.add_argument("--ml-por-cor", type=float, help="Volume fixo em ml para cada cor presente na pintura")
    parser.add_argument("--pdf", action="store_true", help="Gravar também o guia A4 na pasta de saída")
    parser.add_argument("--leitura-artistica", action="store_true", help="Incluir temas do catálogo de Marcelo Claro")
    parser.add_argument("--dpi", type=int, default=150, help="Resolução para cálculo de dimensão em px (padrão: 150)")
    parser.add_argument("--cobertura-ml-m2", type=float, default=150.0, help="Cobertura acrílica ml/m² por demão (padrão: 150)")
    parser.add_argument("--demoas", type=int, default=1, help="Número de demãos (padrão: 1)")
    args = parser.parse_args()
    if args.ml_por_cor is not None and (not math.isfinite(args.ml_por_cor) or args.ml_por_cor <= 0):
        parser.error("--ml-por-cor precisa ser um número positivo e finito")

    pixel_size = args.tamanho
    # Se dimensões físicas forem informadas, calcula pixels pela DPI
    if args.largura_cm or args.altura_cm:
        # altura pode ser calculada depois; usa largura como base se disponível
        base_cm = args.largura_cm or args.altura_cm
        if base_cm:
            pixel_size = max(500, min(8000, round(float(base_cm) / 2.54 * int(args.dpi))))
            # se ambas informadas, usa a maior dimensão
            if args.largura_cm and args.altura_cm:
                pixel_size = max(500, min(8000, round(max(args.largura_cm, args.altura_cm) / 2.54 * int(args.dpi))))

    tela = Canvas(
        os.path.abspath(args.caminho),
        args.cores,
        plot=str_para_bool(args.plot),
        save=str_para_bool(args.salvar),
        pixel_size=pixel_size,
        output_dir=args.saida,
    )
    tela.generate()
    largura_cm = args.largura_cm
    altura_cm = args.altura_cm
    if largura_cm and not altura_cm and tela.quantified_image is not None:
        h, w = tela.quantified_image.shape[:2]
        altura_cm = largura_cm * h / max(1, w)
    if altura_cm and not largura_cm and tela.quantified_image is not None:
        h, w = tela.quantified_image.shape[:2]
        largura_cm = altura_cm * w / max(1, h)
    tinta_ml = args.tinta_ml
    if args.ml_por_cor is not None:
        tinta_ml = args.ml_por_cor * len(tela.palette_data())
    elif tinta_ml is None and largura_cm and altura_cm:
        tinta_ml = (largura_cm * altura_cm / 10000.0) * args.cobertura_ml_m2 * max(1, args.demoas)
    tela.display_colormap(total_ml=tinta_ml, largura_cm=largura_cm, altura_cm=altura_cm,
                          dpi=args.dpi, ml_por_cor=args.ml_por_cor)
    if args.pdf:
        dados = relatorio_pdf(tela, Path(args.caminho).name, largura_cm=largura_cm, altura_cm=altura_cm,
                              total_ml=tinta_ml, ml_por_cor=args.ml_por_cor, leitura_artistica=args.leitura_artistica)
        destino = Path(args.saida) / f"{tela.namefile}-guia.pdf"
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(dados)
    if tela.save or args.pdf:
        print(f"Concluído. Arquivos salvos em: {os.path.abspath(args.saida)}")
    if largura_cm and altura_cm:
        print(f"Dimensão física: {largura_cm:.1f} x {altura_cm:.1f} cm | Área: {largura_cm*altura_cm:.0f} cm²")
    if tinta_ml:
        print(f"Tinta total estimada: {tinta_ml:.1f} ml")
    hpx, wpx = tela.canvas.shape
    print(f"Imagem gerada: {wpx} x {hpx} px")
    dominante = tela.cor_dominante()
    print(f"Cor dominante: nº {dominante.numero}, {dominante.nome} ({dominante.percentual:.2f}% da área)")
    for cor in tela.palette_data():
        m = cor.mistura
        ml_txt = ""
        if tinta_ml is not None:
            ml_cor, ml_parts = cor.dosagem(tinta_ml, args.ml_por_cor)
            ml_txt = f" Tinta {ml_cor:.2f}ml [C:{ml_parts[0]:.2f} M:{ml_parts[1]:.2f} Y:{ml_parts[2]:.2f} P:{ml_parts[3]:.2f} B:{ml_parts[4]:.2f}]"
        print(f"{cor.numero:>2}. {cor.nome:<18} {cor.hex} RGB{cor.rgb} CMYK{cor.cmyk} Mistura(C,M,Y,P,B){m}{ml_txt} Área {cor.percentual:.1f}%")
        if args.leitura_artistica:
            ref = referencia_proxima(cor.rgb)
            print(f"    Referência artística: {ref.nome}. {ref.temas}")


if __name__ == "__main__":
    main()
