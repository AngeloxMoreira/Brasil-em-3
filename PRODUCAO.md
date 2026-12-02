# Brasil em 3 — manual de produção

Canal de notícias em vídeo vertical: os assuntos mais falados do Brasil, 3 vídeos por dia, publicados no Instagram, TikTok e YouTube Shorts pelo Metricool (marca **Brasil em 3**, id `8518264`). Cada horário é produzido por uma sessão agendada que começa do zero e segue este manual do início ao fim, **sem pedir aprovação** (o dono do canal escolheu publicação automática).

Script modelo de referência (estrutura e nível de detalhe): https://claude.ai/artifact/AhdCVV6nyW4xGn7bf4F7t3 · exemplo pronto: `specs/exemplo_idh.json`.

## Grade (America/Sao_Paulo)

| Dia | Vídeo 1 — POLÍTICA (obrigatório) | Vídeo 2 | Vídeo 3 |
| --- | --- | --- | --- |
| Segunda a sexta | 06:00 | 11:00 | 18:00 |
| Sábado e domingo | 09:00 | 12:00 | 18:00 |

O selo do vídeo mostra "ASSUNTO 1 DE 3", "2 DE 3" ou "3 DE 3" conforme o horário (campo `assunto` do spec).

## Passo a passo de cada sessão

0. **Evitar duplicidade:** com `getScheduledPosts` (blogId `8518264`), veja se já existe post da marca no horário deste slot (±30 min) hoje, ou se `historico.json` já registra este slot de hoje. Se existir, não produza nada e encerre avisando "já estava agendado".
1. **Preparar:** `git clone` do repositório, `cd` nele, `./setup.sh`. Ler `historico.json` (assuntos já publicados) para **não repetir** assunto dos últimos 2 dias, a não ser que haja fato novo relevante (aí o vídeo é sobre o fato novo).
2. **Pesquisar (WebSearch/WebFetch):** os assuntos mais falados das **últimas 24 horas** nos principais portais do Brasil (g1, Folha, UOL, Estadão, CNN Brasil, Metrópoles, Poder360, Agência Brasil etc.) e do mundo (Reuters, AP, BBC, El País). Mais falado = aparece em destaque em vários portais ao mesmo tempo. Notícias internacionais só entram se tiverem repercussão no Brasil.
   - Vídeo 1: obrigatoriamente **política** (Brasil; internacional só se afetar o Brasil diretamente).
   - Vídeos 2 e 3: qualquer área (economia, cidades, ciência, esporte, entretenimento, mundo...). Nenhum tema é proibido. Tragédias e crimes: tom respeitoso, sem detalhes chocantes, sem expor vítimas, sem quiz brincalhão (troque o quiz por `big_fact`).
   - Abrir as matérias (não confiar em snippet) e montar a tabela de dados: cada número com fonte. **Dado em que as fontes discordam fica fora.**
3. **Política = neutro:** só fatos, números e o que cada lado diz (use a cena `versus` para posições opostas). Nada de adjetivos opinativos, ironia ou previsão. Mesmo tratamento para qualquer partido ou político.
4. **Escrever o spec** `specs/AAAA-MM-DD_HHh.json` (formato abaixo), seguindo a estrutura do script modelo: gancho → contexto → interação → dado principal → contraponto ("mas tem um porém") → resumo em 3 → pergunta → chamada final (automática). Adapte as cenas ao assunto: use o tipo de gráfico que melhor explica a notícia. Narração total ~100–115 palavras (vídeo de 40–50 s).
5. **Gerar:** `./make.sh specs/<id>.json` (voz ~6–10 min, vídeo ~1 min, áudio ~10 s).
6. **Conferir:**
   - O fim do `voice.py` precisa dizer `VOZ OK`. Se apontar fala com conferência baixa, ler a transcrição impressa, reescrever a frase (sinônimo, vírgula, frase mais curta) e rodar de novo só a voz.
   - Abrir `out/<id>/preview.png` com Read e olhar: textos cortados, sobreposição, número errado. Corrigir o spec e repetir.
   - Conferir todo número na tela contra a tabela de dados.
7. **Publicar os arquivos:** copiar os 2 mp4 para `videos/` e `git add videos/<id>_*.mp4 specs/<id>.json historico.json && git commit && git push`. Link público:
   `https://raw.githubusercontent.com/AngeloxMoreira/Brasil-em-3/main/videos/<arquivo>.mp4`
8. **Agendar no Metricool** (blogId `8518264`, timezone `America/Sao_Paulo`) no horário do slot — **dois posts**:
   - Post A: `providers` instagram + tiktok, `media` = vídeo `_instagram_tiktok.mp4`; `instagramData` `{"type":"REEL","showReelOnFeed":true,"isAiGenerated":true}`; `tiktokData` `{"privacyOption":"PUBLIC_TO_EVERYONE","title":"<título TikTok>","isAigc":true}`.
   - Post B: `providers` youtube, `media` = vídeo `_youtube.mp4`; `youtubeData` `{"title":"<título>","type":"short","privacy":"public","madeForKids":false,"category":"NEWS_POLITICS","tags":[...],"isAiGeneratedContent":true}`.
   - `autoPublish: true`, `draft: false`. Nunca usar a marca clipemilk (8456090) — é outro projeto.
   - Se o horário já tiver passado por algum atraso, agendar para daqui a 5 minutos.
