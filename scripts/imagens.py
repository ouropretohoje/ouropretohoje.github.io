"""Skill de imagens: escolhe a imagem de cada notícia.

Ordem de tentativa:
  1. Foto oficial da Prefeitura, só se USAR_FOTOS_OFICIAIS=sim (peça autorização antes)
  2. Foto real de Ouro Preto do acervo (fotos_da_cidade.json): primeiro pelo lugar citado, depois pelo tema,
     depois uma vista da cidade
  3. Só se o acervo falhar: foto do Pexels (com PEXELS_API_KEY) ou capa ilustrada

Para pôr uma foto nova no acervo, salve em public/images/cidade e copie um bloco do fotos_da_cidade.json.

Fotos de jornais nunca são usadas, porque têm dono.
"""
import json
import os
import re
import unicodedata
from pathlib import Path

import requests

from gerar_capa import TEMAS, gerar_todas

PUBLIC = Path(__file__).resolve().parent.parent / "public"
FOTOS = PUBLIC / "images" / "fotos"
ACERVO = Path(__file__).with_name("fotos_da_cidade.json")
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


def _simples(texto):
    sem = unicodedata.normalize("NFD", texto).encode("ascii", "ignore").decode().lower()
    return " " + re.sub(r"[^a-z0-9]+", " ", sem).strip() + " "


def credito_da_foto(foto):
    autor = foto["autor"].removeprefix("User:").split(" from ")[0]
    licenca = "domínio público" if foto["licenca"] == "Public domain" else foto["licenca"]
    acervo = foto.get("acervo", "Wikimedia Commons")
    fonte = f"© {autor}" if acervo in autor else f"{autor} / {acervo}"
    return f"{foto['legenda']}. Foto de arquivo: {fonte} ({licenca})"


def _da_cidade(tema, texto, usadas):
    """Foto do lugar citado na matéria ou, se não houver, do tema. Evita repetir as que já estão na página."""
    acervo, texto = json.loads(ACERVO.read_text(encoding="utf-8")), _simples(texto)
    candidatas = [f for f in acervo if any(f" {lugar} " in texto for lugar in f["lugares"])]
    if not candidatas:
        # foto de um distrito só serve para matéria que fala dele
        candidatas = [f for f in acervo if tema in f["temas"] and f["lugares"] in ([], ["praca tiradentes"])]
    if not candidatas:
        candidatas = [f for f in acervo if "geral" in f["temas"]]  # melhor uma vista da cidade do que um desenho
    if not candidatas:
        return None
    usadas = list(usadas)
    return min(candidatas, key=lambda f: (usadas.count(f["arquivo"]), tema not in f["temas"]))


def escolher(item, tema, texto="", usadas=()):
    """Devolve (url_imagem, credito_imagem). Nunca falha: no pior caso, usa a capa ilustrada."""
    if os.getenv("USAR_FOTOS_OFICIAIS", "").lower() == "sim" and item.get("imagem_original"):
        try:
            return _salvar(item["imagem_original"], item["id"]), "Foto: Prefeitura de Ouro Preto"
        except (requests.RequestException, ValueError, OSError) as erro:
            print(f"  aviso: foto oficial indisponível ({erro})")
    try:
        foto = _da_cidade(tema, texto, usadas)
        if foto:
            return foto["arquivo"], credito_da_foto(foto)
    except (OSError, ValueError, KeyError) as erro:
        print(f"  aviso: acervo de fotos da cidade indisponível ({erro})")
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
