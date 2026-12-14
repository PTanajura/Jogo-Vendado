"""
Tema visual: tamanhos da janela, cores e medidas das cartas.
Mudar a "cara" do jogo começa por aqui.
"""

# --- Janela (Widescreen 16:9) ---------------------------------------------
WIDTH, HEIGHT = 1280, 720
FPS = 60
TITLE = "Vendado"

# --- Cores (R, G, B) ------------------------------------------------------
FELT = (22, 94, 62)            # feltro da mesa
FELT_DARK = (14, 66, 43)
FELT_LIGHT = (36, 120, 82)
WHITE = (245, 245, 240)
BLACK = (20, 20, 25)
RED = (200, 35, 45)
GOLD = (240, 196, 60)
CYAN = (70, 200, 230)
GRAY = (150, 160, 155)
PANEL = (10, 40, 28)
CARD_BACK = (35, 60, 140)
CARD_BACK_LINE = (75, 105, 190)
BUTTON = (240, 196, 60)
BUTTON_HOVER = (255, 220, 110)
BUTTON_TEXT = (30, 30, 30)
TIMER_OK = (90, 210, 120)
TIMER_LOW = (230, 80, 60)

# --- Cartas ---------------------------------------------------------------
HUMAN_CARD = (76, 108)         # (largura, altura) das suas cartas e da mesa
OPPONENT_CARD = (52, 74)       # cartas dos oponentes (menores)
OPPONENT_CARD_SMALL = (38, 55) # oponentes em mesas cheias (5+ jogadores)
CARD_GAP = 7
CARD_GAP_SMALL = 5
CARD_RADIUS = 7

# Fonte: tenta na ordem; todas têm os símbolos ♠ ♥ ♦ ♣.
FONT_NAMES = "segoeui,arial,dejavusans"
