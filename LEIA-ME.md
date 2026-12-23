# Ouro Preto Hoje

Site de notícias de Ouro Preto em português simples.
Pertence a **Marco de Araújo, Fiscal do Povo Ouropretano**.

## Ver o site no seu computador

Dê dois cliques em `abrir-site.bat`. O site abre em http://localhost:8123.
Abrir o `index.html` direto não funciona, porque o navegador bloqueia a leitura das notícias.

## O que tem em cada pasta

```
ouro-preto-hoje/
├── public/                        o site (só esta pasta vai para o ar)
│   ├── index.html
│   ├── 404.html
│   ├── noticias_ouro_preto.json   as notícias
│   ├── css/estilo.css             cores e letras
│   ├── js/config.js               ajustes da lista de notícias
│   ├── js/app.js                  funcionamento do site
│   └── images/                    marca, capas ilustradas e fotos
├── scripts/                       o robô
│   ├── atualizador.py             faz tudo: busca, resume, escolhe imagem e grava
│   ├── fontes.py                  lê Prefeitura, Câmara, Diário Oficial e jornais
│   ├── imagens.py                 escolhe a imagem
│   ├── gerar_capa.py              desenha as capas ilustradas
│   ├── coletar.py                 só busca os textos, sem inteligência artificial
│   └── instrucoes_do_jornalista.md   linha editorial e como o robô deve escrever (pode editar)
├── dados/                         memória do robô e notícias seguradas para revisão
├── configuracao/                  arquivo opcional para o aplicativo do Claude
└── .github/workflows/             atualização das 7h e publicação
```

## Publicar no GitHub Pages (de graça)

1. Crie uma conta em https://github.com e um repositório **público** chamado `ouropretohoje.github.io` (nome da conta + `.github.io`).
2. Envie esta pasta inteira para a linha principal, chamada `main`. O jeito mais fácil é o programa GitHub Desktop.
   Não use o botão de arrastar arquivos do site: ele costuma deixar de fora a pasta `.github`, que é a do robô.
3. No repositório, abra **Settings > Pages** e, em **Source**, escolha **GitHub Actions**.
4. Abra **Actions > Publicar no GitHub Pages > Run workflow**.
5. Em alguns minutos o site estará em `https://ouropretohoje.github.io`.

## Publicar na Vercel

1. Faça os passos 1 e 2 acima.
2. Em https://vercel.com, entre com a conta do GitHub, clique em **Add New > Project** e escolha o repositório.
3. Clique em **Deploy**. O arquivo `vercel.json` já diz o que publicar.
4. Apague `.github/workflows/publicar_site.yml`, que só serve para o GitHub Pages.
5. No `public/index.html`, troque `content="images/compartilhar.png"` pelo endereço completo, como
   `content="https://seu-site.vercel.app/images/compartilhar.png"`, para a imagem aparecer no WhatsApp.

## Ligar a atualização automática das 7h

1. Crie uma chave em https://platform.claude.com (é uma conta separada do Claude comum e é paga por uso).
   Lá mesmo, defina um limite de gasto por mês.
2. No repositório do GitHub, abra **Settings > Secrets and variables > Actions > New repository secret**.
   Nome: `ANTHROPIC_API_KEY`. Valor: a chave. Nunca coloque a chave em um arquivo do site.
3. Teste em **Actions > Atualização diária das notícias > Run workflow**.

Opcionais, na mesma tela:

| Nome | Onde | Para que serve |
|---|---|---|
| `PEXELS_API_KEY` | Secrets | Usa fotos gratuitas do Pexels quando não há foto da cidade para o assunto |
| `MODELO_CLAUDE` | Variables | Troca o modelo. Padrão: `claude-sonnet-5-6`. Mais barato: `claude-haiku-5-5` |
| `USAR_FOTOS_OFICIAIS` | Variables | `sim` para usar fotos da Prefeitura. Peça autorização por escrito antes |

### O que o robô faz para não errar

- Se uma fonte estiver fora do ar, ele segue com as outras e recupera depois o que perdeu, em até 7 dias.
- Data, fonte e link vêm direto da página lida. A inteligência artificial não escreve esses campos.
- Se aparecer no resumo um número que não está no texto original, a notícia não vai ao ar.
  Ela fica em `dados/para_revisar.json`, para você olhar.
- Se a inteligência artificial falhar, o site continua como estava, e a tarefa fica marcada com erro no GitHub.

Mesmo assim ele pode se enganar. As notícias entram no ar sem alguém ler antes, então confira o site todo dia.

## Escrever ou corrigir uma notícia à mão

Edite `public/noticias_ouro_preto.json`. Cada notícia tem este formato:

```json
{
  "titulo_popular": "Título curto e direto",
  "resumo_simples": "O que aconteceu, em poucas frases.",
  "o_que_muda_na_sua_vida": "O que o morador ganha, perde ou precisa fazer.",
  "categoria": "Prefeitura e Obras",
  "data": "2026-12-22",
  "fonte_nome": "Prefeitura de Ouro Preto",
  "link_original": "https://www.ouropreto.mg.gov.br/noticia/1234",
  "url_imagem": "images/capas/obras.svg"
}
```

- A categoria tem que ser uma destas: `Prefeitura e Obras`, `Câmara e Leis`, `Diário Oficial Resumido`, `Acontece na Cidade`.
- A data é ano-mês-dia. Notícia sem fonte ou sem link não aparece no site.
- `fiscal_cobra` (opcional) é o quadro azul com a sua cobrança à gestão. É opinião, e fica separado dos fatos.
- `credito_imagem` (opcional) diz o que a foto mostra e de quem ela é. As fotos da cidade precisam desse crédito: é a condição da licença.
- As fotos da cidade ficam em `public/images/cidade`, e a lista delas em `scripts/fotos_da_cidade.json`.
