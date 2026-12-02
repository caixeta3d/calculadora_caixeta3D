import json
import re
import html
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime
from zoneinfo import ZoneInfo

fontes = [
    ("Shopee", "Brasil", "shopee.com.br"),
    ("TikTok Shop", "Brasil", "tiktok.com"),
    ("Mercado Livre", "Brasil", "mercadolivre.com.br"),
    ("Etsy", "Internacional", "etsy.com"),
    ("Amazon", "Internacional", "amazon.com")
]

produtos = []
vistos = set()

def baixar(url):
    req = urllib.request.Request(
        url, headers={"User-Agent": "Mozilla/5.0"}
    )
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.read().decode("utf-8", errors="replace")

def objetos(x):
    if isinstance(x, dict):
        if "Product" in str(x.get("@type", "")):
            yield x
        for v in x.values():
            yield from objetos(v)
    elif isinstance(x, list):
        for v in x:
            yield from objetos(v)

def anuncio_valido(link, dominio):
    u = urllib.parse.urlparse(link)
    host = u.hostname or ""
    if not (host == dominio or host.endswith("." + dominio)):
        return False
    return bool(re.search(
        r"/listing/\d+|/dp/|/product/|/shop/pdp/|/p/MLB|/MLB-\d+|-i\.\d+\.\d+",
        u.path, re.I
    ))

for plataforma, regiao, dominio in fontes:
    termos = (
        ["impresso em 3D", "dragao articulado 3D", "vaso impresso 3D"]
        if regiao == "Brasil"
        else ["3D printed", "3D printed articulated", "3D printed decor"]
    )
    for termo in termos:
        consulta = urllib.parse.quote(
            f'site:{dominio} "{termo}"'
        )
        try:
            rss = baixar(
                "https://www.bing.com/search?format=rss&q=" + consulta
            )
            for item in ET.fromstring(rss).findall(".//item"):
                link = item.findtext("link", "")
                if link in vistos or not anuncio_valido(link, dominio):
                    continue
                vistos.add(link)
                try:
                    pagina = baixar(link)
                    blocos = re.findall(
                        r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
                        pagina, re.S | re.I
                    )
                    for bloco in blocos:
                        try:
                            dados = json.loads(bloco)
                        except Exception:
                            continue
                        for p in objetos(dados):
                            nome = str(p.get("name") or "")
                            descricao = str(p.get("description") or "")
                            texto = (nome + " " + descricao).lower()
                            if not re.search(
                                r"3d print|impress[ãa]o 3d|impress[oa]s? em 3d",
                                texto
                            ):
                                continue
                            if re.search(
                                r"\bstl\b|digital download|arquivo digital|filamento|impressora 3d",
                                nome.lower()
                            ):
                                continue
                            imagem = p.get("image", "")
                            if isinstance(imagem, list):
                                imagem = imagem[0] if imagem else ""
                            if isinstance(imagem, dict):
                                imagem = imagem.get("url", "")
                            oferta = p.get("offers", {})
                            if isinstance(oferta, list):
                                oferta = oferta[0] if oferta else {}
                            if not isinstance(oferta, dict):
                                continue
                            preco = oferta.get("price")
                            moeda = oferta.get("priceCurrency")
                            if not nome or preco is None or not moeda:
                                continue
                            if not str(imagem).startswith("https://"):
                                continue
                            if any(c in imagem for c in "\"'<>"):
                                continue
                            valor = f"{moeda} {preco}"
                            produtos.append({
                                "nome": html.escape(nome),
                                "titulo": html.escape(nome),
                                "categoria": "Impressao 3D",
                                "plataforma": plataforma,
                                "regiao": regiao,
                                "imagem": imagem,
                                "preco": html.escape(valor),
                                "custo": "A calcular",
                                "lucro": "A calcular",
                                "demanda": "Vendas nao verificadas",
                                "fonte": html.escape(link),
                                "link": link,
                                "validado": True
                            })
                except Exception as erro:
                    print(plataforma, erro)
        except Exception as erro:
            print(plataforma, erro)

if not produtos:
    raise RuntimeError(
        "Nenhum anuncio validado. Dados anteriores preservados."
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

print("Anuncios encontrados:", len(produtos))
