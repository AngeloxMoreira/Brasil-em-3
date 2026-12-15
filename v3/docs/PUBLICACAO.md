# Publicação — automática (decisão do dono em 14/12/2026)

## 1. Textos do post — `producao/AAAA-MM-DD/<slot>/post.json`

```json
{
  "titulo": "Limpa Nome por R$ 50: quem pode e até quando",
  "instagram": "linha 1 = gancho\nlinha 2 = dado principal + fonte\n\npergunta curta\n\nFonte: g1, Agência Brasil\n#brasilem3 #noticias #serasa #dividas",
  "primeiro_comentario": "Você já negociou dívida em feirão? Funcionou?",
  "tiktok": "legenda de 1–2 frases com palavras-chave + fonte + 3–5 hashtags",
  "youtube_titulo": "Limpa Nome por R$ 50: quem pode e até quando #shorts",
  "youtube_descricao": "2–3 linhas + fontes + Siga o Brasil em 3: as 3 notícias do dia, todo dia.",
  "tags": ["serasa", "dívidas", "limpa nome"]
}
```

- Título: palavra-chave do assunto **no começo**.
- Instagram não entrega bem política para quem não segue: em assunto político, a legenda abre pelo efeito prático e **não** usa #politica, #stf, #lula, #congresso nem nome de partido.
- Sempre citar as fontes.

## 2. Link público do vídeo

O modelo novo mora na pasta `v3/` do repositório público **`AngeloxMoreira/Brasil-em-3`** (o único que as tarefas agendadas alcançam). O vídeo final e a capa vão para a pasta `videos/` da raiz desse repositório, com os nomes no padrão de lá, para a Edição do dia e A semana em 3 acharem os vídeos. Rode a partir da raiz do repositório:

```
cp v3/producao/AAAA-MM-DD/<slot>/video.mp4 videos/AAAA-MM-DD_<slot>_instagram_tiktok.mp4
cp v3/producao/AAAA-MM-DD/<slot>/capa.jpg  videos/AAAA-MM-DD_<slot>_capa.jpg
# registrar no historico.json da raiz (seção 4) e então:
git add videos historico.json v3/pautas v3/producao && git commit -m "<slot> DD/MM: <assunto> (modelo novo)" && git push
```

Link: `https://raw.githubusercontent.com/AngeloxMoreira/Brasil-em-3/main/videos/AAAA-MM-DD_<slot>_instagram_tiktok.mp4`. Confira com `curl -sI` que responde 200 antes de agendar (pode levar 1–2 min depois do push). Se o push for recusado, `git pull --rebase` e tente de novo (outra sessão pode ter acabado de publicar).

## 3. Agendar no Metricool (blogId 8518264, America/Sao_Paulo)

Antes: `getScheduledPosts` do dia, para não duplicar o horário. Dois posts por vídeo, mesmo horário:

**Post A — Instagram Reel + TikTok**
```json
{
  "providers": [{"network": "instagram"}, {"network": "tiktok"}],
  "publicationDate": {"dateTime": "2026-12-11T07:00:00", "timezone": "America/Sao_Paulo"},
  "text": "<instagram>",
  "firstCommentText": "<primeiro_comentario>",
  "media": ["<link do mp4>"],
  "videoThumbnailUrl": "<link da capa>",
  "autoPublish": true, "draft": false,
  "instagramData": {"type": "REEL", "showReelOnFeed": true, "isAiGenerated": true},
  "tiktokData": {"privacyOption": "PUBLIC_TO_EVERYONE", "title": "<titulo>", "isAigc": true}
}
```
(Se o TikTok precisar de legenda diferente da do Instagram, faça um post só do TikTok com `text` = `<tiktok>`.)

**Post B — YouTube Short**
```json
{
  "providers": [{"network": "youtube"}],
  "publicationDate": {"dateTime": "2026-12-11T07:00:00", "timezone": "America/Sao_Paulo"},
  "text": "<youtube_descricao>",
  "media": ["<link do mp4>"],
  "autoPublish": true, "draft": false,
  "youtubeData": {"title": "<youtube_titulo>", "type": "short", "privacy": "public", "madeForKids": false,
                  "category": "NEWS_POLITICS", "tags": ["..."], "isAiGeneratedContent": true}
}
```

- `isAiGenerated`/`isAigc`/`isAiGeneratedContent` = **true** sempre: a narração é voz sintética (clone da voz do dono). As redes exigem a marcação para voz realista gerada por IA; sem ela o vídeo pode ser derrubado ou a conta punida.
- Se o `videoThumbnailUrl` for recusado (VIDEO_THUMBNAIL_NOT_APPLICABLE), tire o campo e use `videoCoverMilliseconds: 500`.
- Publicação automática: **não** peça aprovação. Se o horário já passou (a produção atrasou), agende para daqui a 5 minutos.
- Nunca use a marca clipemilk (`8456090`).

## 4. Registrar

No `historico.json` da **raiz** do repositório (os extras das 13h e 21h, a Edição do dia, A semana em 3 e o relatório semanal leem de lá):
```json
{"data": "2026-12-16", "horario": "07h", "assunto_n": 1, "formato": "reel60", "modelo": "v3", "area": "economia",
 "duracao": 61.2, "ranking": 1, "nota": 22, "assunto": "<assunto em uma linha, com os números principais e as fontes>",
 "posts": {"instagram_tiktok": "<id>", "youtube": "<id>"}}
```
Commit + push.
