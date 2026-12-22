"""Atualiza o site: coleta, resume com o Claude, escolhe a imagem e grava o JSON.

    python scripts/atualizador.py            -> atualiza de verdade
    python scripts/atualizador.py --teste    -> faz tudo, mas só mostra o resultado

Precisa da variável ANTHROPIC_API_KEY. O envio para o site (git) é feito pelo
GitHub Actions, em .github/workflows/atualizacao_diaria.yml.
"""
import json
import os
import re
import sys
from datetime import date, timedelta
from pathlib import Path

import anthropic

import imagens
from fontes import FONTES, coletar_tudo, hoje
from gerar_capa import TEMAS

RAIZ = Path(__file__).resolve().parent.parent
NOTICIAS = RAIZ / "public" / "noticias_ouro_preto.json"
ESTADO = RAIZ / "dados" / "estado.json"
REVISAR = RAIZ / "dados" / "para_revisar.json"
INSTRUCOES = Path(__file__).with_name("instrucoes_do_jornalista.md")

MODELO = os.getenv("MODELO_CLAUDE") or "claude-sonnet-5-6"   # mais barato: claude-haiku-5-5
CATEGORIAS = ["Prefeitura e Obras", "Câmara e Leis", "Diário Oficial Resumido", "Acontece na Cidade"]
MAX_POR_DIA = 12          # matérias novas por execução
MAX_NO_SITE = 400         # as mais antigas saem do arquivo
MAX_DIAS_ATRAS = 7        # se uma fonte ficou fora do ar, volta no máximo isso
LETRAS_POR_PEDIDO = 150_000

ESQUEMA = {
    "type": "object", "additionalProperties": False, "required": ["noticias"],
    "properties": {"noticias": {"type": "array", "items": {
        "type": "object", "additionalProperties": False,
        "required": ["id_fonte", "titulo_popular", "resumo_simples", "o_que_muda_na_sua_vida", "fiscal_cobra",
                     "categoria", "tema"],
        "properties": {
            "id_fonte": {"type": "string"},
            "titulo_popular": {"type": "string"},
            "resumo_simples": {"type": "string"},
            "o_que_muda_na_sua_vida": {"type": "string"},
            "fiscal_cobra": {"type": "string"},
            "categoria": {"type": "string", "enum": CATEGORIAS},
            "tema": {"type": "string", "enum": list(TEMAS)},
        }}}},
}


def ler_json(arquivo, padrao):
    return json.loads(arquivo.read_text(encoding="utf-8")) if arquivo.exists() else padrao


def gravar_json(arquivo, dados):
    """Grava num arquivo provisório e só depois troca: o site nunca fica com arquivo pela metade."""
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    provisorio = arquivo.with_suffix(".tmp")
    provisorio.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    json.loads(provisorio.read_text(encoding="utf-8"))
    provisorio.replace(arquivo)


# --------------------------------------------------------------------- Claude

def separar_em_pedidos(itens):
    grupo, tamanho = [], 0
    for item in itens:
        if grupo and tamanho + len(item["texto"]) > LETRAS_POR_PEDIDO:
            yield grupo
            grupo, tamanho = [], 0
        grupo.append(item)
        tamanho += len(item["texto"])
    if grupo:
        yield grupo


