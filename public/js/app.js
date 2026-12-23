"use strict";
{
  const CONFIG = window.CONFIG || {};
  const CATEGORIAS = ["Prefeitura e Obras", "Câmara e Leis", "Diário Oficial Resumido", "Acontece na Cidade"];
  const CAPA_PADRAO = "/images/capas/geral.svg";
  const POR_VEZ = CONFIG.noticiasPorVez || 9;
  const $ = (id) => document.getElementById(id);

  let noticias = [];
  let categoria = "";
  let busca = "";
  let visiveis = POR_VEZ;
  let atual = null;

  /* ---------- ajudantes ---------- */

  // Cria elementos sempre como texto, nunca como HTML: o arquivo de notícias não consegue injetar código.
  function el(tag, props = {}, ...filhos) {
    const no = document.createElement(tag);
    for (const [chave, valor] of Object.entries(props)) {
      if (chave === "class") no.className = valor;
      else if (chave.startsWith("on")) no.addEventListener(chave.slice(2), valor);
      else if (valor !== null && valor !== undefined) no.setAttribute(chave, valor);
    }
    no.append(...filhos.filter((f) => f !== null && f !== undefined && f !== ""));
    return no;
  }

  const semAcento = (t) => String(t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  const enderecoSeguro = (u) => (/^https?:\/\//i.test(u || "") ? u : "");
  const imagemSegura = (u) => (/^(https:\/\/|\/?images\/)/i.test(u || "") ? u.replace(/^images/, "/images") : CAPA_PADRAO);
  // Cada matéria tem a sua página (/materia/nome), criada por scripts/paginas_das_materias.py. Se mudar o slug aqui, mude lá também.
  const criarSlug = (n) => `${n.data}-${semAcento(n.titulo_popular).replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 70).replace(/-$/, "")}`;

  function dataLocal(texto) {
    const p = /^(\d{4})-(\d{2})-(\d{2})/.exec(texto || "");
    return p ? new Date(+p[1], +p[2] - 1, +p[3]) : null;
  }
  function dataBonita(texto) {
    const d = dataLocal(texto);
    if (!d) return "";
    const hoje = new Date();
    const dias = Math.round((new Date(hoje.getFullYear(), hoje.getMonth(), hoje.getDate()) - d) / 864e5);
    if (dias === 0) return "Hoje";
    if (dias === 1) return "Ontem";
    return d.toLocaleDateString("pt-BR", { day: "numeric", month: "long", year: "numeric" });
  }

  // O botão diz a verdade sobre o que vai abrir: documento, notícia oficial ou jornal.
  function textoDoBotao(n) {
    if (/di[aá]rio oficial/i.test(n.fonte_nome)) return "Ler documento oficial";
    let site = "";
    try { site = new URL(n.link_original).hostname; } catch { /* link inválido */ }
    return /(\.gov\.br|\.leg\.br|\.jus\.br|\.mp\.br)$/.test(site) ? "Ler notícia oficial" : "Ler notícia original";
  }

  /* ---------- pedaços da página ---------- */

  const NOME_CURTO = { "Prefeitura e Obras": "Prefeitura", "Câmara e Leis": "Câmara", "Diário Oficial Resumido": "Diário Oficial", "Acontece na Cidade": "Cidade" };
  const ICONE_ZAP = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12.04 2a9.9 9.9 0 0 0-8.5 14.98L2 22l5.17-1.5A9.9 9.9 0 1 0 12.04 2zm0 1.8a8.1 8.1 0 1 1-4.3 14.97l-.31-.19-3 .87.9-2.92-.2-.32A8.1 8.1 0 0 1 12.04 3.8zM8.6 7.3c-.18 0-.47.07-.72.34-.25.27-.95.92-.95 2.25s.97 2.61 1.1 2.8c.14.17 1.9 2.98 4.65 4.06 2.3.9 2.76.72 3.26.68.5-.05 1.6-.65 1.83-1.29.22-.63.22-1.17.16-1.28-.07-.12-.25-.19-.52-.32-.27-.14-1.6-.8-1.85-.88-.25-.09-.43-.14-.61.13-.18.27-.7.88-.86 1.06-.16.18-.31.2-.58.07-.27-.14-1.15-.42-2.18-1.35-.8-.72-1.35-1.6-1.5-1.88-.16-.27-.02-.41.12-.55.12-.12.27-.31.4-.47.14-.16.18-.27.27-.45.1-.18.05-.34-.02-.47-.07-.14-.6-1.47-.84-2-.2-.48-.42-.44-.61-.45z"/></svg>';
  const ICONE_COPIAR = '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M10 14a4.5 4.5 0 0 0 6.4 0l3-3A4.5 4.5 0 0 0 13 4.6l-1.2 1.2M14 10a4.5 4.5 0 0 0-6.4 0l-3 3A4.5 4.5 0 0 0 11 19.4l1.2-1.2"/></svg>';
  const ICONE_MAIS = '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 15V3M7.5 7.5L12 3l4.5 4.5M5 12v8h14v-8"/></svg>';

  // Só para os ícones fixos deste arquivo; textos das notícias entram sempre pelo "el".
  function comIcone(no, icone, ...resto) {
    no.innerHTML = icone;
    no.append(...resto);
    return no;
  }

  function foto(n, urgente) {
    const img = el("img", {
      src: imagemSegura(n.url_imagem), alt: "", width: 1200, height: 675,
      loading: urgente ? "eager" : "lazy", decoding: "async", referrerpolicy: "no-referrer",
      onerror: () => { if (!img.src.endsWith(CAPA_PADRAO)) img.src = CAPA_PADRAO; }
    });
    return el("div", { class: "foto" }, img);
  }
  const chapeu = (n) => el("p", { class: "chapeu" }, NOME_CURTO[n.categoria] || n.categoria);
  const quando = (n) => el("time", { datetime: n.data }, dataBonita(n.data));
  const enderecoDe = (n) => `${location.origin}/materia/${n.slug}`;
  const linkZap = (n) => `https://wa.me/?text=${encodeURIComponent(`*${n.titulo_popular}*\n\n${enderecoDe(n)}`)}`;
  const botaoZap = (n, classe, texto) => comIcone(el("a", {
    class: classe, href: linkZap(n), target: "_blank", rel: "noopener",
    "aria-label": `${texto}: mandar pelo WhatsApp a notícia ${n.titulo_popular} (abre em outra aba)`
  }), ICONE_ZAP, el("span", {}, texto));

  // Link que troca de página sem recarregar. Abrir em outra aba continua funcionando.
  function rota(props, ...filhos) { return el("a", { ...props, "data-rota": "" }, ...filhos); }
  // Campo opcional "destaque_titulo": o pedaço do título que aparece em vermelho.
  function titulo(n) {
    const t = n.titulo_popular, d = n.destaque_titulo, i = d ? t.indexOf(d) : -1;
    return i < 0 ? [t] : [t.slice(0, i), el("span", { class: "vermelho" }, d), t.slice(i + d.length)];
  }
  const linkMateria = (n) => rota({ class: "titulo-link", href: `/materia/${n.slug}` }, ...titulo(n));
  const enderecoAssunto = (c) => (c ? `/?assunto=${encodeURIComponent(c)}` : "/");

  function cartao(n, tipo = "cartao") {
    return el("article", { class: tipo }, foto(n), el("div", { class: "cartao-texto" }, chapeu(n), el("h3", {}, linkMateria(n)),
      el("div", { class: "pe" }, quando(n), botaoZap(n, "mandar", "Mandar"))));
  }
  const linha = (n) => cartao(n, "linha");

  function botaoFonte(n) {
    const link = enderecoSeguro(n.link_original);
    return link ? el("a", {
      class: "botao", href: link, target: "_blank", rel: "noopener",
      "aria-label": `${textoDoBotao(n)}: ${n.titulo_popular} (abre em outra aba)`
    }, textoDoBotao(n)) : null;
  }
  // Campos opcionais, para matérias mais completas: "texto_completo" e "fontes".
  // Em "texto_completo", cada item é um parágrafo ("## " vira subtítulo), uma imagem
  // { imagem, descricao, largura, altura, legenda } ou uma tabela { tabela, colunas, linhas, legenda }.
  // Cada célula é um texto ou { foto, destaque, textos, alta }; "alta" pinta a célula de vermelho.
  const pedacos = (n) => (Array.isArray(n.texto_completo) ? n.texto_completo : []);
  const paragrafos = (n) => pedacos(n).filter((p) => typeof p === "string");

  function imagemNoTexto(p) {
    const src = imagemSegura(p.imagem);
    return el("figure", { class: "ilustracao" },
      el("a", { href: src, target: "_blank", rel: "noopener", "aria-label": "Ver a imagem em tamanho grande (abre em outra aba)" },
        el("img", { src, alt: p.descricao || "", width: p.largura, height: p.altura, loading: "lazy", decoding: "async" })),
      p.legenda ? el("figcaption", {}, p.legenda) : null);
  }
  function celula(c, primeira) {
    const d = typeof c === "object" && c ? c : { textos: [String(c)] };
    return el(primeira ? "th" : "td", { scope: primeira ? "row" : null, class: d.alta ? "alta" : null },
      d.foto ? el("img", { src: imagemSegura(d.foto), alt: "", width: 240, height: 240, loading: "lazy", decoding: "async" }) : null,
      d.destaque ? el("b", {}, d.destaque) : null, ...(d.textos || []).map((t) => el("span", {}, t)));
  }
  const tabelaNoTexto = (p) => el("div", { class: "tabela" }, el("table", {}, el("caption", {}, p.tabela),
    el("thead", {}, el("tr", {}, ...p.colunas.map((c) => el("th", { scope: "col" }, c)))),
    el("tbody", {}, ...p.linhas.map((l) => el("tr", {}, ...l.map((c, i) => celula(c, i === 0)))))),
  p.legenda ? el("p", { class: "nota" }, p.legenda) : null);
  // { resposta, id, apresentacao, textos, assinatura, nota }: nota enviada por alguém citado na matéria.
  // { aviso, link, texto_link }: aviso no alto que leva até ela.
  const respostaNoTexto = (p) => el("section", { class: "resposta", id: p.id }, el("h3", {}, p.resposta),
    p.apresentacao ? el("p", { class: "nota" }, p.apresentacao) : null,
    el("blockquote", {}, ...(p.textos || []).map((t) => el("p", {}, t))),
    p.assinatura ? el("p", { class: "assinatura" }, p.assinatura) : null,
    p.nota ? el("p", { class: "nota" }, el("b", {}, "Nota do site: "), p.nota) : null);
  function pedaco(p) {
    if (p && p.resposta) return respostaNoTexto(p);
    if (p && p.aviso) return el("p", { class: "atualizacao" }, el("b", {}, "Atualização: "), `${p.aviso} `, el("a", { href: `#${p.link}` }, p.texto_link));
    if (p && p.imagem) return imagemNoTexto(p);
    if (p && p.tabela && Array.isArray(p.colunas) && Array.isArray(p.linhas)) return tabelaNoTexto(p);
    const t = typeof p === "string" ? p : "";
    return t.startsWith("## ") ? el("h3", {}, t.slice(3)) : el("p", {}, t);
  }
  const textoCompleto = (n) => (pedacos(n).length ? el("div", { class: "texto" }, ...pedacos(n).map(pedaco)) : null);
  function listaDeFontes(n) {
    const boas = (Array.isArray(n.fontes) ? n.fontes : []).filter((f) => f && f.nome && enderecoSeguro(f.link));
    return boas.length ? el("div", { class: "lista-fontes" }, el("b", {}, "Fontes desta matéria"),
      el("ul", {}, ...boas.map((f) => el("li", {}, el("a", { href: f.link, target: "_blank", rel: "noopener" }, f.nome))))) : null;
  }
  /* ---------- capa ---------- */

  function manchete(n) {
    return el("section", { class: "largura manchete", "aria-label": "Notícia principal" }, foto(n, true),
      el("div", { class: "manchete-texto" }, chapeu(n), el("h2", {}, linkMateria(n)), el("p", { class: "resumo" }, n.resumo_simples),
        el("div", { class: "pe" }, quando(n), botaoZap(n, "botao zap", "Mandar no WhatsApp"))));
  }

  const tituloDaFaixa = (texto) => el("h2", { class: "tarja" }, el("span", {}, texto));

  function cobrancas(lista) {
    return lista.length ? el("section", { class: "cobrancas" }, el("div", { class: "largura" },
      el("h2", {}, "O Fiscal do Povo cobra"),
      el("div", { class: "cobrancas-lista", tabindex: 0, role: "group", "aria-label": "Cobranças, deslize para o lado" }, ...lista.map((n) => el("article", {},
        el("p", { class: "fala" }, n.fiscal_cobra), rota({ href: `/materia/${n.slug}` }, n.titulo_popular)))))) : null;
  }

  function bloco(c, lista) {
    if (!lista.length) return null;
    return el("section", { class: "bloco" }, tituloDaFaixa(c), cartao(lista[0]), ...lista.slice(1, 4).map(linha),
      rota({ class: "ver-tudo", href: enderecoAssunto(c) }, `Ver tudo: ${NOME_CURTO[c]}`));
  }

  function capaInteira() {
    const [principal, ...resto] = noticias;
    const destaques = resto.slice(0, 3);
    const demais = resto.slice(3);
    return [
      el("h1", { class: "so-leitor" }, "Notícias de Ouro Preto, por Marco de Araújo, Fiscal do Povo Ouropretano"),
      manchete(principal),
      el("section", { class: "largura" }, tituloDaFaixa("Destaques"), el("div", { class: "trio" }, ...destaques.map((n) => cartao(n)))),
      cobrancas(noticias.filter((n) => n.fiscal_cobra).slice(0, 3)),
      el("div", { class: "largura blocos" }, ...CATEGORIAS.map((c) => bloco(c, demais.filter((n) => n.categoria === c))).filter(Boolean))
    ].filter(Boolean);
  }

  function filtrar() {
    const palavras = semAcento(busca).split(/\s+/).filter(Boolean);
    return noticias.filter((n) => (!categoria || n.categoria === categoria) && palavras.every((p) => n.indice.includes(p)));
  }

  function listaFiltrada() {
    const achadas = filtrar();
    const titulo = busca ? `Resultado para “${busca}”` : categoria;
    const partes = [el("div", { class: "lista-topo" }, el("h1", {}, titulo),
      el("p", { role: "status" }, achadas.length ? `${achadas.length} ${achadas.length === 1 ? "notícia" : "notícias"}` : ""))];
    if (!achadas.length) {
      partes.push(el("div", { class: "aviso" },
        el("p", {}, busca ? "Nenhuma notícia com essas palavras. Tente uma palavra só, como o nome do bairro." : "Ainda não há notícias neste assunto."),
        rota({ class: "botao botao-linha", href: "/" }, "Ver todas as notícias")));
    } else {
      partes.push(el("div", { class: "trio" }, ...achadas.slice(0, visiveis).map((n) => cartao(n))));
      if (achadas.length > visiveis) partes.push(el("button", { type: "button", class: "botao botao-linha mais", onclick: () => {
        const antes = visiveis;
        visiveis += POR_VEZ; desenharCapa();
        $("capa").querySelectorAll(".trio .titulo-link")[antes]?.focus({ preventScroll: true });
      } }, "Mostrar mais notícias"));
    }
    return [el("section", { class: "largura lista-pagina" }, ...partes)];
  }

  function desenharCapa() {
    $("capa").replaceChildren(...(categoria || busca || !noticias.length ? listaFiltrada() : capaInteira()));
  }

  function desenharAssuntos() {
    const itens = () => ["", ...CATEGORIAS].map((c) => rota({
      href: enderecoAssunto(c), "aria-current": !atual && !busca && c === categoria ? "page" : null
    }, c ? NOME_CURTO[c] : "Início"));
    $("assuntos").replaceChildren(...itens());
    $("menu-assuntos").replaceChildren(...itens());
    const ativo = $("assuntos").querySelector("[aria-current]");
    if (ativo) $("assuntos").scrollLeft = ativo.offsetLeft - ($("assuntos").clientWidth - ativo.offsetWidth) / 2;
  }

  /* ---------- notícia aberta ---------- */

  // Conta a matéria aberta no contador de visitas. Se ele falhar ou for bloqueado, o site segue normal.
  // Quem chega direto na página da matéria já é contado pela própria página.
  let jaContada = location.pathname;
  function contarMateria(n) {
    if (jaContada === `/materia/${n.slug}`) { jaContada = ""; return; }
    const contar = () => window.goatcounter?.count?.({ path: `/materia/${n.slug}`, title: n.titulo_popular });
    if (window.goatcounter?.count) contar();
    else $("contador")?.addEventListener("load", contar, { once: true });
  }

  /* ---------- compartilhar ---------- */

  let sumir;
  function avisar(texto) {
    $("recado").textContent = texto;
    clearTimeout(sumir);
    sumir = setTimeout(() => { $("recado").textContent = ""; }, 3000);
  }
  const copiar = (texto) => { try { return navigator.clipboard.writeText(texto).then(() => true, () => false); } catch { return Promise.resolve(false); } };

  // O Instagram não deixa um site postar direto no story. No celular, abrimos o "Compartilhar" do aparelho já com a imagem pronta;
  // onde isso não existe (computador), a pessoa baixa a imagem.
  const ICONE_INSTAGRAM = '<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4.2"/><circle cx="17.2" cy="6.8" r="1.2" fill="currentColor" stroke="none"/></svg>';
  const noCelular = matchMedia("(pointer: coarse)").matches;

  function carregarImagem(src) {
    return new Promise((certo, errado) => {
      const img = new Image();
      if (/^https:/.test(src)) img.crossOrigin = "anonymous";
      img.onload = () => certo(img);
      img.onerror = () => errado(new Error(`Imagem não abriu: ${src}`));
      img.src = src;
    });
  }

  function quebrarLinhas(c, texto, largura) {
    const linhas = [];
    let atual = "";
    for (const palavra of texto.split(/\s+/)) {
      const teste = atual ? `${atual} ${palavra}` : palavra;
      if (atual && c.measureText(teste).width > largura) { linhas.push(atual); atual = palavra; } else atual = teste;
    }
    return [...linhas, atual];
  }

  // Desenha a imagem do story (1080x1920): marca, foto, título, subtítulo e endereço do site.
  async function imagemDoStory(n) {
    const [marca, retrato] = await Promise.all([
      carregarImagem("/images/marca/logo-horizontal.webp"),
      carregarImagem(imagemSegura(n.url_imagem)).catch(() => carregarImagem(CAPA_PADRAO)),
      document.fonts?.load('400 60px Anton', "Aã").catch(() => null),
      document.fonts?.load('400 32px Archivo', "Aã").catch(() => null),
      document.fonts?.load('700 32px Archivo', "Aã").catch(() => null)
    ]);
    const L = 1080, A = 1920, M = 70, FOTO = 608, PE = 360;
    const tela = el("canvas", { width: L, height: A });
    const c = tela.getContext("2d");
    c.fillStyle = "#fff"; c.fillRect(0, 0, L, A);

    // O alto e o pé ficam livres: o Instagram cobre essas partes com os botões dele.
    const lm = 600, am = lm * marca.height / marca.width;
    let y = 190;
    c.drawImage(marca, (L - lm) / 2, y, lm, am);
    y += am + 36;

    const escala = Math.max(L / retrato.width, FOTO / retrato.height);
    const lf = L / escala, af = FOTO / escala;
    c.drawImage(retrato, (retrato.width - lf) / 2, (retrato.height - af) / 2, lf, af, 0, y, L, FOTO);
    y += FOTO;
    c.fillStyle = "#D0211C"; c.fillRect(0, y, L, 10);
    y += 14;

    if (n.credito_imagem) {
      c.font = '400 20px Archivo, Arial, sans-serif'; c.fillStyle = "#4A5870";
      for (const linha of quebrarLinhas(c, n.credito_imagem, L - 2 * M).slice(0, 3)) { y += 25; c.fillText(linha, M, y); }
    }
    y += 18;

    // Diminui as letras até o título e o subtítulo caberem inteiros acima do pé.
    const fonteTitulo = (t) => `400 ${t}px Anton, "Arial Narrow", sans-serif`;
    const fonteSub = (t) => `400 ${t}px Archivo, Arial, sans-serif`;
    let t = 84, sub, titulo, sobra;
    do {
      t -= 2;
      sub = Math.max(26, Math.min(38, Math.round(t * .5)));
      c.font = fonteTitulo(t); titulo = quebrarLinhas(c, n.titulo_popular, L - 2 * M);
      c.font = fonteSub(sub); sobra = quebrarLinhas(c, n.resumo_simples, L - 2 * M);
    } while (t > 44 && y + titulo.length * t * 1.12 + 20 + sobra.length * sub * 1.32 > A - PE - 30);
    const cabem = Math.max(1, Math.floor((A - PE - 30 - y - titulo.length * t * 1.12 - 20) / (sub * 1.32)));
    if (sobra.length > cabem) { sobra = sobra.slice(0, cabem); sobra[cabem - 1] = sobra[cabem - 1].replace(/[\s.,;:]*\S*$/, "…"); }

    c.fillStyle = "#14213A"; c.font = fonteTitulo(t);
    for (const linha of titulo) {
      y += t * 1.12;
      const d = n.destaque_titulo, i = d ? linha.indexOf(d) : -1;
      if (i < 0) { c.fillText(linha, M, y); continue; }
      // O pedaço em destaque sai em vermelho, como no título da página.
      let x = M;
      for (const [parte, cor] of [[linha.slice(0, i), "#14213A"], [d, "#D0211C"], [linha.slice(i + d.length), "#14213A"]]) {
        c.fillStyle = cor; c.fillText(parte, x, y); x += c.measureText(parte).width;
      }
      c.fillStyle = "#14213A";
    }
    y += 20;
    c.fillStyle = "#33415C"; c.font = fonteSub(sub);
    for (const linha of sobra) { y += sub * 1.32; c.fillText(linha, M, y); }

    c.fillStyle = "#12418F"; c.fillRect(0, A - PE, L, PE);
    c.fillStyle = "#fff"; c.textAlign = "center";
    c.font = '700 36px Archivo, Arial, sans-serif';
    c.fillText("Leia a matéria completa em", L / 2, A - PE + 60);
    c.font = '400 58px Anton, "Arial Narrow", sans-serif';
    c.fillText("marcodearaujo.com.br", L / 2, A - PE + 128);

    const blob = await new Promise((certo) => tela.toBlob(certo, "image/jpeg", 0.92));
    if (!blob) throw new Error("A imagem não foi criada");
    return new File([blob], `story-${n.slug}.jpg`, { type: "image/jpeg" });
  }

  function abrirFolha(...partes) {
    $("folha").replaceChildren(...partes, el("button", { type: "button", class: "botao botao-linha", onclick: () => $("folha").close() }, "Fechar"));
    if (!$("folha").open) $("folha").showModal();
  }

  function compartilharNoInsta(n) {
    const endereco = enderecoDe(n);
    // A imagem fica pronta ao abrir a matéria, senão o celular bloqueia o "Compartilhar".
    const imagem = imagemDoStory(n).catch((erro) => { console.error("Imagem do story:", erro); return null; });
    let enderecoDaImagem = "";
    return async () => {
      const copia = copiar(endereco);
      const arquivo = await imagem;
      let abriu = false;
      if (arquivo && noCelular && navigator.canShare?.({ files: [arquivo] })) {
        try { await navigator.share({ files: [arquivo] }); abriu = true; } catch (erro) { if (erro.name === "AbortError") return; }
      }
      const copiou = await copia;
      const partes = [];
      if (!abriu && arquivo) {
        URL.revokeObjectURL(enderecoDaImagem);
        enderecoDaImagem = URL.createObjectURL(arquivo);
        partes.push(
          el("p", {}, noCelular ? "Toque na imagem e segure para salvar. Depois, poste no seu story." : "Baixe a imagem e poste no seu story pelo celular."),
          el("img", { class: "insta-previa", src: enderecoDaImagem, alt: "Imagem pronta para o story" }),
          el("a", { class: "botao", href: enderecoDaImagem, download: arquivo.name }, "Baixar imagem"));
      } else if (!arquivo) partes.push(el("p", {}, "Não conseguimos criar a imagem. Tire um print da matéria para postar."));
      partes.push(el("p", {}, el("b", {}, "Para o link abrir o site: "), `${copiou ? "ele já foi copiado. No" : "copie o endereço abaixo. No"} story, toque em Figurinhas, escolha Link e cole.`));
      if (!copiou) partes.push(el("textarea", { readonly: "", rows: 3, "aria-label": "Link da matéria", onfocus: (e) => e.target.select() }, endereco));
      if (atual === n) abrirFolha(...partes);
    };
  }

  async function copiarLink(n) {
    if (await copiar(enderecoDe(n))) avisar("Link copiado");
    else abrirFolha(el("p", {}, "Copie o endereço da matéria:"), el("textarea", { readonly: "", rows: 3, "aria-label": "Link da matéria", onfocus: (e) => e.target.select() }, enderecoDe(n)));
  }

  function botoesDePartilha(n, noInsta, curto) {
    const b = (classe, icone, texto, onclick) => comIcone(el("button", { type: "button", class: `botao ${classe}`, onclick }), icone, el("span", {}, texto));
    return [
      botaoZap(n, "botao zap", curto ? "WhatsApp" : "Mandar no WhatsApp"),
      b("botao-insta", ICONE_INSTAGRAM, curto ? "Insta" : "Compartilhe no Insta", noInsta),
      b("botao-linha", ICONE_COPIAR, curto ? "Copiar" : "Copiar link", () => copiarLink(n)),
      noCelular && navigator.share ? b("botao-linha", ICONE_MAIS, curto ? "Mais" : "Outros aplicativos",
        () => navigator.share({ title: n.titulo_popular, url: enderecoDe(n) }).catch(() => {})) : null
    ].filter(Boolean);
  }

  function desenharMateria(n) {
    const noInsta = compartilharNoInsta(n);
    const mesma = noticias.filter((x) => x !== n && x.categoria === n.categoria);
    const tambem = [...mesma, ...noticias.filter((x) => x !== n && x.categoria !== n.categoria)].slice(0, 3);
    const tamanho = el("div", { class: "letra", role: "group", "aria-label": "Tamanho da letra" },
      el("button", { type: "button", "data-letra-passo": "-1", "aria-label": "Diminuir a letra" }, "A−"),
      el("button", { type: "button", "data-letra-passo": "1", "aria-label": "Aumentar a letra" }, "A+"));
    $("materia").replaceChildren(...[
      el("header", { class: "materia-topo" },
        el("button", { type: "button", class: "voltar", onclick: () => (history.state?.interna ? history.back() : ir("/")) }, "‹ Voltar"),
        chapeu(n), el("h1", { tabindex: -1 }, ...titulo(n)), el("p", { class: "resumo" }, n.resumo_simples),
        el("p", { class: "assinatura" }, quando(n), " · Fonte: ", n.fonte_nome)),
      el("div", { class: "partilha", role: "group", "aria-label": "Compartilhar" }, ...botoesDePartilha(n, noInsta, true)),
      el("figure", {}, foto(n, true), n.credito_imagem ? el("figcaption", {}, n.credito_imagem) : null),
      el("div", { class: "ferramentas" }, tamanho),
      textoCompleto(n),
      n.o_que_muda_na_sua_vida ? el("section", { class: "muda" }, el("h2", {}, "O que muda na sua vida"), el("p", {}, n.o_que_muda_na_sua_vida)) : null,
      n.fiscal_cobra ? el("section", { class: "cobra" }, el("h2", {}, "O Fiscal do Povo cobra"), el("p", {}, n.fiscal_cobra)) : null,
      el("section", { class: "passe" }, el("h2", {}, "Passe adiante"), el("p", {}, "Mande para quem também precisa saber."),
        el("div", { class: "acoes" }, ...botoesDePartilha(n, noInsta, false))),
      el("section", { class: "fonte" }, botaoFonte(n), listaDeFontes(n)),
      el("section", { class: "tambem" }, tituloDaFaixa("Leia também"), ...tambem.map(linha))
    ].filter(Boolean));
    mudarLetra(0);
  }

  /* ---------- navegação ---------- */

  const tituloDoSite = "Marco de Araújo, Fiscal do Povo Ouropretano | Ouro Preto Hoje";
  if ("scrollRestoration" in history) history.scrollRestoration = "manual";

  function abrirEndereco(altura = 0) {
    const slug = decodeURIComponent((/^#materia\/(.+)$/.exec(location.hash) || /^\/materia\/([^/]+?)(?:\.html)?\/?$/.exec(location.pathname) || [])[1] || "").replace(/-$/, "");
    const q = new URLSearchParams(location.search);
    atual = (slug && noticias.find((x) => x.slug === slug)) || null;
    if (slug && !atual) history.replaceState(null, "", "/");
    categoria = CATEGORIAS.includes(q.get("assunto")) ? q.get("assunto") : "";
    busca = q.get("busca") || "";
    if (document.activeElement !== $("campo-busca")) $("campo-busca").value = busca;
    if (busca) mostrarBusca(true);
    $("capa").hidden = !!atual;
    $("materia").hidden = !atual;
    document.body.classList.toggle("lendo", !!atual);
    if (atual) desenharMateria(atual); else desenharCapa();
    desenharAssuntos();
    document.title = atual ? `${atual.titulo_popular} | Marco de Araújo` : tituloDoSite;
    window.scrollTo({ top: altura, behavior: "instant" });
    if (atual) contarMateria(atual);
  }

  function ir(endereco) {
    history.replaceState({ ...history.state, altura: scrollY }, "");
    history.pushState({ interna: true }, "", endereco);
    visiveis = POR_VEZ;
    if (!endereco.includes("busca=")) mostrarBusca(false);
    abrirEndereco();
    if (atual) $("materia").querySelector("h1").focus({ preventScroll: true });
  }

  document.addEventListener("click", (e) => {
    const link = e.target.closest("a[data-rota]");
    if (link && e.button === 0 && !(e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) && noticias.length) {
      e.preventDefault();
      if ($("menu").open) $("menu").close();
      ir(link.getAttribute("href"));
    }
    const passo = e.target.closest("[data-letra-passo]");
    if (passo) mudarLetra(Number(passo.dataset.letraPasso));
  });
  window.addEventListener("popstate", (e) => {
    if (location.hash && !location.hash.startsWith("#materia/")) return;
    abrirEndereco(e.state?.altura || 0);
  });

  /* ---------- menu, busca e letra ---------- */

  // Logo grande no começo da página; menor quando a faixa azul do alto some da tela.
  new IntersectionObserver(([e]) => document.querySelector(".topo").classList.toggle("compacto", !e.isIntersecting))
    .observe(document.querySelector(".faixa"));

  $("abrir-menu").addEventListener("click", () => $("menu").showModal());
  for (const d of [$("menu"), $("folha")]) d.addEventListener("click", (e) => { if (e.target === d || e.target.closest("[data-fechar]")) d.close(); });
  for (const b of document.querySelectorAll("[data-ir]")) b.addEventListener("click", () => { $("menu").close(); $(b.dataset.ir).scrollIntoView(); });
  $("ao-topo").addEventListener("click", () => window.scrollTo(0, 0));

  function mostrarBusca(sim) {
    $("busca").hidden = !sim;
    $("abrir-busca").setAttribute("aria-expanded", String(sim));
  }
  $("abrir-busca").addEventListener("click", () => {
    mostrarBusca($("busca").hidden);
    if (!$("busca").hidden) $("campo-busca").focus();
  });
  let espera;
  function procurar() {
    clearTimeout(espera);
    const texto = $("campo-busca").value.trim();
    if (texto === busca && !atual) return;
    const endereco = texto ? `/?busca=${encodeURIComponent(texto)}` : "/";
    // Uma busca só ocupa um passo no "voltar" do celular.
    if (busca && !atual) history.replaceState(history.state, "", endereco);
    else { history.replaceState({ ...history.state, altura: scrollY }, ""); history.pushState({ interna: true }, "", endereco); }
    visiveis = POR_VEZ;
    abrirEndereco();
  }
  $("campo-busca").addEventListener("input", () => { clearTimeout(espera); espera = setTimeout(procurar, 250); });
  $("busca").addEventListener("submit", (e) => { e.preventDefault(); procurar(); $("campo-busca").blur(); });

  let letra = 0;
  try { letra = Number(localStorage.getItem("letra")) || 0; } catch { /* navegação privada */ }
  function mudarLetra(passo) {
    letra = Math.min(2, Math.max(0, letra + passo));
    document.documentElement.dataset.letra = letra;
    for (const b of document.querySelectorAll("[data-letra-passo]")) b.disabled = letra === (b.dataset.letraPasso === "1" ? 2 : 0);
    try { localStorage.setItem("letra", letra); } catch { /* navegação privada */ }
  }
  mudarLetra(0);

  $("direitos").textContent = `© ${new Date().getFullYear()} Marco de Araújo`;
  $("hoje").textContent = new Date().toLocaleDateString("pt-BR", { weekday: "long", day: "numeric", month: "long" }).replace("-feira", "");

  /* ---------- começo ---------- */

  function preparar(lista) {
    return lista
      .filter((n) => n && n.titulo_popular && n.resumo_simples && n.fonte_nome && enderecoSeguro(n.link_original))
      .map((n) => ({
        ...n, slug: criarSlug(n),
        indice: semAcento([n.titulo_popular, n.resumo_simples, ...paragrafos(n), n.o_que_muda_na_sua_vida, n.fiscal_cobra, n.categoria, n.fonte_nome].join(" "))
      }))
      .sort((a, b) => String(b.data).localeCompare(String(a.data)));
  }

  desenharAssuntos();

  // Quem volta a uma aba aberta há mais de 10 minutos recebe a página atualizada, menos no meio de uma leitura.
  const abertaEm = Date.now();
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden && Date.now() - abertaEm > 600000 && !atual && !document.querySelector("dialog[open]")) location.reload();
  });

  fetch(CONFIG.arquivoDeNoticias || "/noticias_ouro_preto.json", { cache: "no-cache" })
    .then((r) => { if (!r.ok) throw new Error(`Erro ${r.status}`); return r.json(); })
    .then((dados) => {
      noticias = preparar(Array.isArray(dados) ? dados : dados.noticias || []);
      abrirEndereco(history.state?.altura || 0);
    })
    .catch((erro) => {
      console.error("Não foi possível ler as notícias:", erro);
      $("aviso").hidden = false;
      $("aviso").replaceChildren(
        el("p", {}, location.protocol === "file:"
          ? "Abra o site pelo arquivo abrir-site.bat. Com dois cliques no index.html o navegador não deixa ler as notícias."
          : "Não conseguimos carregar as notícias agora. Confira sua internet e tente de novo."),
        el("button", { type: "button", class: "botao", onclick: () => location.reload() }, "Tentar de novo"));
    });
}
