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

  const cobra = (n) => (n.fiscal_cobra
    ? el("div", { class: "cobra" }, el("b", {}, "O Fiscal do Povo cobra"), n.fiscal_cobra) : null);

  function foto(n, urgente) {
    const img = el("img", {
      src: imagemSegura(n.url_imagem), alt: "", width: 1200, height: 675,
      loading: urgente ? "eager" : "lazy", decoding: "async", referrerpolicy: "no-referrer",
      onerror: () => { if (!img.src.endsWith(CAPA_PADRAO)) img.src = CAPA_PADRAO; }
    });
    // "foto_inteira": para montagens, que não podem ser cortadas no destaque.
    return el("div", { class: n.foto_inteira ? "foto inteira" : "foto" }, img);
  }
  const etiqueta = (n) => el("p", { class: "etiqueta" }, el("b", {}, n.categoria), el("time", { datetime: n.data }, dataBonita(n.data)));
  const credito = (n) => (n.credito_imagem ? el("p", { class: "credito" }, n.credito_imagem) : null);
  const muda = (n) => (n.o_que_muda_na_sua_vida
    ? el("div", { class: "muda" }, el("b", {}, "O que muda na sua vida"), n.o_que_muda_na_sua_vida) : null);

  function selo(n) {
    const caixa = el("p", { class: "selo" });
    caixa.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="12" fill="#1F3B5E"/><path d="M6.8 12.4l3.6 3.7 6.8-7.9" fill="none" stroke="#fff" stroke-width="2.7" stroke-linecap="round" stroke-linejoin="round"/></svg>';
    caixa.append(el("span", {}, "Fonte: ", el("strong", {}, n.fonte_nome)));
    return caixa;
  }
  function botaoFonte(n) {
    const link = enderecoSeguro(n.link_original);
    return link ? el("a", {
      class: "botao", href: link, target: "_blank", rel: "noopener",
      "aria-label": `${textoDoBotao(n)}: ${n.titulo_popular} (abre em outra aba)`
    }, textoDoBotao(n)) : null;
  }
  // Campos opcionais, para matérias mais completas: "texto_completo" (parágrafos; "## " vira subtítulo) e "fontes".
  const paragrafos = (n) => (Array.isArray(n.texto_completo) ? n.texto_completo.map(String) : []);
  const textoCompleto = (n) => (paragrafos(n).length
    ? el("div", { class: "texto" }, ...paragrafos(n).map((p) => (p.startsWith("## ") ? el("h3", {}, p.slice(3)) : el("p", {}, p)))) : null);
  function listaDeFontes(n) {
    const boas = (Array.isArray(n.fontes) ? n.fontes : []).filter((f) => f && f.nome && enderecoSeguro(f.link));
    return boas.length ? el("div", { class: "lista-fontes" }, el("b", {}, "Fontes desta matéria"),
      el("ul", {}, ...boas.map((f) => el("li", {}, el("a", { href: f.link, target: "_blank", rel: "noopener" }, f.nome))))) : null;
  }
  const tituloLink = (n) => el("a", { class: "titulo-link", href: `/materia/${n.slug}`, onclick: (e) => {
    if (e.ctrlKey || e.metaKey || e.shiftKey) return;
    e.preventDefault();
    history.pushState(null, "", `/materia/${n.slug}`);
    abrirPeloEndereco();
  } }, n.titulo_popular);

  function cartao(n) {
    return el("article", { class: "cartao" }, foto(n), credito(n), etiqueta(n), el("h3", {}, tituloLink(n)),
      el("p", {}, n.resumo_simples), muda(n), cobra(n), el("div", { class: "pe" }, selo(n), el("div", { class: "acoes" }, botaoFonte(n))));
  }

  function desenharDestaque(n) {
    const area = $("destaque");
    area.hidden = !n;
    if (!n) return area.replaceChildren();
    area.replaceChildren(el("article", {},
      el("div", { class: "conteudo" }, etiqueta(n), el("h2", {}, tituloLink(n)), el("p", { class: "resumo" }, n.resumo_simples),
        muda(n), cobra(n), selo(n), el("div", { class: "acoes" }, botaoFonte(n)), credito(n)),
      foto(n, true)));
  }

  function desenharFiltros() {
    $("filtros").replaceChildren(...["", ...CATEGORIAS].map((c) => el("button", {
      type: "button", "aria-pressed": String(c === categoria),
      onclick: (e) => {
        categoria = c; visiveis = POR_VEZ;
        atualizarEndereco(); desenhar();
        const ativo = $("filtros").querySelector('[aria-pressed="true"]');
        if (e.detail === 0) ativo.focus();
        ativo.scrollIntoView({ block: "nearest", inline: "center" });
        if ($("noticias").getBoundingClientRect().top < 0) window.scrollTo(0, document.querySelector("main").offsetTop - 60);
      }
    }, c || "Todas")));
  }

  function filtrar() {
    const palavras = semAcento(busca).split(/\s+/).filter(Boolean);
    return noticias.filter((n) => (!categoria || n.categoria === categoria) && palavras.every((p) => n.indice.includes(p)));
  }

  function desenhar() {
    desenharFiltros();
    const achadas = filtrar();
    const comDestaque = !busca && achadas.length > 0;
    desenharDestaque(comDestaque ? achadas[0] : null);
    const resto = comDestaque ? achadas.slice(1) : achadas;

    $("titulo-lista").textContent = busca ? `Resultado para “${busca}”` : categoria || "Últimas notícias";
    $("contagem").textContent = achadas.length ? `${achadas.length} ${achadas.length === 1 ? "notícia" : "notícias"}` : "";
    $("lista").replaceChildren(...resto.slice(0, visiveis).map(cartao));
    $("mais").hidden = resto.length <= visiveis;

    const aviso = $("aviso");
    aviso.hidden = achadas.length > 0;
    if (!achadas.length) {
      aviso.replaceChildren(
        el("p", {}, busca ? "Nenhuma notícia com essas palavras. Tente uma palavra só, como o nome do bairro." : "Ainda não há notícias neste assunto."),
        el("button", { type: "button", class: "botao botao-linha", onclick: () => {
          busca = ""; categoria = ""; $("campo-busca").value = ""; atualizarEndereco(); desenhar();
        } }, "Ver todas as notícias"));
    }
  }

  /* ---------- notícia aberta ---------- */

  const janela = $("materia");
  const temVoz = "speechSynthesis" in window;
  const calar = () => { if (temVoz) speechSynthesis.cancel(); };

  function botaoOuvir(n) {
    if (!temVoz) return null;
    const parado = "Ouvir a notícia";
    const b = el("button", { type: "button", class: "botao botao-linha", onclick: () => {
      if (b.textContent !== parado) { calar(); b.textContent = parado; return; }
      const fala = new SpeechSynthesisUtterance(`${n.titulo_popular}. ${n.resumo_simples} ${paragrafos(n).map((p) => p.replace(/^## (.*)$/, "$1.")).join(" ")} O que muda na sua vida: ${n.o_que_muda_na_sua_vida || ""} ${n.fiscal_cobra ? `O Fiscal do Povo cobra: ${n.fiscal_cobra}` : ""}`);
      fala.lang = "pt-BR";
      const voz = speechSynthesis.getVoices().find((v) => /^pt[-_]BR/i.test(v.lang));
      if (voz) fala.voice = voz;
      fala.onend = fala.onerror = () => { b.textContent = parado; };
      calar(); speechSynthesis.speak(fala); b.textContent = "Parar de ouvir";
    } }, parado);
    return b;
  }

  // Conta a matéria aberta no contador de visitas. Se ele falhar ou for bloqueado, o site segue normal.
  // Quem chega direto na página da matéria já é contado pela própria página.
  let jaContada = location.pathname;
  function contarMateria(n) {
    if (jaContada === `/materia/${n.slug}`) { jaContada = ""; return; }
    const contar = () => window.goatcounter?.count?.({ path: `/materia/${n.slug}`, title: n.titulo_popular });
    if (window.goatcounter?.count) contar();
    else $("contador")?.addEventListener("load", contar, { once: true });
  }

  /* ---------- compartilhar no Instagram ---------- */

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
      carregarImagem("/images/marca-marco-de-araujo.webp"),
      carregarImagem(imagemSegura(n.url_imagem)).catch(() => carregarImagem(CAPA_PADRAO)),
      document.fonts?.load('400 60px "Archivo Black"', "Aã").catch(() => null),
      document.fonts?.load('400 32px "Archivo"', "Aã").catch(() => null),
      document.fonts?.load('700 32px "Archivo"', "Aã").catch(() => null)
    ]);
    const L = 1080, A = 1920, M = 70, FOTO = 608, PE = 360;
    const tela = el("canvas", { width: L, height: A });
    const c = tela.getContext("2d");
    c.fillStyle = "#fff"; c.fillRect(0, 0, L, A);

    // O alto e o pé ficam livres: o Instagram cobre essas partes com os botões dele.
    const lm = 580, am = lm * marca.height / marca.width;
    let y = 190;
    c.drawImage(marca, (L - lm) / 2, y, lm, am);
    y += am + 36;

    const escala = Math.max(L / retrato.width, FOTO / retrato.height);
    const lf = L / escala, af = FOTO / escala;
    c.drawImage(retrato, (retrato.width - lf) / 2, (retrato.height - af) / 2, lf, af, 0, y, L, FOTO);
    y += FOTO;
    c.fillStyle = "#B3261E"; c.fillRect(0, y, L, 10);
    y += 14;

    if (n.credito_imagem) {
      c.font = "400 20px Archivo, Arial, sans-serif"; c.fillStyle = "#4A5870";
      for (const linha of quebrarLinhas(c, n.credito_imagem, L - 2 * M).slice(0, 3)) { y += 25; c.fillText(linha, M, y); }
    }
    y += 18;

    // Diminui as letras até o título e o subtítulo caberem inteiros acima do pé.
    const fonteTitulo = (t) => `400 ${t}px "Archivo Black", "Arial Black", Arial, sans-serif`;
    const fonteSub = (t) => `400 ${t}px Archivo, Arial, sans-serif`;
    let t = 66, sub, titulo, sobra;
    do {
      t -= 2;
      sub = Math.max(26, Math.round(t * .58));
      c.font = fonteTitulo(t); titulo = quebrarLinhas(c, n.titulo_popular, L - 2 * M);
      c.font = fonteSub(sub); sobra = quebrarLinhas(c, n.resumo_simples, L - 2 * M);
    } while (t > 40 && y + titulo.length * t * 1.12 + 20 + sobra.length * sub * 1.32 > A - PE - 30);
    const cabem = Math.max(1, Math.floor((A - PE - 30 - y - titulo.length * t * 1.12 - 20) / (sub * 1.32)));
    if (sobra.length > cabem) { sobra = sobra.slice(0, cabem); sobra[cabem - 1] = sobra[cabem - 1].replace(/[\s.,;:]*\S*$/, "…"); }

    c.fillStyle = "#14213A"; c.font = fonteTitulo(t);
    for (const linha of titulo) { y += t * 1.12; c.fillText(linha, M, y); }
    y += 20;
    c.fillStyle = "#33415C"; c.font = fonteSub(sub);
    for (const linha of sobra) { y += sub * 1.32; c.fillText(linha, M, y); }

    c.fillStyle = "#1F3B5E"; c.fillRect(0, A - PE, L, PE);
    c.fillStyle = "#fff"; c.textAlign = "center";
    c.font = "700 36px Archivo, Arial, sans-serif";
    c.fillText("Leia a matéria completa em", L / 2, A - PE + 60);
    c.font = '400 48px "Archivo Black", "Arial Black", Arial, sans-serif';
    c.fillText("marcodearaujo.com.br", L / 2, A - PE + 118);

    const blob = await new Promise((certo) => tela.toBlob(certo, "image/jpeg", 0.92));
    if (!blob) throw new Error("A imagem não foi criada");
    return new File([blob], `story-${n.slug}.jpg`, { type: "image/jpeg" });
  }

  function areaInstagram(n) {
    const endereco = `${location.origin}/materia/${n.slug}`;
    const recado = el("div", { class: "insta", role: "status" });
    // A imagem fica pronta ao abrir a matéria, senão o celular bloqueia o "Compartilhar".
    const imagem = imagemDoStory(n).catch((erro) => { console.error("Imagem do story:", erro); return null; });
    let enderecoDaImagem = "";

    async function compartilhar() {
      let copia;
      try { copia = navigator.clipboard.writeText(endereco).then(() => true, () => false); } catch { copia = false; }
      const arquivo = await imagem;
      const pelaLista = arquivo && noCelular && navigator.canShare?.({ files: [arquivo] });
      let abriu = false;
      if (pelaLista) {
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
      recado.replaceChildren(...partes);
      recado.scrollIntoView({ block: "nearest" });
    }

    const botao = el("button", { type: "button", class: "botao botao-insta", onclick: compartilhar });
    botao.innerHTML = ICONE_INSTAGRAM;
    botao.append("Compartilhe no Insta");
    return { botao, recado };
  }

  function abrirPeloEndereco() {
    const slug = decodeURIComponent((/^#materia\/(.+)$/.exec(location.hash) || /^\/materia\/([^/]+?)(?:\.html)?\/?$/.exec(location.pathname) || [])[1] || "").replace(/-$/, "");
    const n = slug && noticias.find((x) => x.slug === slug);
    calar();
    if (!n) { if (janela.open) janela.close(); return; }
    const zap = `https://wa.me/?text=${encodeURIComponent(`${n.titulo_popular}\n${location.origin}/materia/${n.slug}`)}`;
    const insta = areaInstagram(n);
    janela.replaceChildren(
      el("button", { type: "button", class: "fechar", "aria-label": "Fechar a notícia", onclick: () => janela.close() }, "×"),
      foto(n, true),
      el("div", { class: "corpo" }, credito(n), etiqueta(n), el("h2", { id: "materia-titulo" }, n.titulo_popular),
        el("p", { class: "resumo" }, n.resumo_simples), textoCompleto(n), muda(n), cobra(n),
        el("div", { class: "fonte" }, selo(n), el("div", { class: "acoes" }, botaoFonte(n),
          el("a", { class: "botao botao-linha", href: zap, target: "_blank", rel: "noopener" }, "Mandar no WhatsApp"), insta.botao, botaoOuvir(n)), insta.recado, listaDeFontes(n))));
    if (!janela.open) janela.showModal();
    janela.scrollTop = 0;
    document.title = `${n.titulo_popular} | Marco de Araújo`;
    contarMateria(n);
  }
  const tituloDoSite = "Marco de Araújo, Fiscal do Povo | Ouro Preto Hoje";
  janela.addEventListener("click", (e) => { if (e.target === janela) janela.close(); });
  janela.addEventListener("close", () => {
    calar();
    document.title = tituloDoSite;
    if (location.hash.startsWith("#materia/") || location.pathname.startsWith("/materia/")) atualizarEndereco();
  });
  window.addEventListener("popstate", abrirPeloEndereco);
  window.addEventListener("pagehide", calar);

  /* ---------- endereço, busca e letra ---------- */

  function atualizarEndereco() {
    const q = new URLSearchParams();
    if (categoria) q.set("assunto", categoria);
    if (busca) q.set("busca", busca);
    history.replaceState(null, "", "/" + (q.size ? `?${q}` : ""));
  }
  let espera;
  function procurar() {
    clearTimeout(espera);
    busca = $("campo-busca").value.trim();
    visiveis = POR_VEZ;
    atualizarEndereco(); desenhar();
  }
  $("campo-busca").addEventListener("input", () => { clearTimeout(espera); espera = setTimeout(procurar, 160); });
  $("busca").addEventListener("submit", (e) => { e.preventDefault(); procurar(); $("campo-busca").blur(); $("noticias").scrollIntoView(); });
  $("mais").addEventListener("click", () => {
    const antes = $("lista").children.length;
    visiveis += POR_VEZ; desenhar();
    $("lista").children[antes]?.querySelector("a").focus();
  });

  let letra = 0;
  try { letra = Number(localStorage.getItem("letra")) || 0; } catch { /* navegação privada */ }
  function mudarLetra(passo) {
    letra = Math.min(2, Math.max(0, letra + passo));
    document.documentElement.dataset.letra = letra;
    $("letra-menor").disabled = letra === 0;
    $("letra-maior").disabled = letra === 2;
    try { localStorage.setItem("letra", letra); } catch { /* navegação privada */ }
  }
  $("letra-menor").addEventListener("click", () => mudarLetra(-1));
  $("letra-maior").addEventListener("click", () => mudarLetra(1));
  mudarLetra(0);

  /* ---------- rodapé ---------- */

  $("direitos").textContent = `© ${new Date().getFullYear()} Marco de Araújo`;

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

  const inicio = new URLSearchParams(location.search);
  if (CATEGORIAS.includes(inicio.get("assunto"))) categoria = inicio.get("assunto");
  busca = inicio.get("busca") || "";
  $("campo-busca").value = busca;
  desenharFiltros();

  // Quem volta a uma aba aberta há mais de 10 minutos recebe a página atualizada.
  const abertaEm = Date.now();
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden && Date.now() - abertaEm > 600000 && !document.querySelector("dialog[open]")) location.reload();
  });

  fetch(CONFIG.arquivoDeNoticias || "/noticias_ouro_preto.json", { cache: "no-cache" })
    .then((r) => { if (!r.ok) throw new Error(`Erro ${r.status}`); return r.json(); })
    .then((dados) => {
      noticias = preparar(Array.isArray(dados) ? dados : dados.noticias || []);
      desenhar();
      abrirPeloEndereco();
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
