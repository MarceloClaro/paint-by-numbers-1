#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Geração de tela de pintura por números a partir de uma imagem."""

from __future__ import annotations

import os

import cv2
import numpy as np


# Paleta de referência para identificação por nome (PT-BR).
CORES_REFERENCIA: list[tuple[str, tuple[int, int, int]]] = [
    ("Preto", (0, 0, 0)),
    ("Branco", (255, 255, 255)),
    ("Cinza Escuro", (64, 64, 64)),
    ("Cinza", (128, 128, 128)),
    ("Cinza Claro", (192, 192, 192)),
    ("Cinza Quente", (112, 102, 96)),
    ("Vermelho", (220, 20, 60)),
    ("Vermelho Escuro", (139, 0, 0)),
    ("Vermelho Tijolo", (178, 34, 34)),
    ("Bordô", (128, 0, 32)),
    ("Rosa", (255, 105, 180)),
    ("Rosa Claro", (255, 182, 193)),
    ("Rosa Antigo", (188, 143, 143)),
    ("Salmão", (250, 128, 114)),
    ("Coral", (255, 127, 80)),
    ("Laranja", (255, 140, 0)),
    ("Laranja Escuro", (255, 69, 0)),
    ("Pêssego", (255, 218, 185)),
    ("Amarelo", (255, 215, 0)),
    ("Amarelo Claro", (255, 255, 153)),
    ("Amarelo Mostarda", (204, 153, 0)),
    ("Ocre", (204, 119, 34)),
    ("Bege", (245, 245, 220)),
    ("Areia", (194, 178, 128)),
    ("Creme", (255, 253, 208)),
    ("Marrom", (139, 69, 19)),
    ("Marrom Escuro", (101, 67, 33)),
    ("Marrom Claro", (205, 133, 63)),
    ("Marrom Avermelhado", (150, 75, 0)),
    ("Terracota", (180, 90, 60)),
    ("Caramelo", (175, 110, 60)),
    ("Verde", (34, 139, 34)),
    ("Verde Escuro", (0, 100, 0)),
    ("Verde Claro", (144, 238, 144)),
    ("Verde Oliva", (128, 128, 0)),
    ("Verde Musgo", (85, 107, 47)),
    ("Verde Sálvia", (120, 140, 100)),
    ("Verde Floresta", (34, 85, 34)),
    ("Verde Água", (64, 224, 208)),
    ("Turquesa", (0, 206, 209)),
    ("Ciano", (0, 255, 255)),
    ("Azul", (30, 144, 255)),
    ("Azul Escuro", (0, 0, 139)),
    ("Azul Marinho", (25, 25, 112)),
    ("Azul Claro", (173, 216, 230)),
    ("Azul Acinzentado", (112, 128, 144)),
    ("Azul Petróleo", (0, 95, 106)),
    ("Roxo", (128, 0, 128)),
    ("Violeta", (138, 43, 226)),
    ("Lilás", (200, 162, 200)),
    ("Magenta", (255, 0, 255)),
    ("Índigo", (75, 0, 130)),
    ("Dourado", (212, 175, 55)),
    ("Prata", (176, 176, 176)),
    ("Bronze", (205, 127, 50)),
    ("Pele Clara", (255, 224, 196)),
    ("Pele Média", (210, 160, 120)),
    ("Pele Escura", (140, 90, 60)),
]


