"""Padronização: acha fabricante e part number (PN) no meio da descrição.

PN é o código que o fabricante dá à peça. O portal não tem campo para ele.
Na dúvida o campo fica vazio: um PN errado leva a cotar a peça errada.
São regras fixas, sem uso de IA. No modo agente, quem separa é agente.py.
"""
import re

FABRICANTES = ["ALFA LAVAL", "BITZER", "BROTHER", "CATERPILLAR", "DANFOSS", "EMERSON",
               "METROHM", "MSA", "PARKER", "SCANIA", "SIEMENS"]

RE_DIMENSAO = re.compile(r"(POL|MM|CM|MT|KG|PSI|BAR|VDC|VAC|RPM|L/H|M3/H|°|º|%|\bV\b|\bW\b|\bL\b)", re.I)
RE_MATERIAL = re.compile(r"^(?:A\d{3}[A-Z]*|AISI\S*|ASTM\S*|SAF\d*|PA\d+|PP|PVC|PEAD|INOX|CF8M|F316|WCB)$", re.I)
UNIDADES = "mm|cm|m|km|kg|g|mg|t|l|ml|h|min|s|v|w|kw|a|ma|bar|psi|pol|in|ft|hz|khz|rpm|c|f|k|pa|kpa|mpa|nm|un|pc|cx|jg"
RE_MEDIDA = re.compile(rf"^[\d.,]+\s*(?:{UNIDADES})(?:/(?:{UNIDADES}))?$", re.I)
RE_ROSCA = re.compile(r"^\d+([./]\d+)?\s*(NPT|NPTF|BSP|BSPT|GAS|UNC|UNF|BSW)$", re.I)
RE_FAIXA = re.compile(r"^-\d+A\d+", re.I)  # faixa de medição: -13A20PH vai de -13 a 20
RE_MISTO = re.compile(r"^(?=.*[A-Z])(?=.*\d)[A-Z0-9][A-Z0-9\-./]{3,}$", re.I)


def _parece_pn(trecho, tem_fabricante):
    if any((RE_DIMENSAO.search(trecho), RE_MATERIAL.match(trecho),
            RE_MEDIDA.match(trecho), RE_ROSCA.match(trecho))):
        return False
    if trecho.isdigit():  # evita confundir com CPF e CNPJ, que são maiores
        return 6 <= len(trecho) <= 10
    # Sem fabricante por perto, exige um código mais longo.
    return bool(RE_MISTO.match(trecho)) and len(trecho) >= (5 if tem_fabricante else 6)


def extrair_pn(descricao, descricao_longa=""):
    """Devolve (part number, fabricante). Vazio quando não dá para afirmar."""
    texto = f"{descricao} {descricao_longa}"
    fabricante = next((f for f in FABRICANTES if re.search(rf"\b{re.escape(f)}\b", texto, re.I)), "")
    alvo = re.split(rf"\b{re.escape(fabricante)}\b", descricao, flags=re.I)[0] if fabricante else descricao
    for trecho in reversed(re.split(r"[\s,;]+", alvo)):
        if RE_FAIXA.match(trecho):
            continue
        trecho = trecho.strip("/-.")
        if trecho and _parece_pn(trecho, bool(fabricante)):
            return trecho, fabricante
    return "", fabricante


def padronizar(item, cotacao):
    """Junta item e cotação em uma linha, sempre com as mesmas colunas."""
    if "part_number" in item:  # o agente já separou
        pn, fabricante = item["part_number"], item["fabricante"]
    else:
        pn, fabricante = extrair_pn(item["descricao"], item["descricao_longa"])
    data, _, hora = cotacao["fechamento"].partition(" ")
    return {
        "Cotação": item["cotacao"], "Item": item["item"], "Part number": pn, "Fabricante": fabricante,
        "Descrição": item["descricao_longa"] or item["descricao"],
        "Quantidade": item["quantidade"], "Unidade": item["unidade"],
        "Data limite": data, "Hora limite": hora, "Local de entrega": item["local_entrega"],
    }
