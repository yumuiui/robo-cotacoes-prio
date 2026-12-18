"""Portal de compras fictício, com a mesma estrutura de tabelas que o robô lê.

Todas as cotações, códigos e locais são inventados.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import parse_qs

COTACOES = {
    "9000001": ("Peças para laboratório", "15/01/2030 18:00", [
        ("10", "MAT-0001", "PHMETRO -13A20PH 999PH METROHM", "PHMETRO DE BANCADA COM ELETRODO", "2", "UN"),
        ("20", "MAT-0002", "ABRACADEIRA PA66 PT 65MM 240MM", "", "100", "UN"),
    ]),
    "9000002": ("Manutenção de compressores", "20/01/2030 12:00", [
        ("10", "MAT-0003", "COMPRESSOR,9XX-11-2AB-3C,BITZER", "", "1", "UN"),
        ("20", "MAT-0004", "VALVULA ESF 2POL AC A105N", "VALVULA ESFERA 2 POL ACO CARBONO", "4", "UN"),
    ]),
    "9000003": ("Cotação ainda não aberta", "25/01/2030 17:00", [
        ("10", "MAT-0005", "ORIFICIO FLUXO 9988776 ALFA LAVAL", "", "3", "UN"),
    ]),
}
NAO_VISUALIZADAS = {"9000003"}


def _tabela(id_tabela, codigos):
    linhas = "".join(
        f"<tr><td><a onclick=\"cotacaoVisualizar('{c}')\">{c}</a></td><td>{COTACOES[c][0]}</td>"
        f"<td>EMPRESA DEMO</td><td>Base Fictícia - RJ</td><td>{COTACOES[c][1]}</td></tr>"
        for c in codigos)
    return (f"<table id='{id_tabela}'><tr><td>Cotação</td><td>Referência</td><td>Empresa</td>"
            f"<td>Local</td><td>Fechamento</td></tr>{linhas}</table>")


def _detalhe(codigo):
    blocos = "".join(
        f"<p>Linha:</p><p>{n}</p><p>{mat}</p><p>{curta}{' Texto Longo: ' + longa if longa else ''}</p>"
        f"<p>Quantidade</p><p>{qtd} {un}</p><p>Local de Entrega: Base Fictícia - RJ</p>"
        for n, mat, curta, longa, qtd, un in COTACOES[codigo][2])
    return f"<html><body>{blocos}</body></html>"


class Portal(BaseHTTPRequestHandler):
    def _responder(self, html):
        corpo = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        vistas = [c for c in COTACOES if c not in NAO_VISUALIZADAS]
        self._responder(_tabela("tabela_1", sorted(NAO_VISUALIZADAS)) + _tabela("tabela_5", vistas))

    def do_POST(self):
        dados = parse_qs(self.rfile.read(int(self.headers["Content-Length"])).decode())
        self._responder(_detalhe(dados["codigo"][0]))

    def log_message(self, *args):
        pass


def iniciar():
    """Sobe o portal numa porta livre, só neste computador."""
    servidor = ThreadingHTTPServer(("127.0.0.1", 0), Portal)
    Thread(target=servidor.serve_forever, daemon=True).start()
    return servidor, f"http://127.0.0.1:{servidor.server_port}"
