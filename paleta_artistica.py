"""Catálogo de Marcelo Claro para estudos de composição e simbolismo da cor."""

from typing import NamedTuple


class ReferenciaArtistica(NamedTuple):
    nome: str
    rgb: tuple[int, int, int]
    temas: str


# Nomes e valores RGB de cores_junguianas em app_pintura_numerada_v2.py.
# Os temas são pistas para interpretar uma obra e desenvolver sua composição.
CATALOGO = (
    ReferenciaArtistica("Preto", (0, 0, 0), "Mistério, sombra e potencial oculto."),
    ReferenciaArtistica("Branco", (255, 255, 255), "Clareza, silêncio e recomeço."),
    ReferenciaArtistica("Vermelho (Puro)", (255, 0, 0), "Energia, paixão e ação."),
    ReferenciaArtistica("Azul (Cobalto)", (0, 71, 171), "Profundidade, contemplação e distância."),
    ReferenciaArtistica("Verde (Esmeralda)", (80, 200, 120), "Natureza, crescimento e renovação."),
    ReferenciaArtistica("Amarelo (Limão)", (255, 247, 0), "Luz, alegria e descoberta."),
    ReferenciaArtistica("Laranja", (255, 165, 0), "Vitalidade, entusiasmo e encontro."),
    ReferenciaArtistica("Roxo/Violeta", (128, 0, 128), "Transformação, mistério e espiritualidade."),
    ReferenciaArtistica("Rosa (Claro)", (255, 182, 193), "Cuidado, ternura e delicadeza."),
    ReferenciaArtistica("Marrom (Terra)", (139, 69, 19), "Solo, raízes e estabilidade."),
    ReferenciaArtistica("Cinza (Médio)", (128, 128, 128), "Neutralidade, equilíbrio e transição."),
    ReferenciaArtistica("Dourado", (255, 215, 0), "Sol, realização e brilho."),
    ReferenciaArtistica("Prateado", (192, 192, 192), "Lua, reflexo e intuição."),
    ReferenciaArtistica("Turquesa/Ciano", (64, 224, 208), "Água, fluidez e comunicação."),
    ReferenciaArtistica("Magenta", (255, 0, 255), "Imaginação, intensidade e transformação."),
    ReferenciaArtistica("Índigo", (75, 0, 130), "Introspecção, noite e profundidade."),
    ReferenciaArtistica("Verde Oliva", (128, 128, 0), "Terra, resistência e paz."),
    ReferenciaArtistica("Verde Limão (Chartreuse)", (127, 255, 0), "Frescor, novidade e impulso."),
    ReferenciaArtistica("Azul Celeste/Claro", (173, 216, 230), "Céu, serenidade e abertura."),
    ReferenciaArtistica("Azul Marinho", (0, 0, 128), "Ordem, autoridade e profundidade."),
    ReferenciaArtistica("Bege", (245, 245, 220), "Simplicidade, aconchego e discrição."),
    ReferenciaArtistica("Creme", (255, 253, 208), "Suavidade, calor e acolhimento."),
    ReferenciaArtistica("Salmão", (250, 128, 114), "Afeto, convívio e calor suave."),
    ReferenciaArtistica("Lavanda", (230, 230, 250), "Delicadeza, contemplação e sonho."),
    ReferenciaArtistica("Bordô/Vinho", (128, 0, 32), "Maturidade, intensidade e recolhimento."),
    ReferenciaArtistica("Carvão (Cinza Escuro)", (54, 69, 79), "Reserva, solidez e sombra."),
    ReferenciaArtistica("Terracota", (226, 114, 91), "Argila, trabalho manual e pertencimento."),
    ReferenciaArtistica("Mostarda (Amarelo Ocre)", (222, 170, 14), "Terra, experiência e calor."),
    ReferenciaArtistica("Coral", (255, 127, 80), "Afeto, vitalidade e encontro."),
    ReferenciaArtistica("Verde Água (Menta Claro)", (152, 251, 152), "Frescor, tranquilidade e renovação."),
)

LEITURAS = (
    "EDWARDS, Betty. Desenhando com o lado direito do cérebro.",
    "FRANZ, Marie-Louise von. Alquimia.",
    "FRANZ, Marie-Louise von. A interpretação dos contos de fada.",
    "FRANZ, Marie-Louise von. A sombra e o mal nos contos de fada.",
    "ITTEN, Johannes. A arte da cor.",
    "JACOBI, Jolande. A psicologia de C. G. Jung.",
    "JUNG, C. G. O homem e seus símbolos.",
    "JUNG, C. G. Arquétipos e o inconsciente coletivo.",
    "JUNG, C. G. Mysterium coniunctionis.",
    "JUNG, C. G. Psicologia e alquimia.",
    "JUNG, C. G. Tipos psicológicos.",
    "LÜSCHER, Max. O teste das cores de Lüscher.",
)


def referencia_proxima(rgb: tuple[int, int, int]) -> ReferenciaArtistica:
    """Seleciona o tom de referência pela distância euclidiana em RGB."""
    r, g, b = map(int, rgb)
    return min(
        CATALOGO,
        key=lambda ref: (r - ref.rgb[0]) ** 2 + (g - ref.rgb[1]) ** 2 + (b - ref.rgb[2]) ** 2,
    )
