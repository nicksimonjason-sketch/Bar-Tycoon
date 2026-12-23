# Bar Tycoon

Jogo de administrar um bar, em Python, rodando no navegador com Pyodide.
No ar em https://bartycoon.pages.dev (Cloudflare Pages, upload direto).

## Módulos

| Arquivo | O que tem |
|---|---|
| `game.py` | `Game`: relógio, ações, e a API chamada pelo `bridge.js` |
| `customer.py`, `customers.py` | `Customer` e `Crowd` (chegada, humor, atendimento) |
| `economy.py`, `flow.py` | caixa e estoque; movimento e happy hour |
| `staff.py`, `progress.py` | equipe; metas e concursos |
| `panels.py`, `salon.py` | abas; desenho do salão |
| `characters.py` | bonecos, móveis e copos em SVG |

## Testes

    python3 -m unittest discover -s tests

`tests/golden.json` guarda o resultado de partidas roteirizadas: se as regras
mudarem de propósito, ele precisa ser gerado de novo.
