import os
import json
import re
import html
import urllib.request
import urllib.parse
from datetime import datetime
from zoneinfo import ZoneInfo

chave = os.environ.get("SERPAPI_KEY")

if not chave:
    raise RuntimeError("SERPAPI_KEY nao configurada")

pesquisas = [
    ("Brasil", "br", "pt", "produtos impressos em 3D"),
    ("Brasil", "br", "pt", "decoracao impressa em 3D"),
    ("Brasil", "br", "pt", "brinquedos impressos em 3D"),
    ("Internacional", "us", "en", "3D printed products"),
    ("Internacional", "us", "en", "3D printed home decor"),
    ("Internacional", "us", "en", "3D printed articulated toys")
]

produtos = []
vistos = set()

def seguro(url):
    return (
        isinstance(url, str)
        and url.startswith("https://")
        and not any(c in url for c in "\"'<>")
    )

for regiao, pais, idioma, termo in pesquisas:
    parametros = urllib.parse.urlencode({
        "engine": "google_shopping",
        "q": termo,
        "gl": pais,
        "hl": idioma,
        "api_key": chave
    })

    try:
        url = "https://serpapi.com/search.json?" + parametros
        with urllib.request.urlopen(url, timeout=60) as resposta:
            dados = json.load(resposta)

        if dados.get("error"):
            print("Falha na consulta:", termo)
            continue

        for p in dados.get("shopping_results", []):
            nome = str(p.get("title") or "")
            preco = str(p.get("price") or "")
            loja = str(p.get("source") or "")
            imagem = p.get("thumbnail") or p.get("serpapi_thumbnail")
            link = p.get("product_link") or p.get("link")

            if not re.search(
                r"3d print|impress[ãa]o 3d|impress[oa]s? em 3d",
                nome, re.I
            ):
                continue

            if re.search(
                r"\bstl\b|\b3mf\b|filamento|filament|digital download|arquivo digital|impressora|3d printer",
                nome, re.I
            ):
                continue

            if not nome or not preco or not loja:
                continue

            if not seguro(imagem) or not seguro(link):
                continue

            identificador = (regiao, nome.lower(), loja)

            if identificador in vistos:
                continue

            vistos.add(identificador)

            avaliacoes = p.get("reviews")
            demanda = "Vendas nao verificadas"

            if isinstance(avaliacoes, int):
                demanda = f"{avaliacoes} avaliacoes; vendas nao verificadas"

            produtos.append({
                "nome": html.escape(nome),
                "titulo": html.escape(nome),
                "categoria": "Impressao 3D",
                "plataforma": html.escape(loja),
                "regiao": regiao,
                "imagem": imagem,
                "preco": html.escape(preco),
                "custo": "A calcular",
                "lucro": "A calcular",
                "demanda": demanda,
                "fonte": html.escape(link),
                "link": link,
                "validado": True
            })

    except Exception as erro:
        print("Falha:", termo, type(erro).__name__)

if not produtos:
    raise RuntimeError(
        "Nenhum produto encontrado. Dados anteriores preservados."
    )

agora = datetime.now(
    ZoneInfo("America/Sao_Paulo")
).strftime("%d/%m/%Y %H:%M")

with open("mercado.json", "w", encoding="utf-8") as f:
    json.dump({
        "atualizado": agora,
        "atualizacao": agora,
        "produtos": produtos
    }, f, ensure_ascii=False, indent=2)

print("Produtos encontrados:", len(produtos))
