# 🃏 Vendado

Jogo de cartas de **memória, blefe e reflexo**. Suas cartas ficam viradas para baixo e você precisa lembrar onde está cada uma. Ganha quem terminar com a menor soma de pontos ou esvaziar a mão primeiro.

As regras completas estão em [`Regras do Jogo.txt`](Regras%20do%20Jogo.txt).

## Status

| Etapa | Situação |
|---|---|
| Motor de regras (Python puro) | ✅ Pronto e testado |
| Interface gráfica (Pygame) | ✅ Versão jogável com menus, regras e pausa |
| Bots (Fácil, Médio e Difícil) | ✅ Implementados e selecionáveis na partida |
| Animações contínuas | ✅ Movimentos suaves das cartas (Etapa 1) |
| Versão web (GitHub Pages) | ✅ Workflow configurado (`pygbag`) |
| Multiplayer online | ⏳ Depois da versão solo completa |
| Hospedagem | ✅ GitHub Pages (automático na `main`) |

## Como rodar

Requisito: Python 3.10 ou superior.

```bash
pip install -r requirements.txt
python main.py        # abre o jogo
python -m pytest      # roda os testes automatizados
```

## Como jogar (controles)

| Momento | O que fazer |
|---|---|
| Início | Clique em 1 carta sua para espiar (ela vira por ~1,8 s antes do 1º turno) |
| Sua vez | Clique no **monte** para comprar |
| Com a compra | Clique no **descarte** para descartar, ou numa **carta sua** para trocar |
| Janela de reação (5 s) | Clique numa **carta sua** para interceptar ou numa **carta de oponente** para roubar (`Espaço` passa) |
| Roubo certo | Clique na carta sua que será entregue |
| J (Espiar) | Clique em qualquer carta |
| Q (Trocar) | Clique em duas cartas quaisquer |
| Fim do turno | **Encerrar turno** (ou `Espaço`) à direita • **Pedir o fim!** à esquerda (com confirmação) |
| A qualquer momento | **ESC** abre a pausa (continuar, regras, menu ou sair) • **F3** ativa o Modo Desenvolvedor |

## Branches

| Branch | Uso |
|---|---|
| `main` | versão estável do jogo |
| `develop` | integração e testes das novas funções |
| `feature/*` | desenvolvimento de funcionalidade (excluída após merge na `develop`) |
| `tests/*` | testes automatizados da funcionalidade (excluída após merge na `develop`) |

## Estrutura do projeto

```
vendado/
├── config.py          # constantes (tamanho da mão, janela de 5 s, nº de baralhos)
├── settings.py        # preferências do usuário salvas em JSON
├── engine/            # MOTOR DE REGRAS — não depende de interface
│   ├── card.py        # naipes, valores e pontuação das cartas
│   ├── deck.py        # criação dos baralhos
│   ├── player.py      # jogador e mão (posições fixas)
│   ├── events.py      # eventos públicos/privados da partida
│   ├── scoring.py     # pontuação, regra de risco e desempates
│   ├── game.py        # máquina de estados com o fluxo completo do jogo
│   └── errors.py      # RuleError para ações inválidas
├── bots/              # jogadores do computador
│   ├── base.py        # contrato que todo bot segue
│   ├── memory.py      # memória do bot (com limite/esquecimento por nível)
│   ├── easy.py        # nível Fácil
│   ├── medium.py      # nível Médio
│   └── hard.py        # nível Difícil
└── ui/                # interface gráfica (Pygame)
    ├── app.py         # janela e game loop
    ├── animations.py  # animações contínuas das cartas (ease-out e arcos)
    ├── controller.py  # liga motor + tempo + bots + cliques (sem Pygame)
    ├── layout.py      # posições na tela
    ├── render.py      # desenho de cartas, textos e botões
    ├── menu_scene.py  # tela inicial (Jogar, Regras, Configurações, Sair)
    ├── setup_scene.py # escolha de bots, cartas, janela de reação, velocidade e dificuldade
    ├── rules_scene.py # tela de regras em abas
    ├── settings_scene.py # auto-reajuste e modo dev (F3)
    ├── table_scene.py # tela da mesa (inclui pausa e modo dev)
    ├── messages.py    # textos do histórico e do resultado
    └── theme.py       # cores e tamanhos
tests/                 # testes automatizados (pytest)
main.py                # ponto de entrada
```
