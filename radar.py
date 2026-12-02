import json
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime
from zoneinfo import ZoneInfo

fontes = [
    ("Shopee", "Brasil", "site:shopee.com.br"),
    ("TikTok Shop", "Brasil", "site:tiktok.com/shop"),
    ("Mercado Livre", "Brasil", "site:mercadolivre.com.br"),
    ("Etsy", "Internacional", "site:etsy.com"),
    ("MakerWorld", "Internacional", "site:makerworld.com"),
    ("Printables", "Internacional", "site:printables.com")
]

produtos = []
vistos = set()
sucessos = 0

for fonte, regiao, site in fontes:
    termo = "impressão 3D" if regiao == "Brasil" else "3D printed"
    consulta = urllib.parse.quote(site + " " + termo)
    url = "https://www.bing.com/search?format=rss&q=" + consulta

    try:
        req = urllib.request.Request(
            url, headers={"User-Agent": "Mozilla/5.0"}
        )
        with urllib.request.urlopen(req, timeout=30) as resposta:
            raiz = ET.fromstring(resposta.read())

        sucessos += 1
        for item in raiz.findall(".//item"):
            nome = item.findtext("title", "").strip()
            link = item.findtext("link", "")

            if not nome or not link or link in vistos:
                continue

            vistos.add(link)
            produtos.append({
                "nome": nome,
                "regiao": regiao,
                "preco": "Não verificado",
                "lucro": "Não calculado",
                "demanda": "Resultado de pesquisa; vendas não verificadas",
                "fonte": fonte + " | " + link
            })

    except Exception as erro:
        print(fonte, erro)

if not sucessos or not produtos:
    raise RuntimeError("Nenhum resultado. Dados anteriores preservados.")

dados = {
    "atualizacao": datetime.now(
        ZoneInfo("America/Sao_Paulo")
    ).strftime("%d/%m/%Y %H:%M"),
    "produtos": produtos
}

with open("mercado.json", "w", encoding="utf-8") as arquivo:
    json.dump(dados, arquivo, ensure_ascii=False, indent=2)

print("Resultados coletados:", len(produtos))
