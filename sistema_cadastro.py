"""Sistema de Cadastro de Clientes e Relatórios.

Projeto Integrador - Laboratório de Programação (UNISA).

Aplicação de linha de comando que cadastra clientes de um pequeno negócio,
valida os dados, persiste em arquivo JSON e emite relatórios gerenciais.
Usa apenas a biblioteca padrão do Python (3.9+).

Conceitos de Lógica de Programação e Estrutura de Dados aplicados:
  * dicionário (tabela hash) como índice por CPF  -> busca O(1)
  * merge sort implementado manualmente           -> ordenação O(n log n)
  * busca binária por prefixo de nome             -> busca O(log n)
  * validação de CPF pelo algoritmo dos dígitos verificadores
"""
from __future__ import annotations

import csv
import json
import re
import unicodedata
from dataclasses import asdict, dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Callable, Dict, List, Optional

ARQUIVO_PADRAO = Path("clientes.json")


class ErroValidacao(ValueError):
    """Erro lançado quando um dado informado é inválido."""


# --------------------------------------------------------------------------
# Utilitários e validações
# --------------------------------------------------------------------------
def somente_digitos(texto: str) -> str:
    return re.sub(r"\D", "", texto)


def normalizar(texto: str) -> str:
    """Minúsculas e sem acentos, para ordenar e buscar nomes."""
    base = unicodedata.normalize("NFD", texto.strip().lower())
    return "".join(c for c in base if unicodedata.category(c) != "Mn")


def nome_proprio(texto: str) -> str:
    """Capitaliza nomes mantendo partículas (da, de, do, dos...) em minúsculas."""
    particulas = {"da", "de", "do", "das", "dos", "e"}
    palavras = texto.split()
    return " ".join(
        p.lower() if i > 0 and p.lower() in particulas else p.capitalize()
        for i, p in enumerate(palavras)
    )


def validar_cpf(cpf: str) -> bool:
    """Valida CPF pelos dois dígitos verificadores (módulo 11)."""
    d = somente_digitos(cpf)
    if len(d) != 11 or d == d[0] * 11:
        return False
    for i in (9, 10):
        soma = sum(int(d[j]) * (i + 1 - j) for j in range(i))
        dv = (soma * 10) % 11
        if dv == 10:
            dv = 0
        if dv != int(d[i]):
            return False
    return True


def formatar_cpf(cpf: str) -> str:
    d = somente_digitos(cpf)
    return f"{d[:3]}.{d[3:6]}.{d[6:9]}-{d[9:]}"


