"""Leitura: transforma as páginas do portal em dados organizados.

Somente leitura: não confirma participação, não recusa e não envia proposta.
"""
import re

from bs4 import BeautifulSoup

# As tabelas são achadas pelo id, que muda menos que os textos da tela.
TABELAS = {"tabela_1": "NAO_VISUALIZADA", "tabela_5": "VISUALIZADA_SEM_RESPOSTA"}

# Com a sessão vencida o portal responde 200 e mostra a tela de login.
# Por isso a queda é percebida pelo conteúdo, não pelo código HTTP.
MARCAS_DE_SESSAO_VENCIDA = ("auth-angular", "Sessão encerrada por inatividade")

RE_QUANTIDADE = re.compile(r"([\d.,]+)\s+(UN|PC|M|KG|CJ|L|MT|CX|JG|SC)\b")


class SessaoVencida(RuntimeError):
    pass


def abrir(html):
    if any(marca in html for marca in MARCAS_DE_SESSAO_VENCIDA):
        raise SessaoVencida("O portal devolveu a tela de login. Rode: python login.py")
    return BeautifulSoup(html, "html.parser")


def _texto(celula):
    return re.sub(r"\s+", " ", celula.get_text(" ", strip=True))


def ler_lista(html):
    """Lê as tabelas de cotações recebidas."""
    sopa, cotacoes = abrir(html), []
    for id_tabela, situacao in TABELAS.items():
        tabela = sopa.find("table", id=id_tabela)
        for linha in tabela.find_all("tr") if tabela else []:
            celulas = linha.find_all("td")
            if len(celulas) < 5:
                continue
            link = celulas[0].find("a")
            achado = re.search(r"cotacaoVisualizar\('(\d+)'\)", link.get("onclick", "") if link else "")
            achado = achado or re.search(r"(\d{6,})", _texto(celulas[0]))
            if not achado:  # o cabeçalho também usa <td>
                continue
            cotacoes.append({
                "cotacao": achado[1], "referencia": _texto(celulas[1]), "empresa": _texto(celulas[2]),
                "local_entrega": _texto(celulas[3]), "fechamento": _texto(celulas[4]), "situacao": situacao,
            })
    return cotacoes


def ler_itens(html, cotacao):
    """Lê os itens de uma cotação aberta."""
    sopa = abrir(html)
    for tag in sopa(["script", "style", "noscript"]):
        tag.decompose()
    texto = re.sub(r"[ \t]+", " ", sopa.get_text("\n"))
    itens = []
    for bloco in re.split(r"Linha:\s*", texto)[1:]:
        numero = re.match(r"(\d+)\s*\n\s*(\S+)", bloco)
        quantidade = RE_QUANTIDADE.search(bloco[bloco.find("Quantidade"):] if "Quantidade" in bloco else bloco)
        entrega = re.search(r"Local de Entrega:\s*([^\n]+)", bloco)
        descricao = re.sub(r"^\d+\s*\n\s*\S+\s*\n?", "", bloco)
        descricao = re.sub(r"\s+", " ", re.split(r"Quantidade|Local de Entrega", descricao)[0]).strip()
        curta, _, longa = descricao.partition("Texto Longo:")
        itens.append({
            "cotacao": cotacao, "item": int(numero[1]) if numero else None,
            "codigo_material": numero[2] if numero else "",
            "descricao": curta.strip(), "descricao_longa": longa.strip(),
            "quantidade": quantidade[1] if quantidade else "", "unidade": quantidade[2] if quantidade else "",
            "local_entrega": entrega[1].strip() if entrega else "",
        })
    return itens
