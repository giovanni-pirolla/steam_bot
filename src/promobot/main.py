import time
from collections import Counter

import requests
from bs4 import BeautifulSoup

URL = "https://store.steampowered.com/search/results/"
HEADERS = {"User-Agent": "promobot/0.1 (projeto de estudo)"}

# limites de busca
MAX_PAGINAS = 5
POR_PAGINA = 50
PAUSA_SEGUNDOS = 2

# limites de envio
DESCONTO_MINIMO = 50

PARAMS_BASE = {
    "query": "",
    "infinite": 1,
    "specials": 1,
    "category1": 998,
    "hidef2p": 1,
    "supportedlang": "brazilian",
    "cc": "br",
    "l": "brazilian",
}


def buscar_pagina(sessao, inicio):
    params = {**PARAMS_BASE, "start": inicio, "count": POR_PAGINA}
    response = sessao.get(URL, params=params, timeout=15)
    response.raise_for_status()
    dados = response.json()
    if dados.get("success") != 1:
        raise RuntimeError(f"Resposta inesperada: success={dados.get('success')}")
    soup = BeautifulSoup(dados["results_html"], "html.parser")
    return soup.select("a.search_result_row")


def interpretar(cartao):
    appid = cartao.get("data-ds-appid")
    bloco = cartao.select_one(".discount_block[data-discount]")
    if not appid or bloco is None:
        return None
    try:
        return {
            "appid": appid,
            "nome": cartao.select_one(".title").get_text(strip=True),
            "desconto": int(bloco["data-discount"]),
            "preco_final_centavos": int(bloco["data-price-final"]),
        }
    except (AttributeError, KeyError, ValueError):
        return None





if __name__ == "__main__":
    itens, invalidos = coletar()
    print(f"{len(itens)} itens | {invalidos} cartões inválidos")

    distribuicao = Counter(i["desconto"] // 10 * 10 for i in itens)
    for faixa in sorted(distribuicao):
        print(f"{faixa:>3}%+: {distribuicao[faixa]}")

    a_enviar = [i for i in itens if i["desconto"] >= DESCONTO_MINIMO]
    print(f"{len(a_enviar)} passariam do desconto mínimo de {DESCONTO_MINIMO}%")