"""Testes automatizados. Execute com:  python -m unittest -v"""
import tempfile
import unittest
from datetime import date
from pathlib import Path

import sistema_cadastro as sc

CPFS = ["529.982.247-25", "111.444.777-35", "390.533.447-05"]


def dados(cpf=CPFS[0], nome="Maria da Silva", cidade="São Paulo",
          nasc="15/03/1990"):
    return dict(cpf=cpf, nome=nome, email="maria@exemplo.com",
                telefone="(11) 91234-5678", cidade=cidade,
                data_nascimento=nasc)


class TestValidacoes(unittest.TestCase):
    def test_cpf_valido(self):
        for cpf in CPFS:
            self.assertTrue(sc.validar_cpf(cpf), cpf)

    def test_cpf_invalido(self):
        for cpf in ["529.982.247-24", "111.111.111-11", "123", ""]:
            self.assertFalse(sc.validar_cpf(cpf), cpf)

    def test_email_e_telefone(self):
        self.assertTrue(sc.validar_email("a.b@dominio.com.br"))
        self.assertFalse(sc.validar_email("sem-arroba.com"))
        self.assertTrue(sc.validar_telefone("(11) 3456-7890"))
        self.assertFalse(sc.validar_telefone("12345"))

    def test_data(self):
        self.assertEqual(sc.converter_data("29/02/2000"), date(2000, 2, 29))
        with self.assertRaises(sc.ErroValidacao):
            sc.converter_data("31/02/2000")
        with self.assertRaises(sc.ErroValidacao):
            sc.converter_data("01/01/2999")


class TestAlgoritmos(unittest.TestCase):
    def test_merge_sort(self):
        self.assertEqual(sc.merge_sort([5, 2, 9, 1, 5, 6]), [1, 2, 5, 5, 6, 9])
        self.assertEqual(sc.merge_sort([]), [])

    def test_merge_sort_estavel(self):
        itens = [("b", 1), ("a", 1), ("c", 0)]
        self.assertEqual(sc.merge_sort(itens, lambda x: x[1]),
                         [("c", 0), ("b", 1), ("a", 1)])

    def test_busca_binaria_prefixo(self):
        lista = ["ana", "ananias", "bruno", "carla", "caio"]
        lista.sort()
        self.assertEqual(sc.busca_binaria_prefixo(lista, "ana"),
                         ["ana", "ananias"])
        self.assertEqual(sc.busca_binaria_prefixo(lista, "z"), [])


class TestRepositorio(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.arq = Path(self.tmp.name) / "c.json"
        self.repo = sc.Repositorio(self.arq)

    def tearDown(self):
        self.tmp.cleanup()

    def test_cadastro_e_persistencia(self):
        self.repo.adicionar(**dados())
        outro = sc.Repositorio(self.arq)  # recarrega do arquivo
        self.assertEqual(len(outro.todos()), 1)
        self.assertEqual(outro.buscar_cpf("52998224725").nome, "Maria da Silva")

    def test_cpf_duplicado(self):
        self.repo.adicionar(**dados())
        with self.assertRaises(sc.ErroValidacao):
            self.repo.adicionar(**dados())

    def test_dado_invalido(self):
        with self.assertRaises(sc.ErroValidacao):
            self.repo.adicionar(**dados(cpf="111.111.111-11"))

    def test_busca_por_nome_ignora_acento(self):
        self.repo.adicionar(**dados(nome="José Almeida"))
        self.repo.adicionar(**dados(cpf=CPFS[1], nome="Joana Costa"))
        self.repo.adicionar(**dados(cpf=CPFS[2], nome="Pedro Lima"))
        achados = self.repo.buscar_nome("jo")
        self.assertEqual([c.nome for c in achados],
                         ["Joana Costa", "José Almeida"])

    def test_atualizar_e_remover(self):
        self.repo.adicionar(**dados())
        novo = self.repo.atualizar("52998224725", cidade="campinas")
        self.assertEqual(novo.cidade, "Campinas")
        self.assertTrue(self.repo.remover("529.982.247-25"))
        self.assertFalse(self.repo.remover("529.982.247-25"))


class TestRelatorios(unittest.TestCase):
    def setUp(self):
        self.clientes = [
            sc.criar_cliente(**dados(CPFS[0], "Maria Silva", "Itapetininga", "10/03/1990")),
            sc.criar_cliente(**dados(CPFS[1], "Ana Souza", "Capão Bonito", "25/03/2000")),
            sc.criar_cliente(**dados(CPFS[2], "Carlos Reis", "Itapetininga", "01/12/1960")),
        ]

    def test_listagem_por_nome(self):
        nomes = [c.nome for c in sc.listagem(self.clientes, "nome")]
        self.assertEqual(nomes, ["Ana Souza", "Carlos Reis", "Maria Silva"])

    def test_por_cidade(self):
        g = sc.por_cidade(self.clientes)
        self.assertEqual({k: len(v) for k, v in g.items()},
                         {"Capão Bonito": 1, "Itapetininga": 2})

    def test_aniversariantes(self):
        marco = sc.aniversariantes(self.clientes, 3)
        self.assertEqual([c.nome for c in marco], ["Maria Silva", "Ana Souza"])

    def test_estatisticas(self):
        est = sc.estatisticas(self.clientes, hoje=date(2026, 6, 1))
        self.assertEqual(est["total"], 3)
        self.assertEqual(est["idade_minima"], 26)
        self.assertEqual(est["idade_maxima"], 65)
        self.assertEqual(est["faixas_etarias"]["60+"], 1)
        self.assertEqual(sc.estatisticas([])["total"], 0)

    def test_exportar_csv(self):
        with tempfile.TemporaryDirectory() as d:
            caminho = Path(d) / "x.csv"
            self.assertEqual(sc.exportar_csv(self.clientes, caminho), 3)
            self.assertEqual(len(caminho.read_text(encoding="utf-8-sig").splitlines()), 4)


if __name__ == "__main__":
    unittest.main()
