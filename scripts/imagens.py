"""Skill de imagens: escolhe a imagem de cada notícia.

Ordem de tentativa:
  1. Foto oficial da Prefeitura, só se USAR_FOTOS_OFICIAIS=sim (peça autorização antes)
  2. Foto gratuita do Pexels, só se houver PEXELS_API_KEY
  3. Capa ilustrada própria, que sempre funciona

Fotos de jornais nunca são usadas, porque têm dono.
"""
import os
from pathlib import Path

import requests

from gerar_capa import TEMAS, gerar_todas

PUBLIC = Path(__file__).resolve().parent.parent / "public"
FOTOS = PUBLIC / "images" / "fotos"
LIMITE = 6_000_000
EXTENSOES = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}

# O que procurar no Pexels para cada tema (em inglês o resultado é melhor).
BUSCA = {
    "natal": "christmas lights town", "encosta": "retaining wall construction", "agua": "stone fountain water",
    "chuva": "rain street", "transito": "city bus", "saude": "health clinic", "seguranca": "police lights",
    "educacao": "classroom", "dinheiro": "coins calculator", "cafe": "coffee beans", "acolhimento": "elderly care hands",
    "praca": "park bench", "esporte": "soccer ball field", "meioambiente": "forest mountains", "cultura": "drum music festival",
    "obras": "road construction", "camara": "microphone conference", "documento": "documents desk",
}


def _salvar(url, nome):
    r = requests.get(url, timeout=(10, 40), headers={"User-Agent": "leitor-de-noticias/1.0"})
    r.raise_for_status()
    extensao = EXTENSOES.get(r.headers.get("content-type", "").split(";")[0].strip().lower())
    if not extensao or len(r.content) > LIMITE:
        raise ValueError("arquivo não é uma foto utilizável")
    FOTOS.mkdir(parents=True, exist_ok=True)
    (FOTOS / f"{nome}.{extensao}").write_bytes(r.content)
    return f"images/fotos/{nome}.{extensao}"


def _pexels(tema, nome, chave):
    r = requests.get("https://api.pexels.com/v1/search", timeout=(10, 30), headers={"Authorization": chave},
                     params={"query": BUSCA[tema], "orientation": "landscape", "per_page": 15})
    r.raise_for_status()
    fotos = r.json().get("photos", [])
    if not fotos:
        raise ValueError("nenhuma foto encontrada")
    foto = fotos[int(nome, 16) % len(fotos)]  # varia a foto entre notícias do mesmo tema
    return _salvar(foto["src"]["large"], nome), f"Foto ilustrativa: {foto['photographer']} / Pexels"


def escolher(item, tema):
    """Devolve (url_imagem, credito_imagem). Nunca falha: no pior caso, usa a capa ilustrada."""
    if os.getenv("USAR_FOTOS_OFICIAIS", "").lower() == "sim" and item.get("imagem_original"):
        try:
            return _salvar(item["imagem_original"], item["id"]), "Foto: Prefeitura de Ouro Preto"
        except (requests.RequestException, ValueError, OSError) as erro:
            print(f"  aviso: foto oficial indisponível ({erro})")
    chave = os.getenv("PEXELS_API_KEY")
    if chave and tema in BUSCA:
        try:
            return _pexels(tema, item["id"], chave)
        except (requests.RequestException, ValueError, KeyError, OSError) as erro:
            print(f"  aviso: Pexels indisponível ({erro})")
    tema = tema if tema in TEMAS else "geral"
    if not (PUBLIC / "images" / "capas" / f"{tema}.svg").exists():
        gerar_todas()
    return f"images/capas/{tema}.svg", ""