def resumir(cliente, itens, ja_publicadas):
    textos = [{k: i[k] for k in ("id", "fonte_nome", "tipo", "titulo", "data", "texto")} for i in itens]
    pedido = (f"Data de hoje: {hoje().strftime('%d/%m/%Y')}\n"
              f"Escolha no máximo {MAX_POR_DIA} assuntos, do mais importante para o menos importante.\n\n"
              f"Já publicadas no site:\n{json.dumps(ja_publicadas, ensure_ascii=False)}\n\n"
              f"Textos coletados:\n{json.dumps(textos, ensure_ascii=False)}")
    with cliente.messages.stream(
        model=MODELO, max_tokens=32000,
        system=INSTRUCOES.read_text(encoding="utf-8"),
        messages=[{"role": "user", "content": pedido}],
        output_config={"effort": "medium", "format": {"type": "json_schema", "schema": ESQUEMA}},
    ) as fluxo:
        resposta = fluxo.get_final_message()
    if resposta.stop_reason != "end_turn":
        raise RuntimeError(f"o Claude não terminou a resposta (motivo: {resposta.stop_reason})")
    texto = next(b.text for b in reversed(resposta.content) if b.type == "text")
    print(f"  Claude ({MODELO}): {resposta.usage.input_tokens} tokens lidos, {resposta.usage.output_tokens} escritos")
    return json.loads(texto)["noticias"]


# ---------------------------------------------------------------- conferência

def _numeros(texto):
    """Todos os números do texto, só com os dígitos: 'R$ 1.750.000,00' vira '175000000'."""
    return {re.sub(r"\D", "", n) for n in re.findall(r"\d[\d.,]*", texto)}


def numeros_sem_origem(materia, item):
    """Números que estão na matéria mas não no texto original. Pega valor e data inventados."""
    origem = _numeros(" ".join((item["titulo"], item["texto"], item["fonte_nome"])))
    origem |= set(item["data"].split("-")) | {n.lstrip("0") for n in origem}
    escrito = " ".join(materia.get(c, "") for c in ("titulo_popular", "resumo_simples", "o_que_muda_na_sua_vida", "fiscal_cobra"))
    soltos = []
    for n in _numeros(escrito):
        curto = n.lstrip("0")
        # até 12 o original costuma trazer por extenso ("oito votos")
        if not curto or n in origem or curto in origem or int(curto) <= 12:
            continue
        # "R$ 1.750.000" vale como "1.750.000,00", e "26,6 milhões" como "26.600.000,00"
        if any(o.startswith(curto) and set(o[len(curto):]) <= {"0"} for o in origem):
            continue
        soltos.append(n)
    return soltos


def problemas(materia, item):
    if item is None:
        return ["a fonte indicada não existe na coleta"]
    lista = [f"{c} vazio" for c in ("titulo_popular", "resumo_simples", "o_que_muda_na_sua_vida") if not materia[c].strip()]
    if materia["categoria"] not in CATEGORIAS:
        lista.append("categoria desconhecida")
    soltos = numeros_sem_origem(materia, item)
    if soltos:
        lista.append("números que não achei no texto original: " + ", ".join(soltos))
    return lista


def para_o_site(materia, item, usadas=()):
    """Data, fonte e link vêm da coleta, nunca do Claude. Assim não existe link inventado."""
    texto = materia["titulo_popular"] + " " + materia["resumo_simples"]
    imagem, credito = imagens.escolher(item, materia["tema"], texto, usadas)
    pronta = {"titulo_popular": materia["titulo_popular"].strip(), "resumo_simples": materia["resumo_simples"].strip(),
              "o_que_muda_na_sua_vida": materia["o_que_muda_na_sua_vida"].strip(), "categoria": materia["categoria"],
              "data": item["data"], "fonte_nome": item["fonte_nome"], "link_original": item["link"], "url_imagem": imagem}
    if materia.get("fiscal_cobra", "").strip():
        pronta["fiscal_cobra"] = materia["fiscal_cobra"].strip()
    if credito:
        pronta["credito_imagem"] = credito
    return pronta


# --------------------------------------------------------------------- roteiro

def desde_quando(estado):
    """Ontem, ou o dia da última leitura que deu certo, se a fonte ficou fora do ar."""
    ontem, limite = hoje() - timedelta(days=1), hoje() - timedelta(days=MAX_DIAS_ATRAS)
    desde = {}
    for nome in FONTES:
        ultima = estado["ultima_leitura"].get(nome)
        desde[nome] = max(limite, min(ontem, date.fromisoformat(ultima))) if ultima else ontem
    return desde