class CorIdentificada:
    """Informações identificadas de uma cor da paleta."""

    __slots__ = ("numero", "nome", "rgb", "hex", "cmyk", "mistura", "percentual")

    def __init__(self, numero: int, nome: str, rgb: tuple[int, int, int], hex: str,
                 cmyk: tuple[float, float, float, float],
                 mistura: tuple[float, float, float, float, float],
                 percentual: float):
        self.numero = numero
        self.nome = nome
        self.rgb = rgb
        self.hex = hex
        self.cmyk = cmyk
        self.mistura = mistura
        self.percentual = percentual

    def __repr__(self):
        return (f"CorIdentificada(numero={self.numero!r}, nome={self.nome!r}, rgb={self.rgb!r}, "
                f"hex={self.hex!r}, cmyk={self.cmyk!r}, mistura={self.mistura!r}, percentual={self.percentual!r})")

    def dosagem(self, total_ml: float = 0.0, ml_por_cor: float | None = None):
        """Volume da cor e dos cinco componentes, na ordem C, M, Y, preto e branco."""
        volume = total_ml * self.percentual / 100 if ml_por_cor is None else ml_por_cor
        # Os percentuais exibidos têm uma casa decimal e podem somar 99,9 ou 100,1.
        soma = sum(self.mistura)
        return volume, tuple(volume * parte / soma for parte in self.mistura)

    def __eq__(self, other):
        if not isinstance(other, CorIdentificada):
            return NotImplemented
        return self.__dict__ if False else (
            self.numero, self.nome, self.rgb, self.hex, self.cmyk, self.mistura, self.percentual
        ) == (other.numero, other.nome, other.rgb, other.hex, other.cmyk, other.mistura, other.percentual)


def rgb_para_hex(rgb: tuple[int, int, int]) -> str:
    return "#{:02X}{:02X}{:02X}".format(*rgb)


def rgb_para_cmyk(rgb: tuple[int, int, int]) -> tuple[float, float, float, float]:
    r, g, b = [c / 255.0 for c in rgb]
    k = 1 - max(r, g, b)
    if k >= 1.0 - 1e-9:
        return 0.0, 0.0, 0.0, 100.0
    c = (1 - r - k) / (1 - k)
    m = (1 - g - k) / (1 - k)
    y = (1 - b - k) / (1 - k)
    return round(c * 100, 1), round(m * 100, 1), round(y * 100, 1), round(k * 100, 1)


def rgb_para_mistura_pintura(rgb: tuple[int, int, int]) -> tuple[float, float, float, float, float]:
    """Mistura heurística para pintura manual: Ciano, Magenta, Amarelo, Preto, Branco (%)."""
    r, g, b = [max(0.0, min(1.0, c / 255.0)) for c in rgb]
    branco = min(r, g, b)
    # Remove componente branco e calcula CMYK no restante
    c, m, y, k = rgb_para_cmyk(rgb)
    # Distribui: branco ocupa branco*100 do total; restante proporcional ao CMYK
    branco_pct = branco * 100.0
    restante = 100.0 - branco_pct
    soma = c + m + y + k
    if soma <= 1e-9:
        return 0.0, 0.0, 0.0, 0.0, 100.0
    c_pct = restante * c / soma
    m_pct = restante * m / soma
    y_pct = restante * y / soma
    k_pct = restante * k / soma
    vals = [c_pct, m_pct, y_pct, k_pct, branco_pct]
    # normaliza para somar 100
    total = sum(vals)
    if total > 1e-9:
        vals = [v * 100.0 / total for v in vals]
    return tuple(round(v, 1) for v in vals)  # type: ignore


def nome_cor_proxima(rgb: tuple[int, int, int]) -> str:
    melhor_nome = "Cor personalizada"
    melhor_dist = float("inf")
    r, g, b = rgb
    for nome, (rr, gg, bb) in CORES_REFERENCIA:
        dist = (r - rr) ** 2 + (g - gg) ** 2 + (b - bb) ** 2
        if dist < melhor_dist:
            melhor_dist = dist
            melhor_nome = nome
    return melhor_nome


