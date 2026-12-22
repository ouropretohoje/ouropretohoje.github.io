"""Skill de busca: lê as fontes de Ouro Preto e devolve os textos crus.

Cada fonte é independente. Se uma estiver fora do ar, as outras continuam.
Teste sem gastar nada:  python scripts/coletar.py
"""
import hashlib
import io
import re
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

BRASILIA = timezone(timedelta(hours=-3))
PREFEITURA = "https://www.ouropreto.mg.gov.br"
CAMARA = "https://cmop.mg.gov.br"

# Jornais da região: (nome, feed, só_ouro_preto). Quando o feed fala de várias cidades,
# só_ouro_preto=False e o texto precisa citar Ouro Preto para entrar.
JORNAIS = [
    ("Jornal Voz Ativa", "https://jornalvozativa.com/feed/", False),
    ("Mais Minas", "https://maisminas.com.br/feed/", False),
    ("Radar Geral", "https://radargeral.com.br/ouro-preto/feed/", True),
    ("Diário de Ouro Preto", "https://www.diariodeouropreto.com.br/feed/", False),
    ("Agência Primaz", "https://www.agenciaprimaz.com.br/feed/", False),
    ("Correio de Minas", "https://correiodeminas.com.br/feed/", False),
]

# Partes do Diário Oficial que quase nunca mexem com o dia a dia do morador.
DIARIO_IGNORAR = {"atas", "atos", "portarias", "boletins", "circulares", "editais de citação"}
ANUNCIOS = ("/anunciantes/", "/publicidade/", "/publieditorial/", "/conteudo-patrocinado/")  # texto pago não é notícia
LIMITE_TEXTO = 7000          # letras por texto; o que passar é cortado e o corte fica avisado
LIMITE_PDF_PAGINAS = 25
AVISO_CORTE = "\n[TEXTO CORTADO: o restante está no link oficial]"


def _sessao():
    s = requests.Session()
    s.headers["User-Agent"] = "Mozilla/5.0 (compatible; leitor-de-noticias/1.0)"
    return s


def baixar(sessao, url, tentativas=3):
    """Baixa um endereço, tentando de novo se o site falhar."""
    for n in range(tentativas):
        try:
            r = sessao.get(url, timeout=(10, 40))
            if r.status_code >= 500 or r.status_code == 429:
                raise requests.HTTPError(f"erro {r.status_code}", response=r)
            r.raise_for_status()
            return r
        except requests.RequestException as erro:
            definitivo = getattr(erro, "response", None) is not None and erro.response.status_code in (401, 403, 404, 410)
            if definitivo or n == tentativas - 1:
                raise
            time.sleep(3 * (n + 1))


def limpar(html):
    sopa = BeautifulSoup(html or "", "html.parser")
    for lixo in sopa(["script", "style", "noscript", "iframe", "form"]):
        lixo.decompose()
    texto = sopa.get_text(" ").replace("\u200b", "").replace("\xa0", " ")
    return re.sub(r"\s+", " ", texto).strip()


def cortar(texto):
    return texto if len(texto) <= LIMITE_TEXTO else texto[:LIMITE_TEXTO].rsplit(" ", 1)[0] + AVISO_CORTE


def montar(fonte, tipo, titulo, dia, texto, link, imagem=""):
    chave = hashlib.sha256(f"{link}|{titulo}".encode()).hexdigest()[:12]
    return {"id": chave, "fonte_nome": fonte, "tipo": tipo, "titulo": titulo.strip(),
            "data": dia.isoformat(), "texto": cortar(texto), "link": link, "imagem_original": imagem}


def _dia_br(texto):
    m = re.search(r"(\d{2})/(\d{2})/(\d{4})", texto or "")
    return date(int(m[3]), int(m[2]), int(m[1])) if m else None


# ------------------------------------------------------------------ Prefeitura

def prefeitura(desde):
    s = _sessao()
    lista = baixar(s, f"{PREFEITURA}/lista-noticias").text
    numeros = sorted({int(n) for n in re.findall(r"/noticia/(\d+)", lista)}, reverse=True)
    if not numeros:
        raise ValueError("a lista de notícias veio vazia (o site pode ter mudado)")
    itens = []
    for n in numeros:
        link = f"{PREFEITURA}/noticia/{n}"
        sopa = BeautifulSoup(baixar(s, link).text, "html.parser")
        titulo, corpo = sopa.find(id="noticia-titulo"), sopa.find(id="noticia-texto")
        aviso = sopa.find(string=re.compile("Notícia publicada em"))
        dia = _dia_br(aviso)
        if not (titulo and corpo and dia) or dia < desde:
            continue
        foto = sopa.select_one("div.thumbnail img[src]")
        itens.append(montar("Prefeitura de Ouro Preto", "notícia da Prefeitura", titulo.get_text(" ", strip=True), dia,
                            limpar(str(corpo)), link, urljoin(link, foto["src"]) if foto else ""))
    return itens


# -------------------------------------------------------------- Diário Oficial

def ler_pdf(sessao, url):
    """Extrai o texto de um PDF anexado ao Diário Oficial."""
    from pypdf import PdfReader
    r = baixar(sessao, url, tentativas=2)
    if len(r.content) > 25_000_000:
        return ""
    paginas = PdfReader(io.BytesIO(r.content)).pages
    return re.sub(r"\s+", " ", " ".join((p.extract_text() or "") for p in paginas[:LIMITE_PDF_PAGINAS])).strip()


