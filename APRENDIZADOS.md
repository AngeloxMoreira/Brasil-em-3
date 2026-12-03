# Aprendizados do Brasil em 3

Leia antes de escrever qualquer roteiro. O relatório de segunda-feira acrescenta aprendizados novos no topo, com data.

## 03/12/2026 (tarde) — v2.1: tirar a cara de IA

Análise do vídeo das 13h ("Verdade ou mentira" das 112 fazendas): parecia feito por máquina porque (1) o roteiro era de fórmula ("Vamos checar!", "Comenta aí!", "Segue a gente!"), com todas as frases do mesmo tamanho e com exclamação; (2) a mesma informação aparecia em três camadas (título + cartão + legenda); (3) todas as cenas tinham o mesmo fundo e a mesma posição, e uma ficou 8 s parada; (4) não havia nenhuma prova real (post recriado, sem manchete, sem foto); (5) clichê do botão "seguindo" com cursor; (6) o número de 256 bilhões ficou confuso. Correções no motor e no guia de estilo do PRODUCAO.md: escrita falada e frases proibidas, uma camada de texto por tela, fundos alternados, cenas de no máximo ~5 s, cenas `photo` (Agência Brasil) e `headline` (manchete real), tela final sem botão, todo número traduzido. Imagem realista gerada por IA está proibida.

## 03/12/2026 — primeiros números e virada para a v2

- **Primeiro segundo:** no Reel do PIB (02/12), 78,6% pularam nos 3 primeiros segundos e o tempo médio foi de 1,5 s em 56 s. Causa provável: abertura com cabeçalho/logo e vídeo longo. Por isso a v2 abre com o gancho em tela cheia e o cabeçalho só entra após 2 s.
- **Duração:** vídeos de 48–56 s com 7–8 cenas eram longos demais. Alvo: 25–35 s, 4–5 cenas, 60–85 palavras.
- **Pauta:** PIB e STF são importantes, mas pouco compartilháveis. Aplicar o teste do amigo (3 de 5 critérios) e preferir o ângulo "o que muda pra você".
- **Repetição:** todo vídeo com a mesma estrutura arrisca o rótulo de conteúdo repetitivo no YouTube. Revezar formatos.
- **Voz:** "trave" se escreve "trávi"; "três e" vira "treze" (usar "três… e"); começar fala com "Mas" sozinho faz a voz engolir a palavra; "R$" e siglas são convertidos pelo `textnorm.py`.
- **Referências que funcionam:** Metrópoles (volume e imagem forte), CNN Brasil (confiança), HugoDécrypte (resumo diário simples com formato fixo), Daily Mail (volume e curiosidade). Ver o documento de estratégia.
