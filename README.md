# 🃏 Vendado

Jogo de cartas de **memória, blefe e reflexo**. Suas cartas ficam viradas para baixo e você precisa lembrar onde está cada uma. Ganha quem terminar com a menor soma de pontos ou esvaziar a mão primeiro.

As regras completas estão em [`Regras do Jogo.txt`](Regras%20do%20Jogo.txt).

## Status

| Etapa | Situação |
|---|---|
| Motor de regras (Python puro) | ✅ Pronto e testado |
| Interface gráfica (Pygame) | ✅ Primeira versão jogável (com bot provisório) |
| Bot nível médio | ⏳ Próxima etapa |
| Bots fácil e difícil | ⏳ Planejado |
| Multiplayer online | ⏳ Depois da versão solo completa |
| Hospedagem | ⏳ Por último |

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
| Início | Clique em 1 carta sua para espiar (ela aparece por alguns segundos) |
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
│   ├── memory.py      # memória do bot (lê só eventos que ele pode ver)
│   └── simple.py      # bot provisório (será trocado pelo nível médio)
└── ui/                # interface gráfica (Pygame)
    ├── app.py         # janela e game loop
    ├── controller.py  # liga motor + tempo + bots + cliques (sem Pygame)
    ├── layout.py      # posições na tela
    ├── render.py      # desenho de cartas, textos e botões
    ├── menu_scene.py  # tela inicial (Jogar, Regras, Configurações, Sair)
    ├── setup_scene.py # escolha da quantidade de bots e cartas
    ├── rules_scene.py # tela de regras em abas
    ├── settings_scene.py # tela de configurações (inclui auto-reajuste das mãos)
    ├── table_scene.py # tela da mesa (inclui pausa e modo dev)
    ├── messages.py    # textos do histórico e do resultado
    └── theme.py       # cores e tamanhos
tests/                 # testes automatizados (pytest)
main.py                # ponto de entrada
```

## Decisões para a versão digital

- **Janela de reação:** 5 segundos (ajustável nas configurações) após cada carta ir ao descarte. Uma Interceptação ou Roubo certo reinicia a janela.
- **Monte vazio:** a Pilha de Descarte é reembaralhada, mantendo só a carta do topo.
- **Baralhos:** 1 a cada 4 jogadores (1–4 → 1, 5–8 → 2, 9–12 → 3). Se a mão for maior que o padrão, entra mais um baralho até que no máximo metade das cartas seja distribuída.
- **Comparação para Interceptar/Roubar:** pelo valor da carta (A, 2, …, J, Q, K), ignorando cor e naipe. K preto e K vermelho combinam entre si.
- **Penalidade:** a carta de penalidade entra numa nova posição no fim da mão.
