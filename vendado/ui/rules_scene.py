"""
Tela de Regras: explica o Vendado em abas curtas.
Pode ser aberta tanto pelo Menu quanto pelo menu de Pausa durante uma partida.
"""

from __future__ import annotations

import pygame

from vendado.ui import theme
from vendado.ui.render import Button, draw_text

# Cada aba tem um título curto e uma lista de linhas explicativas.
TABS: list[tuple[str, list[str]]] = [
    (
        "Objetivo e Cartas",
        [
            "OBJETIVO: terminar com a MENOR soma de pontos, ou esvaziar a mão primeiro.",
            "",
            "ESPAÇO DE JOGO:",
            "• Mão: suas cartas ficam viradas para baixo em posições FIXAS (não pode reordenar).",
            "• Mesa: Monte de Compras (virado para baixo) e Pilha de Descarte (para cima).",
            "",
            "VALORES DAS CARTAS (contagem final):",
            "• K Preto (♠ / ♣): 0 pontos",
            "• Ás (A): 1 ponto",
            "• 2 a 10: valor da própria carta",
            "• J (Valete), Q (Dama) e K Vermelho (♥ / ♦): 13 pontos",
            "",
            "ESPIADA INICIAL: antes do 1º turno, você olha 1 carta sua em segredo e memoriza.",
        ],
    ),
    (
        "Turno e Reação",
        [
            "NO SEU TURNO:",
            "1. Compre 1 carta do Monte e olhe em segredo.",
            "2. Escolha uma opção:",
            "   • Descarte direto: jogue a carta comprada na Pilha de Descarte.",
            "   • Troca: coloque a carta comprada no lugar de 1 carta da sua mão e descarte a antiga.",
            "",
            "JANELA DE REAÇÃO (fora do turno):",
            "Sempre que uma carta cai no Descarte, abre-se uma janela de reação para TODOS:",
            "• Interceptação: jogue 1 carta SUA com o mesmo valor do topo (ignora cor/naipe).",
            "• Roubo: aponte 1 carta de OUTRO jogador com o mesmo valor e depois entregue",
            "  1 carta sua (sem olhar) para ocupar o espaço vazio.",
            "• Erro na Interceptação ou Roubo: a carta revelada volta e você compra +1 de penalidade.",
        ],
    ),
    (
        "Habilidades (J e Q)",
        [
            "Sempre que um J ou Q cai no Descarte (por descarte, interceptação ou roubo),",
            "sua habilidade é ativada (opcional — você pode pular):",
            "",
            "• J (Valete — Espiar): olhe em segredo 1 carta qualquer da mesa",
            "  (sua ou de um oponente) e devolva virada para baixo.",
            "",
            "• Q (Dama — Trocar): troque de posição 2 cartas quaisquer em jogo,",
            "  sem revelá-las (entre suas, com oponente, ou entre dois oponentes).",
            "",
            "ACUMULAÇÃO:",
            "Se vários J (ou vários Q) forem jogados na mesma sequência de reações,",
            "as habilidades são resolvidas na exata ordem em que caíram na mesa.",
        ],
    ),
    (
        "Fim e Desempate",
        [
            "A PARTIDA TERMINA DE DUAS FORMAS:",
            "",
            "1. MÃO VAZIA: quem ficar sem cartas primeiro vence imediatamente!",
            "   Os demais continuam até restar 1 jogador ou alguém pedir o fim.",
            "",
            "2. PEDIDO DE ENCERRAMENTO (ao fim do seu turno):",
            "   • Todos os demais jogam mais 1 último turno.",
            "   • REGRA DE RISCO: quem pediu o fim SÓ vence se tiver a menor pontuação ISOLADA.",
            "     Se empatar ou tiver mais pontos que alguém, perde automaticamente!",
            "",
            "DESEMPATE (quando quem pediu o fim perde): 1º menor soma de pontos,",
            "2º menor quantidade de cartas, 3º menor carta em ordem (ex.: 1+4 vence 2+3).",
        ],
    ),
]


class RulesScene:
    def __init__(self, app, return_scene) -> None:
        self.app = app
        self.return_scene = return_scene
        self.tab = 0
        cx = theme.WIDTH // 2
        tab_w = 210
        start_x = cx - (len(TABS) * (tab_w + 12) - 12) // 2
        self.tab_buttons = [
            Button(f"tab_{i}", title, pygame.Rect(start_x + i * (tab_w + 12), 100, tab_w, 42))
            for i, (title, _) in enumerate(TABS)
        ]
        self.back_button = Button("back", "Voltar (ESC)", pygame.Rect(cx - 110, theme.HEIGHT - 74, 220, 46))

    def handle(self, event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.app.scene = self.return_scene
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.back_button.hit(event.pos):
                self.app.scene = self.return_scene
                return
            for i, b in enumerate(self.tab_buttons):
                if b.hit(event.pos):
                    self.tab = i
                    return

    def update(self, dt: float) -> None:
        pass

    def draw(self, screen) -> None:
        f = self.app.fonts
        screen.fill(theme.FELT_DARK)
        cx = theme.WIDTH // 2
        draw_text(screen, "REGRAS DO VENDADO", f.big, theme.GOLD, center=(cx, 52))

        mouse = pygame.mouse.get_pos()
        for i, b in enumerate(self.tab_buttons):
            if i == self.tab:
                pygame.draw.rect(screen, theme.WHITE, b.rect.inflate(6, 6), 2, border_radius=12)
            b.draw(screen, f, mouse)

        # Painel com o texto da aba selecionada.
        panel = pygame.Rect(110, 165, theme.WIDTH - 220, theme.HEIGHT - 265)
        pygame.draw.rect(screen, theme.PANEL, panel, border_radius=12)
        pygame.draw.rect(screen, theme.FELT_LIGHT, panel, 2, border_radius=12)

        _, lines = TABS[self.tab]
        y = panel.y + 24
        for line in lines:
            is_heading = line.endswith(":") or line.startswith(("OBJETIVO:", "1.", "2."))
            color = theme.GOLD if is_heading else theme.WHITE
            draw_text(screen, line, f.normal, color, topleft=(panel.x + 28, y))
            y += 28

        self.back_button.draw(screen, f, mouse)
