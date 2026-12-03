# Murundu Consultoria Ambiental

Landing page estática da consultoria ambiental Murundu, com atuação em Mato Grosso do Sul e base em Campo Grande. O site usa somente HTML e CSS, não requer etapa de build e está preparado para hospedagem futura no GitHub Pages.

## Direção editorial e visual

O desenho segue o idioma das consultorias de engenharia e meio ambiente, e não o de landing de produto: **superfície plana, cantos retos (2 px), linhas finas no lugar de sombras e caixas, e uma grade que se repete**. Cada seção abre do mesmo jeito — rótulo numerado ("01 — Serviços"), título à esquerda, texto de apoio à direita —, e a repetição é o que dá ar de sistema. Os serviços são um **índice** (número, título, itens separados por filetes), não um mosaico de cartões; os números do topo ("7+", "3", "2", "63.313") saem todos do texto já presente na página.

A identidade é a da marca Murundu (símbolo, logotipo e paleta medida na arte; ver "A marca") mais uma **textura cartográfica**: curvas de nível de um campo de murundus, o montículo de terra do Cerrado, geradas por `assets/gerar_relevo.py` e aplicadas como máscara CSS (`assets/relevo.svg`), na cor do tema. Ela aparece sempre em área vazia, nunca atrás de texto corrido. ⚠️ Máscaras CSS **não carregam** de `file://` (o navegador trata o arquivo local como origem opaca): para ver a textura ao conferir localmente, use o servidor (`python -m http.server`), como na seção abaixo.

Faixas escuras só em três lugares (barra institucional, posicionamento do IMASUL e contato/rodapé); o resto alterna dois tons de creme. Não há botão flutuante: o WhatsApp está na barra institucional, no cartão do responsável técnico, no contato e no rodapé. A estrutura sugerida no brief foi mantida, com uma nota técnica curta sobre o programa Murundu depois dos trabalhos.

## A marca

Arquivos em `assets/marca/`. A paleta foi **medida na arte**, não estimada:

| cor | hex | papel no site |
|---|---|---|
| laranja queimada | `#AE5A04` | botões, fundo do contato, filetes, linhas |
| âmbar | `#E59801` | destaques sobre fundo escuro; botão no tema escuro |
| creme | `#F9E5C8` | painel do símbolo (sempre, nos dois temas) |
| tinta | `#231406` | títulos, faixas escuras, rodapé |

Duas regras que vêm de medição:

- **Texto de destaque sobre fundo claro usa `#8F4A03`** (`--accent-text`, ~6:1), não o laranja puro, que fica em 4,50:1 no fundo claro e ~4,0:1 sobre o creme da marca. Sobre a tinta escura o destaque é o âmbar.
- **O painel do símbolo é sempre creme.** O símbolo tem camadas em tinta `#231406` que sumiriam sobre um painel escuro.

O logotipo troca sozinho para a versão clara no tema escuro (`<picture>` com `prefers-color-scheme`).

### Descritor: "Consultoria Ambiental"

A arte original traz o descritor **"ANÁLISES AMBIENTAIS"** (os originais seguem intactos em `assets/marca/fonte/`). O site usa **"CONSULTORIA AMBIENTAL"**, que descreve a consultoria. Os SVGs de `assets/marca/` são gerados por `assets/gerar_logotipo.py`: a palavra "Murundu", os traços laterais e as cores são copiados do original; só as letras do descritor são redesenhadas, como **contornos vetoriais** de Inter SemiBold, no mesmo vão e na mesma linha de base. Contorno e não `<text>`, de propósito: `<text>` mudaria de letra conforme a máquina. Se a arte for revisada, substitua os arquivos de `fonte/` e rode o script (`pip install fonttools`).

`murundu_logotipo.png` existe só para a imagem de compartilhamento (`gerar_og.py`) e é a renderização do SVG a 2x (qualquer navegador gera: abrir o SVG a 1888 px e salvar com fundo transparente).

### Derivados

`python assets/gerar_icones.py` gera os ícones de aba (`favicon-escuro.png` na aba clara, `favicon-claro.png` na aba escura), o `apple-touch-icon.png` e `marca/murundu_marca_web.png`. Este último é o símbolo com a paleta reduzida a 256 cores (o original tem ~23 mil por ruído de geração e pesa 155 KB; a versão web pesa ~10 KB e foi comparada com o original, sem diferença visível). O PNG do símbolo tem 350×409 px nativos. Para tamanho grande, o site usa o **símbolo em vetor** (`marca/murundu_marca.svg`), traçado da própria arte por `python assets/vetorizar_marca.py` (`pip install potracer scipy numpy pillow`): cada pixel vai para a cor mais próxima da paleta medida, cada cor vira uma camada traçada com potrace, e as camadas são empilhadas com folga de ~0,5 px para não abrir fio de fundo. A conferência é numérica: renderizado e comparado com a arte, a diferença média é 4,5/255 sobre creme (2,9 sobre tinta), restrita a fios de borda. Ele herda as pequenas irregularidades de borda da arte, que é raster; se vier uma arte vetorial do autor, ela substitui este arquivo.

`python assets/gerar_og.py` regenera a imagem de compartilhamento com a marca.

## Uma página por serviço

Além da inicial, cada serviço que o cliente procura pelo nome tem página própria, numa pasta com `index.html` (endereço limpo, `https://murundu.eng.br/<pasta>/`):

