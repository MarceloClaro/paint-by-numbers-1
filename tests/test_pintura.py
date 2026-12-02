import csv
import io
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from pypdf import PdfReader

from canvas import Canvas
from exportacao import bytes_imagem, csv_paleta, relatorio_pdf
from paleta_artistica import CATALOGO, referencia_proxima


class PinturaTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        img = np.full((120, 160, 3), 238, np.uint8)
        img[:, :48] = (32, 68, 130)
        cls.tela = Canvas(img, 2, pixel_size=160, save=False)
        cls.tela.generate()

    def test_dominante_e_fracoes_conferem_com_os_pixels(self):
        paleta = self.tela.palette_data()
        self.assertEqual([c.numero for c in paleta], [1, 2])
        for cor in paleta:
            pixels = np.all(self.tela.quantified_image == cor.rgb, axis=2)
            self.assertAlmostEqual(cor.percentual, pixels.mean() * 100)
        self.assertAlmostEqual(sum(c.percentual for c in paleta), 100)
        self.assertGreater(self.tela.cor_dominante().percentual, 60)
        self.assertAlmostEqual(sum(c.dosagem(125)[0] for c in paleta), 125)

    def test_monocromatica_nao_multiplica_tinta(self):
        tela = Canvas(np.zeros((12, 31, 3), np.uint8), 100, pixel_size=100, save=False)
        tela.generate()
        self.assertEqual(len(tela.palette_data()), 1)
        cor = tela.cor_dominante()
        self.assertEqual(cor.percentual, 100)
        self.assertEqual(cor.dosagem(ml_por_cor=25), (25, (0, 0, 0, 25, 0)))
        self.assertEqual(len(list(tela.color_layers())), 1)

    def test_csv_usa_a_mesma_dosagem_nos_dois_modos(self):
        paleta = self.tela.palette_data()
        for fixo, total in ((None, 120), (35, 70)):
            with self.subTest(fixo=fixo):
                texto = csv_paleta(paleta, 20, 15, total, fixo, leitura_artistica=True).decode()
                linhas = list(csv.DictReader(io.StringIO(texto)))
                for cor, linha in zip(paleta, linhas):
                    volume = float(linha["tinta_cor_ml"])
                    soma = sum(float(linha["ml_" + p]) for p in ("ciano", "magenta", "amarelo", "preto", "branco"))
                    self.assertAlmostEqual(volume, cor.dosagem(total, fixo)[0], places=3)
                    self.assertAlmostEqual(volume, soma, places=3)
                    self.assertEqual(linha["referencia_artistica"], referencia_proxima(cor.rgb).nome)
                self.assertAlmostEqual(sum(float(l["tinta_cor_ml"]) for l in linhas), total, places=3)

    def test_catalogo_preserva_as_trinta_cores_de_referencia(self):
        self.assertEqual(len(CATALOGO), 30)
        for ref in CATALOGO:
            self.assertEqual(referencia_proxima(ref.rgb), ref)
        self.assertEqual(referencia_proxima((1, 2, 3)).nome, "Preto")

    def test_rotulos_ficam_no_anel_e_na_ilha(self):
        mask = np.zeros((130, 130), np.uint8)
        mask[2:128, 2:128] = 255
        mask[30:100, 30:100] = 0
        mask[48:82, 48:82] = 255
        _, rotulos = Canvas._geometria(mask, 12, True)
        self.assertEqual(len(rotulos), 2)
        texto = np.zeros_like(mask)
        for x, y, escala in rotulos:
            cv2.putText(texto, "12", (x, y), cv2.FONT_HERSHEY_SIMPLEX, escala, 255, 1, cv2.LINE_AA)
        self.assertFalse(np.any(texto[mask == 0]))
        self.assertTrue(np.any(texto[48:82, 48:82]))
        self.assertTrue(np.any(texto[:30]) or np.any(texto[:, :30]) or
                        np.any(texto[100:]) or np.any(texto[:, 100:]))

    def test_camada_selecionada_equivale_ao_svg_individual(self):
        d = self.tela.cor_dominante().numero
        camada, = self.tela.color_layers(numero=d, largura_cm=20, altura_cm=15, incluir_svg=True)
        svgs = list(self.tela.color_layer_svgs(20, 15, incluir_numeros=True))
        self.assertEqual(camada["svg"], svgs[d - 1]["svg"])
        raiz = ET.fromstring(camada["svg"])
        self.assertEqual(raiz.attrib["width"], "200mm")
        self.assertEqual(raiz.attrib["viewBox"], "0 0 160 120")
        self.assertEqual({t.text for t in raiz.findall("{*}text")}, {str(d)})

    def test_imagens_para_download(self):
        for formato in ("JPEG", "PNG"):
            for matriz in (self.tela.canvas, self.tela.quantified_image):
                with Image.open(io.BytesIO(bytes_imagem(matriz, formato))) as img:
                    self.assertEqual((img.format, img.size), (formato, (160, 120)))
                    img.load()

    def test_pdf_com_e_sem_leitura(self):
        for leitura in (False, True):
            dados = relatorio_pdf(self.tela, "pintura & estudo.png", ml_por_cor=25, leitura_artistica=leitura)
            paginas = PdfReader(io.BytesIO(dados)).pages
            self.assertEqual(len(paginas[0].images), 2)
            self.assertIn("pintura & estudo.png", paginas[0].extract_text())
            self.assertIn("50 ml", paginas[0].extract_text())
            self.assertEqual(len(paginas[1].images), 1)
            self.assertIn("Tela para pintar", paginas[1].extract_text())
            texto = "\n".join(p.extract_text() for p in paginas[2:])
            self.assertIn("Paleta e preparo das tintas", texto)
            self.assertEqual("Leitura artística da paleta" in texto, leitura)
            for cor in self.tela.palette_data():
                self.assertIn(cor.hex, texto)

    def test_cli_existente_e_guia_opcional(self):
        script = Path(__file__).resolve().parents[1] / "run.py"
        with tempfile.TemporaryDirectory() as tmp:
            foto = Path(tmp) / "estudo.png"
            Image.fromarray(self.tela.src).save(foto)
            cli = [sys.executable, str(script), str(foto), "2", "--tamanho", "160"]
            saida = Path(tmp) / "imagens"
            subprocess.run([*cli, "--saida", str(saida)], check=True, capture_output=True)
            self.assertEqual({p.suffix for p in saida.iterdir()}, {".png"})
            self.assertEqual(len(list(saida.iterdir())), 3)
            pasta_pdf = Path(tmp) / "guia"
            subprocess.run([*cli, "--saida", str(pasta_pdf), "--salvar", "false", "--ml-por-cor", "20", "--pdf"],
                           check=True, capture_output=True)
            guia, = pasta_pdf.iterdir()
            self.assertIn("40 ml", PdfReader(guia).pages[0].extract_text())
            conflito = subprocess.run([*cli, "--ml-por-cor", "20", "--tinta-ml", "50"], capture_output=True)
            self.assertEqual(conflito.returncode, 2)


if __name__ == "__main__":
    unittest.main()
