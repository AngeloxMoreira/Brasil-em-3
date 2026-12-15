---
name: brasil-em-3
description: Produz e publica sozinho os Reels diários do canal de notícias Brasil em 3 (Instagram, TikTok e YouTube Shorts), às 07h, 12h e 18h, com a voz clonada do dono. Use para montar a pauta com as 10 notícias de ontem ranqueadas, escrever o roteiro de ~60 s, narrar, editar o vídeo no modelo branco e agendar no Metricool. Use também quando o dono pedir ajuste no modelo do vídeo.
---

# Brasil em 3 — produção diária (automática)

Canal de notícias em vídeo vertical: **3 notícias por dia, uma por vídeo, ~60 s cada**, às **07:00, 12:00 e 18:00** (America/Sao_Paulo), nas 3 redes (Instagram Reels, TikTok, YouTube Shorts). Tom **descontraído**. Temas: política, economia, polícia, esporte, famosos, curiosidades e outros; Brasil e mundo.

Decisões do dono em 14/12/2026: ele **não grava** (a narração é a voz clonada dele, `engine/narrar.py`); **publicação automática**, sem pedir aprovação; **eu escolho as 3 notícias** pelo ranking. O modelo novo mora na pasta `v3/` do repositório `Brasil-em-3`; os extras do sistema antigo (13h só TikTok, O dia em 3 às 21h, Edição do dia, A semana em 3, relatório de segunda) continuam na raiz dele, com o `PRODUCAO.md`. **Todos os caminhos abaixo são relativos a `v3/`**, exceto `videos/` e `historico.json`, que são os da raiz.

## Regras fixas (não mudar sem o dono pedir)

1. **Só a marca Brasil em 3** no Metricool: `blogId 8518264`, timezone `America/Sao_Paulo`. **Nunca** mexer na marca clipemilk (`8456090`), nem usar o Clipe Milk como base de formato.
2. **Nada de Higgsfield** nem de gerador de imagem ou vídeo por IA. A única IA de mídia é a voz clonada do dono (`brand/voz/`). O vídeo é montado com `engine/` e `template/`.
3. **Marcação de IA ligada** em todo post (`isAiGenerated`, `isAigc`, `isAiGeneratedContent` = true): a voz é sintética.
4. **Fonte única: Montserrat** (`brand/fonts/`). **Cores:** fundo **branco**; verde `#02661F`, amarelo `#FFBD01`, azul `#002353` (`brand/cores.json`). Logo: `brand/logo.png`.
5. **Só Reels** neste modelo. Sem carrossel, sem stories.
6. **Imagens reais com crédito:** prints de manchetes, páginas e posts (veículo e data na tela) e fotos da Agência Brasil (`engine/fotos.py`). Imagem realista gerada por IA é proibida.
7. Política com **tom neutro**: fatos, números e o que cada lado diz. Tragédia e crime com respeito.
8. **Não publique nada pela metade.** Se algo falhar e não der para resolver, não agende; termine dizendo o que falhou e o que o dono precisa fazer.

## Uma sessão = um vídeo

Cada horário roda numa sessão própria, disparada por tarefa agendada ~2 h antes (07h às 04:52, 12h às 09:52, 18h às 15:52).

0. **Duplicidade:** `getScheduledPosts` (blogId 8518264) de hoje, ±30 min do horário, e o `../historico.json`. Se o horário já tem post, termine com "<slot> de hoje já estava agendado".
1. **Preparar:** `cd v3 && ./setup.sh` (3–5 min). Leia `docs/PAUTA.md`, `docs/ROTEIRO.md`, `docs/PUBLICACAO.md`, `docs/APRENDIZADOS.md` e o `../historico.json` (o que já saiu, nos dois modelos).
2. **Pauta:**
   - **07h:** pesquise o **dia anterior** (00:00–23:59 de ontem) seguindo `docs/PAUTA.md`, abra as matérias, ranqueie **10 notícias de 1 a 10** e salve `pautas/AAAA-MM-DD.md`. O vídeo é a nº 1.
   - **12h / 18h:** leia `pautas/AAAA-MM-DD.md` e use a nº 2 (12h) ou a nº 3 (18h), com as regras de troca de `docs/PAUTA.md`. Se o arquivo não existir (a sessão das 07h falhou), faça a pauta agora.
   - Confira cada número na matéria; dado em que as fontes discordam fica fora.