| pasta | assunto |
|---|---|
| `licenciamento-ambiental/` | licenciamento em Mato Grosso do Sul |
| `pgrs/` | PGRS e PGRSS |
| `pericia-ambiental/` | perícia e assistência técnica judicial |
| `parecer-tecnico-ambiental/` | parecer e laudo técnico |

Cada página usa o mesmo sistema visual da inicial (`../assets/styles.css`) e traz título, descrição, `canonical`, dados estruturados (`Service`, `BreadcrumbList`, `FAQPage`) e links para as demais. Número de lei citado no texto foi conferido na fonte oficial antes de entrar; norma não conferida não se cita.

Para criar outra: copie uma pasta, troque o conteúdo e o `canonical`, e inclua o endereço no `sitemap.xml`. O verificador descobre a pasta sozinho e reprova se o `canonical` ou o sitemap não acompanharem.

## Ver localmente

Na raiz deste repositório, execute:

```powershell
python -m http.server 8000
```

Depois acesse `http://localhost:8000/` no navegador.

Também é possível abrir `index.html` diretamente, mas o servidor local reproduz melhor a navegação entre páginas **e é o único jeito de ver a textura de relevo** (máscaras CSS não carregam de `file://`).

## Verificar antes de publicar

```powershell
python verificar.py
```

O verificador percorre a inicial, a `404.html` e toda página de serviço, e bloqueia a publicação se houver marcadores de conteúdo, URLs externas não autorizadas, imagens sem texto alternativo, quantidade incorreta de títulos principais, `CNAME` inválido, `canonical` que não é o endereço da própria página, `sitemap.xml` diferente do conjunto de páginas, ou dúvida cujo texto nos dados estruturados (`FAQPage`) difere do texto visível. Com os dados reais preenchidos, a execução deve terminar com zero falhas.

Os testes comportamentais do verificador podem ser executados com:

```powershell
python -m unittest -v test_verificar.py
```

## O que o verificador NÃO alcança: títulos e larguras

`verificar.py` lê os arquivos; ele não calcula layout, então **não** enxerga
palavra de título partida entre linhas nem estouro horizontal. Isso se mede
no navegador, com o script do repositório:

```
npm install playwright
node scripts/medir_titulos.js        # exit 1 se achar qualquer defeito
```

Ele percorre todas as páginas em 10 larguras (320 a 1920 px), nos temas claro e escuro, e reprova:
palavra de título **partida entre linhas**, título com **`hyphens: auto`**,
título mais largo que a própria caixa e rolagem horizontal da página.

**Regra: título nunca é hifenizado** (`hyphens: manual`). A hifenização
automática não age só quando a palavra é mais larga que a coluna: o navegador
hifeniza sempre que ela não cabe no *fim da linha corrente*, mesmo cabendo
inteira na linha de baixo — foi assim que "empreendimento" virou
"empreendi-/mento" e "consultoria" virou "con-/sultoria" no celular. (Este
README e o CSS já afirmaram que a hifenização *protegia* o título; estava
errado.) ⚠️ O defeito só aparece com o dicionário pt-BR instalado, que o
Chromium de teste não tem — por isso o script confere também a **causa**
(`hyphens`), e não só o sintoma.

Palavra composta com hífen real ("lava-jato") leva `<span class="nao-quebra">`
para não partir no hífen. O título principal tem **dois níveis**
(`.h1-main` forte e `.h1-sub` mais leve, na cor de destaque): a hierarquia
dispensa quebra forçada, e cada nível só quebra entre palavras.

Rode o script sempre que mudar o texto de um título ou a largura de uma coluna.
Palavra longa nova é o gatilho.

## Fontes

Source Serif 4 (títulos) e Inter (texto) ficam em `assets/fonts/`, em WOFF2 variável, subconjunto latino, com as licenças SIL OFL ao lado. Nada é pedido a servidores de terceiros. Trocar a fonte de um título muda a largura das palavras: refaça a medição das 5 larguras descrita acima.

## Depoimentos

O site é estático e não recebe dados de visitantes. Enquanto não há depoimento publicado, **não existe seção de depoimentos**: uma seção vazia ("conte como foi") passa a impressão contrária à que se quer. O convite ficou numa linha discreta no contato ("Já foi atendido? Envie seu depoimento"), que abre o e-mail do visitante com um modelo e a pergunta de autorização.

Ao receber um depoimento **com autorização expressa**, crie uma seção `#depoimentos` entre "Quem atende" e "Dúvidas", com o cabeçalho padrão (rótulo numerado, título, apoio) e um `<figure class="depoimento">` por cliente:

```html
<figure class="depoimento">
  <blockquote><p>Texto autorizado pelo cliente.</p></blockquote>
  <figcaption><strong>Nome</strong><span>Cargo, empresa · tipo de serviço</span></figcaption>
</figure>
```

Não invente nem edite o sentido de depoimentos, e não adicione `Review`/`AggregateRating` ao JSON-LD sem avaliações reais e verificáveis.

## Publicação futura

Depois de obter uma verificação sem falhas, os arquivos podem ser publicados diretamente pelo GitHub Pages. O domínio, sitemap e processamento sem Jekyll já estão configurados nos arquivos estáticos. A fotografia profissional permanece opcional e está documentada em `PENDENCIAS-DE-CONTEUDO.md`. Nenhuma publicação ou configuração remota foi realizada neste repositório.
O passo a passo completo — DNS no Registro.br, GitHub Pages e a ordem em que
cada etapa tem de acontecer — está em `DNS-E-PUBLICACAO.md`.
