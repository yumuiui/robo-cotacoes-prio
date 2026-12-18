"""Lê as cotações, padroniza os itens e gera uma planilha.

    python robo.py          portal fictício, não precisa de conta
    python robo.py --prio   portal real, depois de rodar login.py

A leitura é feita por regras ou por agente, conforme o arquivo .env.
"""
import argparse
import json
import os
import sys
from pathlib import Path

import pandas as pd
import requests
from dotenv import load_dotenv

import portal_demo
from leitura import SessaoVencida, ler_itens, ler_lista
from padronizacao import padronizar

AQUI = Path(__file__).parent
SESSAO = AQUI / "sessao.json"
BASE_PRIO = "https://suprimentos.prio.semapi.com.br/smart"


def carregar_diario(arquivo):
    """O diário guarda o que já foi lido, para não abrir a mesma cotação de novo."""
    if not arquivo.exists():
        return {}
    registros = (json.loads(l) for l in arquivo.read_text(encoding="utf-8").splitlines() if l.strip())
    return {r["cotacao"]: r["itens"] for r in registros}


def executar(http, base, pasta, abrir_novas=False, ler=ler_itens):
    """`ler` é quem transforma a página em itens: as regras ou o agente."""
    pasta.mkdir(parents=True, exist_ok=True)
    arquivo = pasta / "diario.jsonl"
    diario = carregar_diario(arquivo)

    resposta = http.get(f"{base}/main.php?h=FCOTRE", timeout=60)
    resposta.raise_for_status()
    cotacoes = ler_lista(resposta.text)
    lidas = puladas = 0
    for c in cotacoes:
        if c["cotacao"] in diario:
            continue
        # Abrir uma cotação nova muda a situação dela no portal, sem volta.
        if c["situacao"] == "NAO_VISUALIZADA" and not abrir_novas:
            puladas += 1
            continue
        r = http.post(f"{base}/usemolPopUp.php/CotacaoVisualizar", data={"codigo": c["cotacao"]}, timeout=60)
        r.raise_for_status()
        itens = ler(r.text, c["cotacao"])
        if not itens:
            print(f"Aviso: nenhum item lido na cotação {c['cotacao']}. O layout pode ter mudado.")
            continue
        diario[c["cotacao"]] = itens
        # Grava a cada cotação: se o robô parar no meio, nada se perde.
        with arquivo.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"cotacao": c["cotacao"], "itens": itens}, ensure_ascii=False) + "\n")
        lidas += 1

    linhas = [padronizar(i, c) for c in cotacoes for i in diario.get(c["cotacao"], [])]
    with pd.ExcelWriter(pasta / "cotacoes.xlsx", engine="openpyxl") as planilha:
        pd.DataFrame(linhas).to_excel(planilha, sheet_name="Itens", index=False)
        pd.DataFrame(cotacoes).to_excel(planilha, sheet_name="Cotações", index=False)
    return {"cotacoes": len(cotacoes), "lidas": lidas, "puladas": puladas, "linhas": linhas}


def sessao_prio():
    if not SESSAO.exists():
        raise SessaoVencida("Faça o login primeiro: python login.py")
    http = requests.Session()
    for c in json.loads(SESSAO.read_text(encoding="utf-8"))["cookies"]:
        http.cookies.set(c["name"], c["value"], domain=c["domain"], path=c.get("path", "/"))
    return http


def criar_agente():
    """Devolve o agente configurado no .env, ou None para usar as regras."""
    leitura = (os.getenv("LEITURA") or "regras").strip().lower()
    if leitura == "regras":
        return None
    if leitura != "agente":
        raise ValueError("No .env, LEITURA deve ser regras ou agente.")
    from agente import MODELO_PADRAO, Agente  # só carrega a biblioteca se for usar
    return Agente((os.getenv("ANTHROPIC_API_KEY") or "").strip(), (os.getenv("MODELO") or MODELO_PADRAO).strip())


def main():
    load_dotenv(AQUI / ".env", override=True)
    ap = argparse.ArgumentParser(description="Robô de leitura de cotações")
    ap.add_argument("--prio", action="store_true", help="usa o portal real")
    ap.add_argument("--abrir-novas", action="store_true", help="abre também as não visualizadas")
    args = ap.parse_args()
    servidor = None
    try:
        agente = criar_agente()
        # Cada tipo de leitura tem seu diário, para uma não se misturar com a outra.
        pasta = AQUI / "saida" / (("prio" if args.prio else "demo") + (f"-{agente.modelo}" if agente else ""))
        if args.prio:
            http, base = sessao_prio(), BASE_PRIO
        else:
            servidor, base = portal_demo.iniciar()
            http = requests.Session()
        r = executar(http, base, pasta, args.abrir_novas, agente.ler_itens if agente else ler_itens)
    except (SessaoVencida, ValueError) as erro:
        print(erro, file=sys.stderr)
        return 2
    except requests.RequestException as erro:
        print(f"Não consegui acessar o portal: {erro}", file=sys.stderr)
        return 3
    except PermissionError:
        print("Feche a planilha no Excel e rode de novo.", file=sys.stderr)
        return 4
    finally:
        if servidor:
            servidor.shutdown()
            servidor.server_close()
    if not r["cotacoes"]:
        print("Nenhuma cotação encontrada. Confira se o portal mudou.")
        return 1
    print(f"{r['cotacoes']} cotações na lista, {r['lidas']} lidas agora, {r['puladas']} novas não abertas")
    for l in r["linhas"]:
        print(f"  {l['Cotação']} item {l['Item']}: PN {l['Part number'] or '(vazio)'} | {l['Fabricante'] or '-'}")
    if agente:
        print(f"Leitura por agente ({agente.modelo}), custo estimado US$ {agente.custo:.4f}")
        for d in agente.descartados:
            print(f"  apagado por não constar no texto: {d}")
    print(f"Planilha: {pasta / 'cotacoes.xlsx'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