def validar_email(email: str) -> bool:
    return re.fullmatch(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", email.strip()) is not None


def validar_telefone(telefone: str) -> bool:
    return len(somente_digitos(telefone)) in (10, 11)


def converter_data(texto: str) -> date:
    """Converte 'dd/mm/aaaa' em date; rejeita datas inválidas ou futuras."""
    try:
        data = datetime.strptime(texto.strip(), "%d/%m/%Y").date()
    except ValueError:
        raise ErroValidacao("Data inválida. Use o formato dd/mm/aaaa.")
    if data > date.today():
        raise ErroValidacao("A data de nascimento não pode estar no futuro.")
    return data


# --------------------------------------------------------------------------
# Modelo
# --------------------------------------------------------------------------
@dataclass
class Cliente:
    cpf: str
    nome: str
    email: str
    telefone: str
    cidade: str
    data_nascimento: str  # dd/mm/aaaa
    data_cadastro: str    # dd/mm/aaaa

    def nascimento(self) -> date:
        return datetime.strptime(self.data_nascimento, "%d/%m/%Y").date()

    def idade(self, hoje: Optional[date] = None) -> int:
        hoje = hoje or date.today()
        n = self.nascimento()
        return hoje.year - n.year - ((hoje.month, hoje.day) < (n.month, n.day))


def criar_cliente(cpf: str, nome: str, email: str, telefone: str,
                  cidade: str, data_nascimento: str) -> Cliente:
    """Valida todos os campos e devolve um Cliente normalizado."""
    if not validar_cpf(cpf):
        raise ErroValidacao("CPF inválido.")
    if len(nome.strip().split()) < 2:
        raise ErroValidacao("Informe nome e sobrenome.")
    if not validar_email(email):
        raise ErroValidacao("E-mail inválido.")
    if not validar_telefone(telefone):
        raise ErroValidacao("Telefone deve ter 10 ou 11 dígitos (com DDD).")
    if not cidade.strip():
        raise ErroValidacao("Cidade é obrigatória.")
    nasc = converter_data(data_nascimento)
    return Cliente(
        cpf=formatar_cpf(cpf),
        nome=nome_proprio(nome),
        email=email.strip().lower(),
        telefone=somente_digitos(telefone),
        cidade=nome_proprio(cidade),
        data_nascimento=nasc.strftime("%d/%m/%Y"),
        data_cadastro=date.today().strftime("%d/%m/%Y"),
    )


# --------------------------------------------------------------------------
# Algoritmos (Estrutura de Dados)
# --------------------------------------------------------------------------
def merge_sort(itens: list, chave: Callable = lambda x: x) -> list:
    """Merge sort estável, O(n log n). Não altera a lista original."""
    if len(itens) <= 1:
        return list(itens)
    meio = len(itens) // 2
    esq = merge_sort(itens[:meio], chave)
    dir_ = merge_sort(itens[meio:], chave)
    resultado, i, j = [], 0, 0
    while i < len(esq) and j < len(dir_):
        if chave(esq[i]) <= chave(dir_[j]):
            resultado.append(esq[i])
            i += 1
        else:
            resultado.append(dir_[j])
            j += 1
    resultado.extend(esq[i:])
    resultado.extend(dir_[j:])
    return resultado


def busca_binaria_prefixo(ordenada: list, prefixo: str,
                          chave: Callable = lambda x: x) -> list:
    """Retorna os itens cuja chave começa com `prefixo` (lista já ordenada)."""
    inicio, fim = 0, len(ordenada)
    while inicio < fim:  # primeiro índice com chave >= prefixo
        meio = (inicio + fim) // 2
        if chave(ordenada[meio]) < prefixo:
            inicio = meio + 1
        else:
            fim = meio
    encontrados = []
    while inicio < len(ordenada) and chave(ordenada[inicio]).startswith(prefixo):
        encontrados.append(ordenada[inicio])
        inicio += 1
    return encontrados


# --------------------------------------------------------------------------
# Persistência
# --------------------------------------------------------------------------
class Repositorio:
    """Guarda os clientes em memória (dict por CPF) e em arquivo JSON."""

    def __init__(self, caminho: Path = ARQUIVO_PADRAO):
        self.caminho = Path(caminho)
        self._indice: Dict[str, Cliente] = {}
        self.carregar()

    def carregar(self) -> None:
        if not self.caminho.exists():
            return
        with open(self.caminho, encoding="utf-8") as f:
            for dados in json.load(f):
                c = Cliente(**dados)
                self._indice[c.cpf] = c

    def salvar(self) -> None:
        tmp = self.caminho.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump([asdict(c) for c in self._indice.values()], f,
                      ensure_ascii=False, indent=2)
        tmp.replace(self.caminho)

    def adicionar(self, **dados) -> Cliente:
        cliente = criar_cliente(**dados)
        if cliente.cpf in self._indice:
            raise ErroValidacao("Já existe cliente com este CPF.")
        self._indice[cliente.cpf] = cliente
        self.salvar()
        return cliente

    def buscar_cpf(self, cpf: str) -> Optional[Cliente]:
        return self._indice.get(formatar_cpf(cpf))

    def buscar_nome(self, prefixo: str) -> List[Cliente]:
        ordenada = merge_sort(self.todos(), lambda c: normalizar(c.nome))
        return busca_binaria_prefixo(ordenada, normalizar(prefixo),
                                     lambda c: normalizar(c.nome))

    def atualizar(self, cpf: str, **campos) -> Cliente:
        atual = self.buscar_cpf(cpf)
        if atual is None:
            raise ErroValidacao("Cliente não encontrado.")
        dados = {k: getattr(atual, k) for k in
                 ("cpf", "nome", "email", "telefone", "cidade", "data_nascimento")}
        dados.update({k: v for k, v in campos.items() if v})
        novo = criar_cliente(**dados)
        novo.data_cadastro = atual.data_cadastro
        self._indice[atual.cpf] = novo
        self.salvar()
        return novo

    def remover(self, cpf: str) -> bool:
        removido = self._indice.pop(formatar_cpf(cpf), None) is not None
        if removido:
            self.salvar()
        return removido

    def todos(self) -> List[Cliente]:
        return list(self._indice.values())


# --------------------------------------------------------------------------
# Relatórios
# --------------------------------------------------------------------------
def listagem(clientes: List[Cliente], ordem: str = "nome") -> List[Cliente]:
    chaves = {
        "nome": lambda c: normalizar(c.nome),
        "cidade": lambda c: (normalizar(c.cidade), normalizar(c.nome)),
        "idade": lambda c: c.nascimento(),
    }
    return merge_sort(clientes, chaves[ordem])


def por_cidade(clientes: List[Cliente]) -> Dict[str, List[Cliente]]:
    grupos: Dict[str, List[Cliente]] = {}
    for c in clientes:
        grupos.setdefault(c.cidade, []).append(c)
    return dict(sorted(grupos.items()))


def aniversariantes(clientes: List[Cliente], mes: int) -> List[Cliente]:
    do_mes = [c for c in clientes if c.nascimento().month == mes]
    return merge_sort(do_mes, lambda c: c.nascimento().day)


def estatisticas(clientes: List[Cliente], hoje: Optional[date] = None) -> dict:
    if not clientes:
        return {"total": 0}
    idades = [c.idade(hoje) for c in clientes]
    faixas = {"até 17": 0, "18-29": 0, "30-44": 0, "45-59": 0, "60+": 0}
    for i in idades:
        if i < 18:
            faixas["até 17"] += 1
        elif i < 30:
            faixas["18-29"] += 1
        elif i < 45:
            faixas["30-44"] += 1
        elif i < 60:
            faixas["45-59"] += 1
        else:
            faixas["60+"] += 1
    return {
        "total": len(clientes),
        "idade_media": round(sum(idades) / len(idades), 1),
        "idade_minima": min(idades),
        "idade_maxima": max(idades),
        "por_cidade": {k: len(v) for k, v in por_cidade(clientes).items()},
        "faixas_etarias": faixas,
    }


def exportar_csv(clientes: List[Cliente], caminho: Path) -> int:
    campos = ["cpf", "nome", "email", "telefone", "cidade",
              "data_nascimento", "data_cadastro"]
    with open(caminho, "w", newline="", encoding="utf-8-sig") as f:
        escritor = csv.DictWriter(f, fieldnames=campos, delimiter=";")
        escritor.writeheader()
        for c in clientes:
            escritor.writerow(asdict(c))
    return len(clientes)


# --------------------------------------------------------------------------
# Interface de linha de comando
# --------------------------------------------------------------------------
def mostrar(clientes: List[Cliente]) -> None:
    if not clientes:
        print("  (nenhum cliente encontrado)")
        return
    print(f"  {'CPF':<15}{'Nome':<28}{'Cidade':<18}{'Nasc.':<12}Idade")
    for c in clientes:
        print(f"  {c.cpf:<15}{c.nome[:26]:<28}{c.cidade[:16]:<18}"
              f"{c.data_nascimento:<12}{c.idade()}")


def pedir_cadastro(padrao: Optional[Cliente] = None) -> dict:
    def ler(rotulo: str, atual: str = "") -> str:
        sufixo = f" [{atual}]" if atual else ""
        return input(f"  {rotulo}{sufixo}: ").strip()
    p = padrao
    return {
        "cpf": p.cpf if p else ler("CPF"),
        "nome": ler("Nome completo", p.nome if p else ""),
        "email": ler("E-mail", p.email if p else ""),
        "telefone": ler("Telefone com DDD", p.telefone if p else ""),
        "cidade": ler("Cidade", p.cidade if p else ""),
        "data_nascimento": ler("Nascimento (dd/mm/aaaa)",
                               p.data_nascimento if p else ""),
    }


MENU = """
==== CADASTRO DE CLIENTES ====
 1) Cadastrar cliente        5) Listar (nome/cidade/idade)
 2) Buscar por CPF           6) Clientes por cidade
 3) Buscar por nome          7) Aniversariantes do mês
 4) Alterar / remover        8) Estatísticas
 9) Exportar CSV             0) Sair
"""


def main() -> None:
    repo = Repositorio()
    while True:
        print(MENU)
        opcao = input("Opção: ").strip()
        try:
            if opcao == "1":
                c = repo.adicionar(**pedir_cadastro())
                print(f"  Cadastrado: {c.nome}")
            elif opcao == "2":
                c = repo.buscar_cpf(input("  CPF: "))
                mostrar([c] if c else [])
            elif opcao == "3":
                mostrar(repo.buscar_nome(input("  Início do nome: ")))
            elif opcao == "4":
                cpf = input("  CPF: ")
                acao = input("  (a)lterar ou (r)emover? ").strip().lower()
                if acao == "r":
                    print("  Removido." if repo.remover(cpf) else "  Não encontrado.")
                elif acao == "a":
                    atual = repo.buscar_cpf(cpf)
                    if atual is None:
                        print("  Não encontrado.")
                    else:
                        print("  Enter mantém o valor atual.")
                        novos = pedir_cadastro(atual)
                        novos.pop("cpf")
                        repo.atualizar(cpf, **novos)
                        print("  Atualizado.")
            elif opcao == "5":
                ordem = input("  Ordem (nome/cidade/idade): ").strip() or "nome"
                mostrar(listagem(repo.todos(), ordem))
            elif opcao == "6":
                for cidade, lista in por_cidade(repo.todos()).items():
                    print(f"\n  {cidade} ({len(lista)})")
                    mostrar(listagem(lista))
            elif opcao == "7":
                mes = int(input("  Mês (1-12): "))
                mostrar(aniversariantes(repo.todos(), mes))
            elif opcao == "8":
                for k, v in estatisticas(repo.todos()).items():
                    print(f"  {k}: {v}")
            elif opcao == "9":
                n = exportar_csv(repo.todos(), Path("clientes.csv"))
                print(f"  {n} clientes exportados para clientes.csv")
            elif opcao == "0":
                print("Até logo!")
                break
            else:
                print("  Opção inválida.")
        except (ErroValidacao, ValueError, KeyError) as erro:
            print(f"  Erro: {erro}")


if __name__ == "__main__":
    main()