class Canvas:
    """Cria uma tela de pintura por números a partir de uma imagem."""

    def __init__(
        self,
        origem,
        nb_color: int,
        plot: bool = False,
        save: bool = True,
        pixel_size: int = 4000,
        output_dir: str = "./outputs",
    ):
        if isinstance(origem, str):
            self.path = origem
            self.namefile = os.path.splitext(os.path.basename(origem))[0]
            img = cv2.imread(origem)
            if img is None:
                raise FileNotFoundError(f"Não foi possível ler a imagem: {origem}")
            self.src = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        else:
            self.path = None
            self.namefile = "imagem"
            self.src = np.asarray(origem)
            if self.src.ndim == 2:
                self.src = cv2.cvtColor(self.src, cv2.COLOR_GRAY2RGB)
            elif self.src.shape[2] == 4:
                self.src = cv2.cvtColor(self.src, cv2.COLOR_RGBA2RGB)

        self.nb_color = max(1, int(nb_color))
        self.plot = bool(plot)
        self.save = bool(save)
        self.tar_width = max(100, int(pixel_size))
        self.output_dir = output_dir
        self.colormap: list[tuple[int, int, int]] = []
        self.palette: list[CorIdentificada] = []
        self.quantified_image: np.ndarray | None = None
        self.canvas: np.ndarray | None = None

    def generate(self):
        im_source = self.resize()
        clean_img = self.cleaning(im_source)
        q8, colors = self.quantification(clean_img)
        canvas = np.full(q8.shape[:2], 255, dtype=np.uint8)
        total_pixels = q8.shape[0] * q8.shape[1]
        self.colormap = []
        self.palette = []

        for color in colors:
            rgb = tuple(map(int, color))
            if rgb in self.colormap:
                continue
            mask = self._mask_for_color(q8, rgb)
            pixels = cv2.countNonZero(mask)
            if not pixels:
                continue
            self.colormap.append(rgb)
            numero = len(self.colormap)
            self.palette.append(
                CorIdentificada(
                    numero=numero,
                    nome=nome_cor_proxima(rgb),
                    rgb=rgb,
                    hex=rgb_para_hex(rgb),
                    cmyk=rgb_para_cmyk(rgb),
                    mistura=rgb_para_mistura_pintura(rgb),
                    percentual=100.0 * pixels / total_pixels,
                )
            )

            contornos, rotulos = self._geometria(mask, numero, True)
            for contorno in contornos:
                _, _, largura, altura = cv2.boundingRect(contorno)
                if min(largura, altura) >= 10 and cv2.contourArea(contorno) >= 100:
                    cv2.drawContours(canvas, [contorno], -1, 0, 1)
            for x, y, escala in rotulos:
                cv2.putText(canvas, str(numero), (x, y), cv2.FONT_HERSHEY_SIMPLEX, escala, 0, 1, cv2.LINE_AA)

        self.quantified_image = q8
        self.canvas = canvas

        if self.plot:
            self.plot_figure(self.quantified_image, "Resultado esperado")
            self.plot_figure(canvas, "Tela para pintar")

        if self.save:
            self._ensure_output_dir()
            cv2.imwrite(
                os.path.join(self.output_dir, f"{self.namefile}-resultado.png"),
                cv2.cvtColor(self.quantified_image, cv2.COLOR_RGB2BGR),
            )
            cv2.imwrite(os.path.join(self.output_dir, f"{self.namefile}-tela.png"), canvas)

        return canvas

    def _ensure_output_dir(self):
        os.makedirs(self.output_dir, exist_ok=True)

    @staticmethod
    def _geometria(mask, numero, incluir_numeros):
        contornos, hierarquia = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        rotulos = []
        if not incluir_numeros:
            return contornos, rotulos

        for i, contorno in enumerate(contornos):
            # Um buraco pertence a outra cor e não recebe um segundo rótulo.
            if hierarquia[0, i, 3] != -1 or cv2.contourArea(contorno) < 100:
                continue
            x, y, w, h = cv2.boundingRect(contorno)
            if min(w, h) < 10:
                continue
            regiao = np.zeros((h + 2, w + 2), dtype=np.uint8)
            cv2.drawContours(regiao, contornos, i, 255, cv2.FILLED, hierarchy=hierarquia,
                             maxLevel=1, offset=(1 - x, 1 - y))
            regiao[1:-1, 1:-1] &= mask[y:y + h, x:x + w]
            distancia = cv2.distanceTransform(regiao, cv2.DIST_L2, 3)
            for escala in (0.45, 0.32):
                (tw, th), _ = cv2.getTextSize(str(numero), cv2.FONT_HERSHEY_SIMPLEX, escala, 1)
                # A caixa dos algarismos e sua margem precisam caber inteiras na região.
                caixa = np.ones((th + 4, tw + 4), dtype=np.uint8)
                candidatos = cv2.erode(regiao, caixa, borderType=cv2.BORDER_CONSTANT, borderValue=0)
                if cv2.countNonZero(candidatos):
                    cx, cy = cv2.minMaxLoc(distancia, mask=candidatos)[3]
                    rotulos.append((x - 1 + cx - tw // 2, y - 1 + cy + th - th // 2, escala))
                    break
        return contornos, rotulos

    def resize(self):
        (height, width) = self.src.shape[:2]
        if height > width:
            dim = (max(1, int(width * self.tar_width / float(height))), self.tar_width)
        else:
            dim = (self.tar_width, max(1, int(height * self.tar_width / float(width))))
        return cv2.resize(self.src, dim, interpolation=cv2.INTER_AREA)

    def cleaning(self, picture):
        clean_pic = cv2.fastNlMeansDenoisingColored(picture, None, 10, 10, 7, 21)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (8, 8))
        clean_pic = cv2.morphologyEx(clean_pic, cv2.MORPH_OPEN, kernel, borderType=cv2.BORDER_REPLICATE)
        clean_pic = cv2.morphologyEx(clean_pic, cv2.MORPH_CLOSE, kernel, borderType=cv2.BORDER_REPLICATE)
        return clean_pic

    def quantification(self, picture):
        from sklearn.cluster import KMeans

        pixels = picture.reshape(-1, picture.shape[-1])
        rng = np.random.default_rng(0)
        indices = rng.choice(len(pixels), size=min(1000, len(pixels)), replace=False)
        dtype = np.float64 if pixels.dtype == np.float64 else np.float32
        sample = pixels[indices].astype(dtype)
        distinct = len(np.unique(sample, axis=0))
        kmeans = KMeans(n_clusters=min(self.nb_color, distinct), random_state=42, n_init=10).fit(sample)
        centers = kmeans.cluster_centers_
        if picture.dtype == np.uint8:
            centers = np.clip(np.rint(centers), 0, 255).astype(np.uint8)

        # Só um bloco precisa ser convertido para ponto flutuante por vez.
        result = np.empty(pixels.shape, dtype=centers.dtype)
        block_size = 65536
        for start in range(0, len(pixels), block_size):
            block = pixels[start:start + block_size].astype(dtype, copy=False)
            result[start:start + len(block)] = centers[kmeans.predict(block)]
        return result.reshape(picture.shape), centers

    @staticmethod
    def recreate_image(codebook, labels, width, height):
        return codebook[labels].reshape(width, height, -1)

    def palette_data(self):
        if not self.palette and self.colormap:
            for i, rgb in enumerate(self.colormap):
                self.palette.append(
                    CorIdentificada(
                        numero=i + 1,
                        nome=nome_cor_proxima(rgb),
                        rgb=rgb,
                        hex=rgb_para_hex(rgb),
                        cmyk=rgb_para_cmyk(rgb),
                        mistura=rgb_para_mistura_pintura(rgb),
                        percentual=0.0,
                    )
                )
        return self.palette

    def cor_dominante(self):
        """Cor com mais pixels; em um empate prevalece o menor número da tela."""
        return max(self.palette_data(), key=lambda cor: cor.percentual, default=None)

    def display_colormap(self, total_ml: float | None = None, largura_cm: float | None = None,
                         altura_cm: float | None = None, dpi: int | None = None, ml_por_cor: float | None = None):
        palette = self.palette_data()
        if not palette:
            return None

        if ml_por_cor is not None:
            total_ml = ml_por_cor * len(palette)
        show_ml = total_ml is not None and float(total_ml) > 0
        row_h = 32
        header_h = 86 if show_ml else 70
        margin = 20

        # Definição de colunas: (titulo, x, largura_aprox)
        cols = [
            ("Nº", 20),
            ("Cor", 55),
            ("Nome", 110),
            ("HEX", 290),
            ("RGB", 380),
            ("CMYK(C,M,Y,K)%", 520),
            ("C", 700),
            ("M", 740),
            ("Y", 780),
            ("P", 820),
            ("B", 860),
        ]
        if show_ml:
            cols += [
                ("mlCor", 910),
                ("mlC", 970),
                ("mlM", 1025),
                ("mlY", 1080),
                ("mlP", 1135),
                ("mlB", 1190),
                ("Área%", 1255),
            ]
            width = 1340
        else:
            cols += [("Área%", 920)]
            width = 1010

        height = header_h + len(palette) * row_h + 20
        picture = np.ones((height, width, 3), dtype="uint8") * 255

        titulo = "Paleta de Cores Identificada - Mistura para Pintura Manual"
        cv2.putText(picture, titulo, (margin, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.68, (0, 0, 0), 2, cv2.LINE_AA)

        dim_txt = ""
        if largura_cm and altura_cm:
            dim_txt = f"Dimensão: {float(largura_cm):.1f} x {float(altura_cm):.1f} cm"
        if show_ml:
            dim_txt += (" | " if dim_txt else "") + f"Tinta total: {float(total_ml):.1f} ml"
        if ml_por_cor is not None:
            dim_txt += f" ({ml_por_cor:g} ml/cor)"
        if self.quantified_image is not None:
            hpx, wpx = self.quantified_image.shape[:2]
            dim_txt += (" | " if dim_txt else "") + f"{wpx}x{hpx} px"
        if dpi and largura_cm and altura_cm:
            dim_txt += f" | DPI alvo: {int(dpi)}"
        if dim_txt:
            cv2.putText(picture, dim_txt, (margin, 48), cv2.FONT_HERSHEY_SIMPLEX, 0.40, (60, 60, 60), 1, cv2.LINE_AA)

        # Cabeçalho das colunas
        y_head = 68
        for col_name, x in cols:
            cv2.putText(picture, col_name, (x, y_head), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (40, 40, 40), 1, cv2.LINE_AA)
        cv2.line(picture, (margin, y_head + 8), (width - margin, y_head + 8), (180, 180, 180), 1)
        cv2.putText(picture, "Mistura pintura manual: C=Ciano, M=Magenta, Y=Amarelo, P=Preto, B=Branco (%)", (margin, y_head + 24), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (90, 90, 90), 1, cv2.LINE_AA)

        for i, cor in enumerate(palette):
            y = header_h + 18 + i * row_h
            if i % 2 == 0:
                cv2.rectangle(picture, (margin - 5, y - 18), (width - margin, y + 10), (245, 245, 245), -1)

            values = {
                "Nº": f"{cor.numero}",
                "Cor": None,  # swatch
                "Nome": cor.nome[:20],
                "HEX": cor.hex,
                "RGB": f"{cor.rgb[0]},{cor.rgb[1]},{cor.rgb[2]}",
                "CMYK(C,M,Y,K)%": f"{cor.cmyk[0]:.0f},{cor.cmyk[1]:.0f},{cor.cmyk[2]:.0f},{cor.cmyk[3]:.0f}",
                "C": f"{cor.mistura[0]:.0f}",
                "M": f"{cor.mistura[1]:.0f}",
                "Y": f"{cor.mistura[2]:.0f}",
                "P": f"{cor.mistura[3]:.0f}",
                "B": f"{cor.mistura[4]:.0f}",
                "Área%": f"{cor.percentual:.1f}%",
            }
            if show_ml:
                ml_cor, ml_parts = cor.dosagem(total_ml, ml_por_cor)
                values.update({
                    "mlCor": f"{ml_cor:.1f}",
                    "mlC": f"{ml_parts[0]:.1f}",
                    "mlM": f"{ml_parts[1]:.1f}",
                    "mlY": f"{ml_parts[2]:.1f}",
                    "mlP": f"{ml_parts[3]:.1f}",
                    "mlB": f"{ml_parts[4]:.1f}",
                })

            for col_name, x in cols:
                if col_name == "Cor":
                    x0, x1 = x, x + 38
                    cv2.rectangle(picture, (x0, y - 16), (x1, y + 6), cor.rgb[::-1], thickness=-1)
                    cv2.rectangle(picture, (x0, y - 16), (x1, y + 6), (0, 0, 0), thickness=1)
                else:
                    cv2.putText(picture, str(values.get(col_name, "")), (x, y), cv2.FONT_HERSHEY_SIMPLEX, 0.40, (0, 0, 0), 1, cv2.LINE_AA)

        if self.plot:
            self.plot_figure(cv2.cvtColor(picture, cv2.COLOR_BGR2RGB), "Paleta de cores")

        if self.save:
            self._ensure_output_dir()
            cv2.imwrite(os.path.join(self.output_dir, f"{self.namefile}-paleta.png"), picture)

        return picture

    def _mask_for_color(self, q8, rgb):
        return cv2.inRange(q8, np.array(rgb, dtype=np.uint8), np.array(rgb, dtype=np.uint8))

    def _regioes_por_cor(self, incluir_numeros, numero=None):
        if self.quantified_image is None:
            return
        for cor in self.palette_data():
            if numero is not None and cor.numero != numero:
                continue
            mask = self._mask_for_color(self.quantified_image, cor.rgb)
            contornos, rotulos = self._geometria(mask, cor.numero, incluir_numeros)
            yield cor, mask, contornos, rotulos

    @staticmethod
    def _svg_camada(cor, forma, contornos, rotulos, largura_cm, altura_cm):
        h, w = forma
        largura = f"{largura_cm * 10}mm" if largura_cm else f"{w}px"
        altura = f"{altura_cm * 10}mm" if altura_cm else f"{h}px"
        caminhos = []
        for contorno in contornos:
            if len(contorno) >= 3:
                pontos = " L ".join(f"{x},{y}" for x, y in contorno[:, 0, :])
                caminhos.append(f"M {pontos} Z")
        luminancia = np.dot(cor.rgb, (0.299, 0.587, 0.114))
        tinta = "#FFFFFF" if luminancia < 140 else "#000000"
        numeros = "".join(
            f'<text x="{x}" y="{y}" font-size="{round(26 * escala)}" font-family="Arial" fill="{tinta}">{cor.numero}</text>'
            for x, y, escala in rotulos
        )
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" height="{altura}" '
            f'viewBox="0 0 {w} {h}" shape-rendering="geometricPrecision">'
            f'<rect width="{w}" height="{h}" fill="white"/>'
            f'<path d="{" ".join(caminhos)}" fill="{cor.hex}" stroke="{cor.hex}" stroke-width="0.5" fill-rule="evenodd"/>'
            f'{numeros}</svg>'
        )

    def color_layer_svgs(self, largura_cm: float | None = None, altura_cm: float | None = None, incluir_numeros: bool = False):
        """Gera camadas SVG por cor, com dimensões físicas em mm quando informadas."""
        for cor, mask, contornos, rotulos in self._regioes_por_cor(incluir_numeros):
            svg = self._svg_camada(cor, mask.shape, contornos, rotulos, largura_cm, altura_cm)
            yield {"numero": cor.numero, "nome": cor.nome, "hex": cor.hex, "rgb": cor.rgb, "svg": svg}

    def color_layers(self, fundo: tuple[int, int, int] = (255, 255, 255), incluir_numeros: bool = True,
                     largura_cm: float | None = None, altura_cm: float | None = None, incluir_svg: bool = False,
                     numero: int | None = None):
        """Gera todas as camadas ou apenas a cor selecionada para visualização e download."""
        for cor, mask, contornos, rotulos in self._regioes_por_cor(incluir_numeros, numero):
            layer = np.empty((*mask.shape, 3), dtype=np.uint8)
            layer[:] = fundo
            layer[mask > 0] = cor.rgb
            luminancia = np.dot(cor.rgb, (0.299, 0.587, 0.114))
            tinta = (255, 255, 255) if luminancia < 140 else (0, 0, 0)
            for x, y, escala in rotulos:
                cv2.putText(layer, str(cor.numero), (x, y), cv2.FONT_HERSHEY_SIMPLEX, escala, tinta, 1, cv2.LINE_AA)
            item = {"numero": cor.numero, "nome": cor.nome, "hex": cor.hex, "rgb": cor.rgb, "imagem": layer}
            if incluir_svg:
                item["svg"] = self._svg_camada(cor, mask.shape, contornos, rotulos, largura_cm, altura_cm)
            yield item

    def plot_figure(self, image, title):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        plt.figure(figsize=(10, 10))
        plt.axis("off")
        plt.title(title)
        if image.ndim == 2:
            plt.imshow(image, cmap="gray")
        else:
            plt.imshow(image)
        plt.tight_layout()
        plt.show()
