# Sistema de Cadastro de Clientes e Relatórios

Projeto Integrador – Laboratório de Programação (UNISA).

## Requisitos
- Python 3.9 ou superior (somente biblioteca padrão; nada a instalar).

## Como executar
```bash
python sistema_cadastro.py        # abre o menu interativo
python -m unittest -v             # roda os 17 testes automatizados
```

Os dados ficam em `clientes.json` (criado na primeira execução);
a opção 9 do menu gera `clientes.csv` (abre no Excel).

## Estrutura
| Arquivo | Função |
|---|---|
| `sistema_cadastro.py` | Validações, algoritmos, persistência, relatórios e menu |
| `test_sistema_cadastro.py` | Testes automatizados (unittest) |

## Funcionalidades
Cadastro, consulta por CPF (dicionário/hash) e por nome (merge sort + busca binária),
alteração, remoção, listagens ordenadas, agrupamento por cidade, aniversariantes do mês,
estatísticas (idade média, faixas etárias) e exportação CSV.

Repositório: https://github.com/matheus-tatibano-de-campos/Gest-o-de-Projetos-UNISA