9. **Registrar** em `historico.json` (data, horário, assunto, área, ids dos posts) e dar push.
10. **Avisar** o dono do canal (notificação): "Agendado HHh: <assunto em uma linha>".

Se algo travar (Metricool recusar o vídeo, falha de instalação etc.), tentar resolver uma vez; se não der, avisar o dono do canal com o erro e o que falta, sem publicar nada pela metade.

## Textos da postagem

- **Instagram (legenda):** gancho em 1 frase + resumo em 2 frases com os números + pergunta + `Fonte: ...` + `#brasilem3 #noticias` + 3–4 hashtags do assunto.
- **TikTok:** título curto (até ~60 caracteres) + mesma legenda encurtada.
- **YouTube:** título até ~70 caracteres terminando em `#shorts`; descrição com os dados, a fonte e "Se inscreva para receber os 3 assuntos mais falados do Brasil todo dia."; tags.

## Formato do spec

```json
{
  "id": "2026-12-02_18h",
  "assunto": 3,
  "fonte": "Veículo/órgão · documento",
  "keywords": ["palavras", "para", "destacar", "em", "amarelo"],
  "caption_fix": {"PALAVRA_TRANSCRITA": "COMO_DEVE_APARECER"},
  "scenes": [ {"type": "...", "voice": "fala da cena", "params": {...}} ],
  "cta_ig": "Segue o Brasil em 3 pros três assuntos do dia!",
  "cta_yt": "Se inscreve no Brasil em três... e ativa o sininho!",
  "post": {"instagram": "...", "tiktok_title": "...", "tiktok": "...", "youtube_title": "...", "youtube_desc": "...", "youtube_tags": ["..."]}
}
```

A chamada final (logo + SEGUIR / INSCREVER-SE) é acrescentada sozinha. Cores: `green`, `yellow`, `red`, `blue`, `white`, `gold`, `grey`. Ícones: `heart book coin people building ballot chart_up chart_down alert globe house check cross clock leaf factory cart`. `cue` = palavra da fala em que o elemento aparece (sincroniza com a voz).

| Tipo | Para quê | params |
| --- | --- | --- |
| `hook_gauge` | gancho com velocímetro e meta | `value, min, max, threshold, threshold_label, big_text, decimals` |
| `hook_number` | gancho com número/frase gigante | `top_text, big_text, bottom_text, color, icon` |
| `big_fact` | fato em destaque (bom para tragédias e anúncios) | `title, big_text, sub_text, color, icon, cue` |
| `icons` | explicar o assunto com até 4 ícones | `card_text, items[{icon,label,color,cue}], merge_text` |
| `quiz` | "chuta aí" com 3 opções, cronômetro e revelação | `title, options[3], correct, reveal_stamp, countdown` + `voice` (pergunta) e `voice2` (resposta) |
| `line_chart` | evolução no tempo | `header, points[{x,v,label}], ymin, ymax, yticks[], decimals, threshold{v,label,cue}, stamp{text,cue}, ball, color` |
| `bars` | comparar até 5 valores | `header, items[{label,value,display,color,cue}], max, decimals` |
| `versus` | dois lados (política, disputa) | `header, left{label,lines[],color,icon,cue}, right{...}, vs_text` |
| `drop_bar` | queda / contraponto | `stamp, from_v, to_v, min, max, decimals, badge, icons[3], crack_cue, prefix, suffix` |
| `cards` | resumo em 3 cartões | `title, cards[{big,small,color,cue}]` |
| `poll` | enquete SIM/NÃO + "comenta aí" | `line1, line2, yes, no, comment_cue` |

Regras de tela: no máximo ~4 palavras por texto; títulos curtos; números com vírgula decimal; nunca inventar dados para preencher gráfico (opções de quiz são claramente opções).

## Narração

- Escreva a fala natural; o motor converte números e siglas comuns (ONU, IDH, STF, PIB...) para a forma falada (`engine/textnorm.py`, dicionário `PRON` — acrescente siglas novas lá).
- Frases curtas, tom próximo ("tá", "pra", "você"). Evite começar fala com "Mas" sozinho (a voz engole): use "Mas tem um porém:".
- "três e ..." soa como "treze": escreva "três... e".

## Padrão visual e de áudio

1080×1920, 30 fps; logo, selo do assunto, barra de progresso e fonte fixos; legendas palavra a palavra em amarelo nas palavras-chave; trilha própria (sem direitos autorais); efeitos sonoros baixos (`SFX_GAIN` em `engine/audio.py`); voz feminina natural (Chatterbox Multilingual, licença MIT, com `assets/voz_referencia.wav`), volume final ~−14 LUFS.