3. **Roteiro:** `producao/AAAA-MM-DD/<slot>/roteiro.json` (ver `docs/ROTEIRO.md`), imagens na mesma pasta (prints com `engine/print_manchete.js`, fotos com `engine/fotos.py`). Abra cada imagem com Read. `python3 engine/conferir_roteiro.py producao/AAAA-MM-DD/<slot>` até dar ROTEIRO OK.
4. **Narração:** `python3 engine/narrar.py producao/AAAA-MM-DD/<slot>` → precisa terminar com **VOZ OK**. Se avisar conferência baixa numa cena, reescreva só a fala dela e rode de novo.
5. **Vídeo:** `python3 engine/montar.py producao/AAAA-MM-DD/<slot>` → `video.mp4`, `capa.jpg`, `previa.jpg`, `relatorio.json`.
6. **Conferir antes de publicar:** abra `previa.jpg` e `capa.jpg` com Read (nada cortado ou sobreposto, números certos, créditos visíveis); leia os avisos do `relatorio.json`; extraia 3 quadros do vídeo com ffmpeg e confira a legenda. Duração entre 50 e 75 s. Corrija e refaça o que for preciso.
7. **Publicar:** `post.json` e agendamento conforme `docs/PUBLICACAO.md` (vídeo no repositório público, 2 posts no Metricool, registro no `historico.json` da raiz). Commit + push (os mp4 de `v3/producao` ficam fora pelo .gitignore; o que vai ao ar é a cópia em `videos/`).
8. **Terminar** com uma mensagem curta ao dono:
   - 07h: "Agendado 07h: <assunto>." + o ranking de 1 a 10 em uma linha cada + "12h: <nº 2> · 18h: <nº 3>".
   - 12h/18h: "Agendado <slot>: <assunto>."

## Ajustes pedidos pelo dono

Ajuste de **modelo** (visual, tamanhos, cores, animação) vai em `template/reel.html` e vale para todos os vídeos seguintes; ajuste de voz em `engine/narrar.py` (VOZ_CFG) ou na pronúncia em `engine/textnorm.py`. Anote no `docs/APRENDIZADOS.md`.

## Mapa do repositório

| Caminho | O que é |
| --- | --- |
| `brand/` | logo, fontes Montserrat (OFL), cores. A referência da voz clonada é `../assets/voz_referencia.wav` |
| `template/reel.html` | **o modelo visual** do Reel e da capa |
| `engine/narrar.py` | narração com a voz clonada, cena a cena, conferida por transcrição |
| `engine/montar.py` | trata a voz, sincroniza, desenha os quadros e monta o mp4 |
| `engine/alinhar.py` | sincronia roteiro × áudio (usada também se um dia houver áudio gravado) |
| `engine/quadros.js` | renderiza os quadros com o Chromium (vídeo, capa, prévia) |
| `engine/print_manchete.js` | print de matéria/página para a cena `print` |
| `engine/fotos.py` | foto da Agência Brasil com crédito |
| `engine/conferir_roteiro.py` | confere o roteiro (palavras, cenas, imagens, frases proibidas) |
| `docs/` | pauta, roteiro, publicação e aprendizados |
| `pautas/`, `producao/` | pauta do dia e arquivos de cada vídeo (o que foi publicado fica no `../historico.json`) |

## Rede

A sessão precisa alcançar os portais de notícia, a Agência Brasil, `huggingface.co` (modelos da voz e da transcrição) e `download.pytorch.org`. As tarefas agendadas rodam num ambiente com essa rede liberada. Se um host for bloqueado, termine dizendo qual liberar; não tente contornar.
