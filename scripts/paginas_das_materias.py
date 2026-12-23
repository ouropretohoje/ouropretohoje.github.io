"""Cria uma página para cada matéria, com o título e a foto dela.

O WhatsApp, o Facebook e os outros aplicativos leem o título e a imagem no
próprio endereço, sem rodar o JavaScript. Por isso cada matéria precisa da sua
página: public/materia/<nome>.html, publicada como /materia/<nome>.
Roda na publicação (publicar_site.yml). Uso: python scripts/paginas_das_materias.py https://marcodearaujo.com.br
"""
import hashlib
import html
import json
import re
import sys
import unicodedata
from pathlib import Path

from PIL import Image, ImageOps

PUBLIC = Path(__file__).resolve().parent.parent / "public"
TAMANHO = (1200, 630)


def criar_slug(n):
    """Igual à função criarSlug do app.js. Se mudar uma, mude a outra."""
    texto = "".join(c for c in unicodedata.normalize("NFD", n["titulo_popular"]) if not "\u0300" <= c <= "\u036f")
    return n["data"] + "-" + re.sub(r"[^a-z0-9]+", "-", texto.lower()).strip("-")[:70].rstrip("-")


def imagem_para_compartilhar(n, slug, pasta):
    """O WhatsApp prefere JPG: converte a foto da matéria. Devolve o caminho, ou None para usar a imagem do site."""
    endereco = n.get("url_imagem") or ""
    if endereco.startswith("https://"):
        return endereco
    arquivo = (PUBLIC / endereco.lstrip("/")).resolve()
    if not arquivo.is_file() or PUBLIC not in arquivo.parents or arquivo.suffix.lower() == ".svg":
        return None
    with Image.open(arquivo) as foto:
        ImageOps.fit(foto.convert("RGB"), TAMANHO, Image.LANCZOS).save(pasta / f"{slug}.jpg", quality=84, optimize=True)
    # Quando a imagem muda, o endereço muda junto, e os aplicativos buscam a nova.
    versao = hashlib.md5((pasta / f"{slug}.jpg").read_bytes()).hexdigest()[:8]
    return f"/materia/{slug}.jpg?v={versao}"


def trocar(pagina, padrao, novo):
    pagina, vezes = re.subn(padrao, lambda _: novo, pagina, count=1)
    if vezes != 1:
        raise SystemExit(f"Não encontrei no index.html: {padrao}")
    return pagina


def main():
    site = sys.argv[1].rstrip("/")
    modelo = (PUBLIC / "index.html").read_text(encoding="utf-8")
    noticias = json.loads((PUBLIC / "noticias_ouro_preto.json").read_text(encoding="utf-8"))
    pasta = PUBLIC / "materia"
    pasta.mkdir(exist_ok=True)
    feitas = 0
    for n in noticias:
        if not (n.get("titulo_popular") and n.get("resumo_simples") and n.get("data")):
            continue
        slug = criar_slug(n)
        try:
            imagem = imagem_para_compartilhar(n, slug, pasta)
        except OSError as erro:
            print(f"Imagem com problema em {slug}: {erro}")
            imagem = None
        imagem = imagem or "/images/compartilhar.png"
        if imagem.startswith("/"):
            imagem = site + imagem
        titulo, resumo, url = (html.escape(t, quote=True) for t in (n["titulo_popular"], n["resumo_simples"], f"{site}/materia/{slug}"))
        p = trocar(modelo, r"<title>.*?</title>", f"<title>{titulo} | Marco de Araújo</title>\n<link rel=\"canonical\" href=\"{url}\">")
        p = trocar(p, r'<meta name="description" content=".*?">', f'<meta name="description" content="{resumo}">')
        p = trocar(p, r'<meta property="og:type" content=".*?">', f'<meta property="og:type" content="article">\n<meta property="og:url" content="{url}">')
        p = trocar(p, r'<meta property="og:title" content=".*?">', f'<meta property="og:title" content="{titulo}">')
        p = trocar(p, r'<meta property="og:description" content=".*?">', f'<meta property="og:description" content="{resumo}">')
        p = trocar(p, r'<meta property="og:image" content=".*?">', f'<meta property="og:image" content="{html.escape(imagem, quote=True)}">')
        (pasta / f"{slug}.html").write_text(p, encoding="utf-8", newline="\n")
        feitas += 1
    print(f"{feitas} páginas de matéria criadas.")


if __name__ == "__main__":
    main()