def principal(teste=False):
    estado = ler_json(ESTADO, {"ultima_leitura": {}, "ja_vistas": {}})
    site = ler_json(NOTICIAS, [])

    print("1. Coleta")
    itens, fontes_ok, falhas = coletar_tudo(desde_quando(estado))
    if not fontes_ok:
        print("Nenhuma fonte respondeu. O site continua como está.")
        return 1
    novos = [i for i in itens if i["id"] not in estado["ja_vistas"]]
    print(f"  {len(novos)} textos novos de {len(itens)} encontrados")

    aprovadas, revisar, erro_claude = [], [], False
    if novos:
        print("2. Resumo com o Claude")
        recentes = [{"titulo": n["titulo_popular"], "data": n["data"]} for n in site[:60]]
        por_id = {i["id"]: i for i in novos}
        try:
            cliente = anthropic.Anthropic(max_retries=4)
            for grupo in separar_em_pedidos(novos):
                publicadas = recentes + [{"titulo": m["titulo_popular"], "data": i["data"]} for m, i in aprovadas]
                for materia in resumir(cliente, grupo, publicadas):
                    item = por_id.get(materia["id_fonte"])
                    motivos = problemas(materia, item)
                    if motivos:
                        print(f"  segurei: {materia['titulo_popular']} ({'; '.join(motivos)})")
                        revisar.append({**materia, "motivos": motivos, "link_original": item["link"] if item else ""})
                    else:
                        aprovadas.append((materia, item))
                # só marca como vista depois que o Claude respondeu bem
                estado["ja_vistas"].update({i["id"]: hoje().isoformat() for i in grupo})
        except anthropic.AuthenticationError:
            erro_claude = True
            print("  ERRO: a chave ANTHROPIC_API_KEY não foi aceita. Confira o Secret no GitHub.")
        except anthropic.RateLimitError:
            erro_claude = True
            print("  ERRO: limite de uso da API atingido. Tentamos de novo na próxima vez.")
        except anthropic.APIStatusError as erro:
            erro_claude = True
            print(f"  ERRO da API ({erro.status_code}): {erro.message}")
        except (anthropic.AnthropicError, RuntimeError, StopIteration, KeyError, TypeError, ValueError) as erro:
            erro_claude = True
            print(f"  ERRO ao falar com o Claude: {type(erro).__name__}: {erro}")

    print("3. Imagens")
    materias, usadas = [], [n["url_imagem"] for n in site[:12]]
    for m, i in aprovadas[:MAX_POR_DIA]:
        materias.append(para_o_site(m, i, usadas))
        usadas.append(materias[-1]["url_imagem"])
    if teste:
        print(json.dumps(materias, ensure_ascii=False, indent=2))
        print("Modo teste: nada foi gravado no arquivo de notícias.")
        return 1 if erro_claude else 0

    print("4. Gravação")
    if materias:
        gravar_json(NOTICIAS, sorted(materias + site, key=lambda n: n["data"], reverse=True)[:MAX_NO_SITE])
    if revisar:
        gravar_json(REVISAR, (revisar + ler_json(REVISAR, []))[:60])
    if not erro_claude:
        # fonte que falhou fica com a data antiga, para recuperar o que perdeu amanhã
        estado["ultima_leitura"].update({nome: hoje().isoformat() for nome in fontes_ok})
    corte = (hoje() - timedelta(days=45)).isoformat()
    estado["ja_vistas"] = {k: v for k, v in estado["ja_vistas"].items() if v >= corte}
    gravar_json(ESTADO, estado)

    print(f"\nPronto: {len(materias)} notícias novas, {len(revisar)} seguradas para revisão.")
    if falhas:
        print("Fontes fora do ar hoje: " + ", ".join(falhas) + ". Amanhã tentamos recuperar o que faltou.")
    return 1 if erro_claude else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(principal("--teste" in sys.argv))
