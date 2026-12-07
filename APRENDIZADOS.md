# Aprendizados do Brasil em 3

Leia antes de escrever qualquer roteiro. O relatório de segunda-feira acrescenta aprendizados novos no topo, com data.

## 07/12/2026 — relatório da semana 1 (02 a 06/12)

Números: TikTok 2.563 views em 19 vídeos (média 135, todos entre 43 e 208), 1 compartilhamento na semana; Instagram 311 views em 13 Reels; seguidores TikTok 5, Instagram 1, YouTube 593. Melhor vídeo: Botafogo e Inter na Série B (397 views somando as 3 redes). Melhor TikTok e único compartilhamento: Bolsa Família em 10/12 (208). Relatório: https://claude.ai/artifact/Vu44Z7tVnj2eRRdp6L8tVs

1. **Instagram não entrega política nem lei.** 5 Reels tiveram 0 views (STF, PEC da Segurança, Escala 6x1, Ajuste fiscal, 13º sem IR) e Dosimetria/Bolsa Família tiveram 5 e 1; futebol teve média de 71. Provável limite do Instagram a conteúdo político de contas que a pessoa não segue. A partir de agora: o vídeo continua igual e neutro, mas **a legenda do Instagram** abre pelo efeito prático ("o que muda pra você") e **não usa** #politica, #stf, #lula, #congresso nem nome de partido. No 11h/12h de bolso, em empate no teste do amigo, prefira o assunto que não depende de lei nova (preço, golpe, saúde, consumidor, prazo).
2. **Fim com destinatário concreto.** O único compartilhamento da semana veio do vídeo que dizia para quem mandar e por quê ("conhece alguém que recebia só no dia 14?"). Em todo vídeo principal, a última fala nomeia quem deve receber o vídeo e o motivo, com data ou valor. Proibido o genérico "manda pra alguém".
3. **Primeira tela = nome conhecido + fato.** A taxa de pulo do Instagram voltou para 71–80% em 05–06/12 e o tempo médio do futebol caiu de 14,9 s para 5,0 s. Primeira tela e primeira fala com o nome que a pessoa reconhece (clube, jogador, benefício) e o resultado ou número, em até 8 palavras; nenhum contexto antes do fato. Em futebol: o placar ou a decisão.

## 06/12/2026 (tarde) — teste do futebol

Futebol liderou o Instagram na primeira semana (3 Reels mais vistos), empate no TikTok. Teste aprovado pelo dono de 06/12 a 20/12: 18h com futebol primeiro quando houver assunto forte, 1 item de esporte no "O dia em 3". Tom de notícia, sem torcer por time. Conclusão no relatório de 21/12.

## 06/12/2026 (tarde) — voz do dono

O dono mandou um áudio de 72 s com a própria voz e pediu que ela narre os vídeos (Brasil em 3 e Clipe Milk), com fluidez, sem formalidade, "do jeito que eu falo". Referência: trecho 30–44 s, limpo e normalizado; configuração natural (exaggeration 0,5, cfg 0,5, temperatura 0,75): texto 100% reconhecido, tom 142 Hz contra 138 Hz dele, a maior variação de entonação entre as opções testadas. A persona "Bia" acabou: assinatura agora é "Esse foi o Brasil em três." Roteiros mais soltos: "tá?", "beleza", "né", "olha", "aí que tá".

## 06/12/2026 — v2.3: metas de monetização

Situação em 06/12: YouTube 593 inscritos, TikTok 5 seguidores, Instagram 1 seguidor; TikTok ~105–175 views por vídeo, quase zero compartilhamentos; taxa de pulo do Instagram caiu de 78,6% para 53–61% nos vídeos v2. O dono pediu para organizar tudo para monetizar: vídeos só do TikTok (13h e 21h) passam de 1 minuto (o programa só paga vídeos com mais de 1 min), Edição do dia diária no YouTube para somar horas de vídeo longo, primeiro comentário com pergunta no Instagram, "seguir com motivo" em 1 de cada 3 vídeos e série numerada no Verdade ou mentira. Metas semanais no PRODUCAO.md.

## 03/12/2026 (fim da tarde) — v2.2: vídeo como reportagem

O dono achou a v2.1 ainda robótica e pediu um vídeo interativo, com manchetes, veículos, fotos reais, sites e pessoas. Feito: cenas `repercussao` (2–4 manchetes reais), `quote` (fala real com nome e cargo, sem foto), `headline` com barra de navegador e endereço real, pausa interativa 3-2-1 no `true_false`, recado final na tela (`text2`). Voz mais expressiva (exaggeration 0,85, cfg 0,3, temperatura 0,85: variação de entonação 3,6 contra 3,2 semitons). A voz ainda usa como referência um trecho sintético de 7 s — trocar por uma gravação humana autorizada é o próximo grande ganho. Fotos de pessoas não entram.

## 03/12/2026 (tarde) — v2.1: tirar a cara de IA

Análise do vídeo das 13h ("Verdade ou mentira" das 112 fazendas): parecia feito por máquina porque (1) o roteiro era de fórmula ("Vamos checar!", "Comenta aí!", "Segue a gente!"), com todas as frases do mesmo tamanho e com exclamação; (2) a mesma informação aparecia em três camadas (título + cartão + legenda); (3) todas as cenas tinham o mesmo fundo e a mesma posição, e uma ficou 8 s parada; (4) não havia nenhuma prova real (post recriado, sem manchete, sem foto); (5) clichê do botão "seguindo" com cursor; (6) o número de 256 bilhões ficou confuso. Correções no motor e no guia de estilo do PRODUCAO.md: escrita falada e frases proibidas, uma camada de texto por tela, fundos alternados, cenas de no máximo ~5 s, cenas `photo` (Agência Brasil) e `headline` (manchete real), tela final sem botão, todo número traduzido. Imagem realista gerada por IA está proibida.

## 03/12/2026 — primeiros números e virada para a v2

- **Primeiro segundo:** no Reel do PIB (02/12), 78,6% pularam nos 3 primeiros segundos e o tempo médio foi de 1,5 s em 56 s. Causa provável: abertura com cabeçalho/logo e vídeo longo. Por isso a v2 abre com o gancho em tela cheia e o cabeçalho só entra após 2 s.
- **Duração:** vídeos de 48–56 s com 7–8 cenas eram longos demais. Alvo: 25–35 s, 4–5 cenas, 60–85 palavras.
- **Pauta:** PIB e STF são importantes, mas pouco compartilháveis. Aplicar o teste do amigo (3 de 5 critérios) e preferir o ângulo "o que muda pra você".
- **Repetição:** todo vídeo com a mesma estrutura arrisca o rótulo de conteúdo repetitivo no YouTube. Revezar formatos.
- **Voz:** "trave" se escreve "trávi"; "três e" vira "treze" (usar "três… e"); começar fala com "Mas" sozinho faz a voz engolir a palavra; "R$" e siglas são convertidos pelo `textnorm.py`.
- **Referências que funcionam:** Metrópoles (volume e imagem forte), CNN Brasil (confiança), HugoDécrypte (resumo diário simples com formato fixo), Daily Mail (volume e curiosidade). Ver o documento de estratégia.
