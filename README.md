# 🃏 Vendado

Jogo de cartas de **memória, blefe e reflexo**. Suas cartas ficam viradas para baixo e você precisa lembrar onde está cada uma. Ganha quem terminar com a menor soma de pontos ou esvaziar a mão primeiro.

As regras completas estão em [`Regras do Jogo.txt`](Regras%20do%20Jogo.txt).

## Status

| Etapa | Situação |
|---|---|
| Motor de regras (Python puro) | ✅ Pronto e testado |
| Interface gráfica (Pygame) | ⏳ Próxima etapa |
| Bot nível médio | ⏳ Planejado |
| Bots fácil e difícil | ⏳ Planejado |
| Multiplayer online | ⏳ Depois da versão solo completa |
| Hospedagem | ⏳ Por último |

## Como rodar

Requisito: Python 3.10 ou superior.

```bash
pip install -r requirements.txt
python main.py        # demonstração em texto (por enquanto)
python -m pytest      # roda os testes automatizados
```

## Estrutura do projeto

```
vendado/
├── config.py          # constantes (tamanho da mão, janela de 3 s, nº de baralhos)
├── engine/            # MOTOR DE REGRAS — não depende de interface
│   ├── card.py        # naipes, valores e pontuação das cartas
│   ├── deck.py        # criação dos baralhos
│   ├── player.py      # jogador e mão (posições fixas)
│   ├── events.py      # eventos públicos/privados da partida
│   ├── scoring.py     # pontuação, regra de risco e desempates
│   ├── game.py        # máquina de estados com o fluxo completo do jogo
│   └── errors.py      # RuleError para ações inválidas
├── bots/              # jogadores do computador (em breve)
└── ui/                # interface gráfica (em breve)
tests/                 # testes automatizados (pytest)
main.py                # ponto de entrada
```

## Decisões para a versão digital

- **Janela de reação:** 3 segundos após cada carta ir ao descarte. Uma Interceptação ou Roubo certo reinicia a janela.
- **Monte vazio:** a Pilha de Descarte é reembaralhada, mantendo só a carta do topo.
- **Baralhos:** 1 a cada 4 jogadores (1–4 → 1, 5–8 → 2, 9–12 → 3). Se a mão for maior que o padrão, entra mais um baralho até que no máximo metade das cartas seja distribuída.
- **Comparação para Interceptar/Roubar:** pelo valor da carta (A, 2, …, J, Q, K), ignorando cor e naipe. K preto e K vermelho combinam entre si.
- **Penalidade:** a carta de penalidade entra numa nova posição no fim da mão.
