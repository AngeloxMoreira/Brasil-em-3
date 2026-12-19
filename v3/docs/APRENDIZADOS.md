# Aprendizados do Brasil em 3

Leia antes de escrever qualquer roteiro. Novidades entram **no topo**, com data.

## 19/12/2026 — narração e memória

- **A voz pode ser morta por falta de memória** (limite ~6 GB na nuvem): em 19/12 o `narrar.py` caiu duas vezes na cena 8. Agora cada cena pronta fica em `voz_cache/` (fora do git) e uma nova rodada reaproveita as cenas já narradas. Se cair, rode de novo; se cair sempre na mesma cena, encurte a fala dela.

## 18/12/2026 — prints e duração

- **Print na proporção do cartão:** o cartão é 940×800; print mais alto que isso rola para baixo durante a cena e a manchete some (e a etiqueta do veículo cobre a primeira linha). Recorte o print em 1075×915, com ~90 px de respiro no topo antes da manchete.
- **Ritmo real da voz clonada:** ~2,9 palavras/s contando respiros (147 palavras deram 48 s; 187 deram 64 s). Para 61–65 s, escreva ~185 palavras em 9 cenas.

## 10/12/2026 — começo do modelo v3 (este repositório)

O dono redefiniu o canal: 3 Reels por dia (07h, 12h, 18h), ~60 s, uma notícia cada, narração gravada por ele, fundo branco, fonte única Montserrat, aprovação obrigatória antes de publicar, pauta às 6h com 10 notícias de ontem ranqueadas (a nº 1 vai às 7h). Sem carrossel, sem Higgsfield, sem voz sintética. O sistema antigo (raiz do repositório público `Brasil-em-3`) foi pausado em 10/12 e religado em 11/12.

**14/12/2026 — mudança:** o dono decidiu não gravar. A narração passa a ser a voz clonada dele (Chatterbox, mesma referência e ajustes do sistema antigo, `engine/narrar.py`), a publicação é automática e eu escolho as 3 notícias pelo ranking (nº 1 às 07h, nº 2 às 12h, nº 3 às 18h). Posts com marcação de IA ligada. O modelo novo foi para a pasta `v3/` do repositório `Brasil-em-3` (as tarefas agendadas só alcançam esse repositório); os vídeos vão para `videos/` da raiz e entram no `historico.json` da raiz, para os extras (13h, 21h, Edição do dia, A semana em 3) continuarem funcionando.

## Herdado do modelo antigo (dados reais do canal, 02 a 07/12/2026)

1. **O primeiro segundo decide.** No Reel do PIB (02/12), 78,6% pularam nos 3 primeiros segundos; tempo médio 1,5 s. O vídeo abria com cabeçalho/logo. → Abrir com o fato em tela cheia; logo e etiqueta só entram depois de ~1,2 s (já é assim no `template/reel.html`).
2. **Primeira tela = nome conhecido + fato**, em até 8 palavras (clube, benefício, pessoa conhecida + resultado ou número). Taxa de pulo do Instagram subiu para 71–80% quando a abertura tinha contexto antes do fato.
3. **Instagram quase não entregou política** para quem não segue: 5 Reels de política/lei tiveram 0 views; futebol teve média de 71. → Legenda do Instagram abre pelo efeito prático, sem hashtags políticas.
4. **Futebol** liderou o Instagram na primeira semana (3 Reels mais vistos).
5. **O único compartilhamento** da semana veio do vídeo que dizia **para quem mandar e por quê** ("conhece alguém que recebia só no dia 14?"). O genérico "manda pra alguém" não funciona.
6. **Cara de robô** espanta: roteiro de fórmula, todas as frases do mesmo tamanho, texto repetido em três camadas, cena parada 8 s, nenhuma prova real. → Guia de estilo e "uma camada de texto por tela" do `docs/ROTEIRO.md`.
7. **Prova real dá confiança:** manchetes de veículos diferentes, fala real com nome e cargo, foto do lugar.
8. Referências que funcionam: Metrópoles (volume e imagem forte), CNN Brasil (confiança), resumo diário com formato fixo.

## Monetização (requisitos conferidos em 06–07/12/2026)

| Plataforma | Programa | Requisito |
| --- | --- | --- |
| YouTube | Nível 1 (Super Thanks, clube) | 500 inscritos + 3 envios em 90 dias + 3 mi views de Shorts em 90 dias (ou 3.000 h de longos) |
| YouTube | Anúncios | 1.000 inscritos + 10 mi views de Shorts em 90 dias (ou 4.000 h). Quem entrar a partir de 01/02/2027: 20 mi views de Shorts ou 8.000 h |
| TikTok | Programa de recompensas | 18+, conta pessoal, 10 mil seguidores, 100 mil views em 30 dias; só paga vídeo **com mais de 1 minuto** |
| Instagram | Presentes / Assinaturas | 500 / 10 mil seguidores |

→ Por isso os vídeos têm **~60 s**: mire em **61–65 s** quando o assunto render, para valer no programa do TikTok. Situação em 07/12: YouTube 593 inscritos, TikTok 5 seguidores, Instagram 1.
