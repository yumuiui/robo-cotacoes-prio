"""Rode com: python -m unittest testes -v"""
import json
import os
import tempfile
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from unittest.mock import patch

import pandas as pd
import requests

import portal_demo
from agente import CAMPOS, Agente, ErroAgente
from leitura import SessaoVencida, ler_lista
from padronizacao import extrair_pn
from robo import criar_agente, executar


class Padronizacao(unittest.TestCase):
    def test_part_number(self):
        casos = [
            ("PHMETRO -13A20PH 999PH METROHM", "999PH"),          # faixa de medição não é PN
            ("PHMETRO -13A20PH METROHM", ""),                     # só a faixa, sem PN
            ("COMPRESSOR,9XX-11-2AB-3C,BITZER", "9XX-11-2AB-3C"),
            ("ORIFICIO FLUXO 9988776 ALFA LAVAL", "9988776"),
            ("CASSETTE,TAPE,XX-999,BLK/WHT,BROTHER,9mm", "XX-999"),
            ("PINO ZINC 3/16POL 4POL", ""),                       # só medidas
            ("ABRACADEIRA PA66 PT 65MM 240MM", ""),               # PA66 é material
            ("VALVULA ESF 2POL AC A105N", ""),                    # A105N é aço
            ("CONEXAO 1/4NPT INOX", ""),                          # rosca
            ("ENTREGA 00000000000191", ""),                       # tamanho de CNPJ
        ]
        for descricao, esperado in casos:
            with self.subTest(descricao):
                self.assertEqual(extrair_pn(descricao)[0], esperado)


class Robo(unittest.TestCase):
    def setUp(self):
        self.servidor, self.base = portal_demo.iniciar()
        self.tmp = tempfile.TemporaryDirectory()
        self.pasta = Path(self.tmp.name)

    def tearDown(self):
        self.servidor.shutdown()
        self.servidor.server_close()
        self.tmp.cleanup()

    def rodar(self, **k):
        with requests.Session() as http:
            return executar(http, self.base, self.pasta, **k)

    def test_le_e_gera_planilha(self):
        r = self.rodar()
        self.assertEqual((r["cotacoes"], r["lidas"], r["puladas"]), (3, 2, 1))
        planilha = pd.read_excel(self.pasta / "cotacoes.xlsx", sheet_name="Itens")
        self.assertEqual(len(planilha), 4)
        self.assertEqual(r["linhas"][0]["Quantidade"], "2")
        self.assertEqual(r["linhas"][0]["Data limite"], "15/01/2030")
        self.assertEqual(r["linhas"][0]["Descrição"], "PHMETRO DE BANCADA COM ELETRODO")

    def test_nao_repete_cotacao(self):
        self.rodar()
        r = self.rodar()
        self.assertEqual(r["lidas"], 0)
        self.assertEqual(len(r["linhas"]), 4)

    def test_abre_novas_so_quando_pedido(self):
        self.assertEqual(self.rodar(abrir_novas=True)["lidas"], 3)

    def test_sessao_vencida(self):
        with self.assertRaises(SessaoVencida):
            ler_lista("<html>Sessão encerrada por inatividade</html>")


class ApiFalsa(BaseHTTPRequestHandler):
    """Imita a API: responde um item com PN certo e outro com PN inventado."""
    recebidos = []

    def do_POST(self):
        self.recebidos.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        if (self.headers.get("Authorization") or "").endswith("errada"):
            codigo, corpo = 401, {"type": "error", "error": {"type": "authentication_error", "message": "x"}}
        else:
            base = dict.fromkeys(CAMPOS, "")
            itens = [{**base, "item": 10, "part_number": "999PH", "quantidade": "2"},
                     {**base, "item": 20, "part_number": "INVENTADO-1"}]
            codigo, corpo = 200, {
                "id": "msg_1", "type": "message", "role": "assistant", "model": "m", "stop_sequence": None,
                "content": [{"type": "text", "text": json.dumps({"itens": itens})}], "stop_reason": "end_turn",
                "usage": {"input_tokens": 1000, "output_tokens": 100}}
        dados = json.dumps(corpo).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def log_message(self, *args):
        pass


class LeituraPorAgente(unittest.TestCase):
    HTML = "<p>Linha: 10 PHMETRO 999PH METROHM 2 UN</p><p>Linha: 20 ABRACADEIRA PA66</p>"

    def setUp(self):
        ApiFalsa.recebidos.clear()
        self.api = ThreadingHTTPServer(("127.0.0.1", 0), ApiFalsa)
        Thread(target=self.api.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.api.server_port}"

    def tearDown(self):
        self.api.shutdown()
        self.api.server_close()

    def test_descarta_codigo_que_nao_esta_no_texto(self):
        for modelo in ("claude-opus-5-5", "claude-haiku-5-5"):
            with self.subTest(modelo):
                agente = Agente("teste", modelo, base_url=self.url)
                itens = agente.ler_itens(self.HTML, "1")
                self.assertEqual([i["part_number"] for i in itens], ["999PH", ""])
                self.assertEqual(len(agente.descartados), 1)
                self.assertGreater(agente.custo, 0)

    def test_chave_invalida(self):
        with self.assertRaisesRegex(ErroAgente, "inválida"):
            Agente("errada", base_url=self.url).ler_itens(self.HTML, "1")


class Configuracao(unittest.TestCase):
    def criar(self, **env):
        with patch.dict(os.environ, {"LEITURA": "", "ANTHROPIC_API_KEY": "", "MODELO": "", **env}):
            return criar_agente()

    def test_padrao_sao_as_regras(self):
        self.assertIsNone(self.criar())

    def test_agente(self):
        self.assertEqual(self.criar(LEITURA="agente", ANTHROPIC_API_KEY="x").modelo, "claude-opus-5-5")

    def test_erros_claros(self):
        for env in ({"LEITURA": "agente"}, {"LEITURA": "outra"},
                    {"LEITURA": "agente", "ANTHROPIC_API_KEY": "x", "MODELO": "y"}):
            with self.subTest(env), self.assertRaisesRegex(ValueError, ".env"):
                self.criar(**env)


if __name__ == "__main__":
    unittest.main()
