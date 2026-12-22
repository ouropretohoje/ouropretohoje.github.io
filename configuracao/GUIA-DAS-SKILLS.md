# Guia das ferramentas de busca, arquivos e imagens

Você só precisa deste guia se quiser rodar o robô no seu computador.
Para a atualização das 7h, siga o `LEIA-ME.md`: ela roda no GitHub, com o seu computador desligado.

## Preparar (uma vez só)

Abra o PowerShell na pasta do site e rode, uma linha por vez:

```powershell
python -m venv .venv
```

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 1. Buscar na internet

```powershell
.\.venv\Scripts\python.exe scripts\coletar.py
```

Lê as fontes de ontem para hoje e guarda os textos em `dados/coleta.json`. Não gasta nada e não mexe no site.
Para pegar mais dias, ponha o número no fim, como `coletar.py 5`.

| Fonte | Como é lida |
|---|---|
| Prefeitura | página de notícias |
| Diário Oficial | texto de cada edição, que hoje sai na própria página, mais os anexos em PDF |
| Câmara Municipal | lista automática (RSS) do site |
| Jornal Voz Ativa, Mais Minas, Radar Geral, Diário de Ouro Preto, Agência Primaz, Correio de Minas | lista automática (RSS) de cada jornal |

- Para pôr ou tirar um jornal, edite a lista `JORNAIS` em `scripts/fontes.py`.
- O Google Notícias ficou de fora. Ele entrega só o título, o que obrigaria o robô a adivinhar o resto,
  e as regras dele só permitem uso pessoal.
- Firecrawl e Puppeteer não foram necessários: os sites abrem sem eles.
- Notícias pagas por anunciantes são descartadas quando o endereço da página mostra isso.

## 2. Ler e gravar arquivos

O `atualizador.py` já lê e grava o `noticias_ouro_preto.json` e salva imagens em `public/images/`.

```powershell
.\.venv\Scripts\python.exe scripts\atualizador.py --teste
```

O modo de teste mostra as notícias sem gravar no site. Ele usa a inteligência artificial, então precisa da
variável `ANTHROPIC_API_KEY` e gasta um pouco de crédito.

## 3. Imagens

Para cada notícia, nesta ordem:

1. foto da Prefeitura, só se você ligar `USAR_FOTOS_OFICIAIS` e tiver autorização;
2. foto real de Ouro Preto do acervo do site, pelo lugar citado, pelo assunto ou, em último caso, uma vista da cidade;
3. foto gratuita do Pexels, só se houver `PEXELS_API_KEY` (chave grátis em https://www.pexels.com/api/);
4. capa ilustrada do próprio site, que funciona sempre.

Fotos de jornais nunca são copiadas. Foto de banco aparece com o aviso "Foto ilustrativa".

## Opcional: usar pelo aplicativo do Claude

O arquivo `claude_desktop_config.json` desta pasta dá ao Claude Desktop acesso à pasta do site e a um navegador.
Na aba Code do aplicativo ele não é necessário, porque lá o Claude já lê e grava arquivos.

1. Instale o Node.js, em https://nodejs.org.
2. No Claude Desktop, abra **Configurações > Desenvolvedor > Editar configuração**.
3. Copie o bloco `mcpServers` para o arquivo que abrir. Se já houver outros itens, junte, sem apagar os que estão lá.
4. Feche e abra o Claude Desktop.