def diario_oficial(desde):
    s = _sessao()
    sopa = BeautifulSoup(baixar(s, f"{PREFEITURA}/transparencia/diario").text, "html.parser")
    edicoes = {}
    for a in sopa.select('a[href*="/diario-publicacoes/"]'):
        m = re.search(r"Nº\s*(\d+)\s*-\s*(\d{2}/\d{2}/\d{4})", a.get_text(" ", strip=True), re.I)
        if m:
            edicoes[urljoin(PREFEITURA, a["href"])] = (m[1], _dia_br(m[2]))
    if not edicoes:
        raise ValueError("a lista de edições veio vazia (o site pode ter mudado)")

    itens = []
    for link, (numero, dia) in edicoes.items():
        if dia < desde:
            continue
        pagina = BeautifulSoup(baixar(s, link).text, "html.parser")
        for titulo in pagina.select("a.list-group-item[href^='#']"):
            corpo = pagina.find("div", id=titulo["href"][1:])
            secao = titulo.find_previous("h1")
            secao = secao.get_text(" ", strip=True) if secao else ""
            if not corpo or secao.lower() in DIARIO_IGNORAR:
                continue
            texto = limpar(str(corpo))
            pdfs = [urljoin(link, a["href"]) for a in corpo.select('a[href*=".pdf"]')]
            pdfs += re.findall(r"https?://\S+?\.pdf", texto)  # às vezes o endereço vem escrito no texto
            # leis antigas citadas no texto não interessam, só anexos da publicação
            for endereco in [p for p in dict.fromkeys(pdfs) if "norma_juridica" not in p][:3]:
                try:
                    texto += " [ANEXO EM PDF] " + ler_pdf(s, endereco)
                except Exception as erro:  # PDF quebrado não pode derrubar o resto
                    print(f"  aviso: não li o PDF {endereco}: {erro}")
            if texto:
                itens.append(montar(f"Diário Oficial de Ouro Preto, edição {numero}", f"Diário Oficial - {secao}",
                                    limpar(titulo.get_text(" ")), dia, texto, link))
    return itens


# ------------------------------------------------------------ Câmara e jornais

def ler_feed(sessao, url):
    raiz = ET.fromstring(baixar(sessao, url).content)
    conteudo = "{http://purl.org/rss/1.0/modules/content/}encoded"
    for item in raiz.iter("item"):
        quando = item.findtext("pubDate")
        if not quando:
            continue
        yield {"titulo": limpar(item.findtext("title")), "link": (item.findtext("link") or "").strip(),
               "dia": parsedate_to_datetime(quando).astimezone(BRASILIA).date(),
               "texto": limpar(item.findtext(conteudo) or ""), "resumo": limpar(item.findtext("description") or "")}


def camara(desde):
    s = _sessao()
    return [montar("Câmara Municipal de Ouro Preto", "notícia da Câmara", n["titulo"], n["dia"],
                   n["texto"].split("The post ")[0], n["link"])
            for n in ler_feed(s, f"{CAMARA}/feed/") if n["dia"] >= desde]


def _texto_da_pagina(sessao, link):
    sopa = BeautifulSoup(baixar(sessao, link, tentativas=2).text, "html.parser")
    area = sopa.find("article") or sopa.find("main") or sopa.body
    paragrafos = [limpar(str(p)) for p in area.find_all("p")]
    return " ".join(p for p in paragrafos if len(p) > 50)


def fala_de_ouro_preto(texto):
    """Precisa citar Ouro Preto, e não a cidade de Ouro Preto do Oeste (RO)."""
    return bool(re.search(r"Ouro Preto(?! do Oeste)", texto, re.I))


def jornal(nome, feed, so_ouro_preto):
    def buscar(desde):
        s, itens = _sessao(), []
        for n in ler_feed(s, feed):
            if any(p in n["link"] for p in ANUNCIOS):
                continue
            if n["dia"] < desde or not (so_ouro_preto or fala_de_ouro_preto(n["titulo"] + n["resumo"] + n["texto"])):
                continue
            texto = n["texto"]
            if len(texto) < 400:
                try:
                    texto = _texto_da_pagina(s, n["link"])
                except requests.RequestException:
                    texto = ""
            if len(texto) >= 200:  # só com o título não dá para resumir sem inventar
                itens.append(montar(nome, "jornal da região", n["titulo"], n["dia"], texto, n["link"]))
        return itens
    return buscar


FONTES = {"Prefeitura": prefeitura, "Diário Oficial": diario_oficial, "Câmara Municipal": camara,
          **{nome: jornal(nome, feed, so) for nome, feed, so in JORNAIS}}


def coletar_tudo(desde_por_fonte):
    """Lê todas as fontes ao mesmo tempo. Devolve (itens, fontes_ok, falhas)."""
    itens, ok, falhas = [], [], {}
    with ThreadPoolExecutor(max_workers=6) as grupo:
        tarefas = {nome: grupo.submit(buscar, desde_por_fonte[nome]) for nome, buscar in FONTES.items()}
        for nome, tarefa in tarefas.items():
            try:
                novos = tarefa.result()
                itens += novos
                ok.append(nome)
                print(f"[ok]    {nome}: {len(novos)} textos")
            except Exception as erro:  # de propósito: uma fonte com problema não para as outras
                falhas[nome] = f"{type(erro).__name__}: {erro}"
                print(f"[falha] {nome}: {falhas[nome]}")
    return itens, ok, falhas


def hoje():
    return datetime.now(BRASILIA).date()
