import io
import unittest
from pathlib import Path

from PIL import Image
from pypdf import PdfReader
from streamlit.testing.v1 import AppTest


@unittest.skipUnless(hasattr(AppTest, "file_uploader"), "Esta versão do AppTest não simula upload.")
class InterfaceTest(unittest.TestCase):
    def test_upload_dosagem_pdf_e_troca_de_arquivo(self):
        arquivo = Path(__file__).resolve().parents[1] / "streamlit_app.py"
        app = AppTest.from_file(str(arquivo), default_timeout=60).run()

        def executar():
            app.run()
            self.assertFalse(list(app.exception))

        def controle(controles, rotulo):
            return next(c for c in controles if c.label == rotulo)

        img = Image.new("RGB", (90, 120), "white")
        img.paste("navy", (0, 0, 90, 40))
        dados = io.BytesIO()
        img.save(dados, "PNG", dpi=(150, 150))
        app.file_uploader[0].set_value(("estudo.png", dados.getvalue(), "image/png"))
        controle(app.radio, "Resolução da imagem gerada").set_value("Definir em pixels")
        executar()
        controle(app.slider, "Maior lado (px)").set_value(300)
        controle(app.slider, "Número de cores").set_value(2)
        controle(app.button, "Gerar pintura por números").click()
        executar()
        pintura = app.session_state["pintura"][1]
        self.assertEqual(pintura.canvas.shape, (300, 225))
        self.assertTrue(any("DPI de origem" in c.value for c in app.caption))

        controle(app.radio, "Dosagem").set_value("Volume fixo por cor")
        controle(app.checkbox, "Incluir leitura artística das cores").check()
        executar()
        controle(app.number_input, "Volume de cada cor (ml)").set_value(25.0)
        controle(app.radio, "Formato da tela e da imagem quantizada").set_value("JPEG")
        controle(app.button, "Preparar relatório PDF").click()
        executar()
        self.assertIs(app.session_state["pintura"][1], pintura)
        pdf = PdfReader(io.BytesIO(app.session_state["pdf_pintura"][1]))
        self.assertIn("50 ml", pdf.pages[0].extract_text())
        self.assertGreater(pdf.pages[1].mediabox.height, pdf.pages[1].mediabox.width)
        downloads = [b.proto.label for b in app.get("download_button")]
        self.assertIn("Baixar tela (JPEG)", downloads)
        self.assertIn("Baixar relatório (PDF)", downloads)

        controle(app.number_input, "Volume de cada cor (ml)").set_value(40.0)
        executar()
        self.assertNotIn("pdf_pintura", app.session_state)
        self.assertIs(app.session_state["pintura"][1], pintura)
        outra = io.BytesIO()
        Image.new("RGB", (90, 120), "green").save(outra, "PNG")
        app.file_uploader[0].set_value(("estudo.png", outra.getvalue(), "image/png"))
        executar()
        self.assertNotIn("pintura", app.session_state)
        self.assertFalse(app.get("download_button"))

        app.file_uploader[0].set_value(("estudo.png", b"arquivo incompleto", "image/png"))
        executar()
        self.assertIn("Não foi possível ler", app.error[0].value)
