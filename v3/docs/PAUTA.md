# Pauta das 6h — as 10 notícias do dia anterior

Todo dia, na produção do vídeo das 07:00, saem as **10 notícias mais importantes de ontem, ranqueadas de 1 a 10**. **Eu escolho as 3** (decisão do dono em 14/12): a nº 1 vai às 07:00, a nº 2 às 12:00 e a nº 3 às 18:00. O dono recebe a lista só para acompanhar.

## Onde pesquisar

- **O que mais repercutiu:** Google Trends Brasil (pesquisas em alta de ontem), "mais lidas" do g1, UOL, Folha, Estadão, CNN Brasil, Metrópoles; assuntos do momento no X/TikTok citados pelos portais.
- **Portais:** g1, ge, Folha, UOL, Estadão, CNN Brasil, Metrópoles, Poder360, Agência Brasil, BBC Brasil. Mundo: Reuters, AP, BBC (só se repercute no Brasil ou é muito forte).
- Período: **ontem**, das 00:00 às 23:59 de Brasília. Fato de madrugada de hoje pode entrar se for gigante, avisando.
- Abra as matérias e anote cada número com a fonte. **Dado em que as fontes discordam fica fora.**

## Nota (0 a 25) — é ela que define o ranking

| Critério | 0–5 | Pergunta |
| --- | --- | --- |
| Impacto | | Quantas pessoas isso afeta de verdade (bolso, saúde, segurança, rotina)? |
| Repercussão | | Quanto se falou ontem (mais lidas, Trends, todo portal deu)? |
| Surpresa | | É novidade de verdade, algo inesperado, "bombástico"? |
| Emoção / conversa | | Gera reação, opinião, comentário? |
| Salva e manda | | Alguém salvaria ou mandaria pra alguém (prazo, valor, dica, curiosidade boa)? |

Desempate: o que rende **imagem real forte** (print de manchete, foto) e **número** fácil de mostrar.

Variedade: entre as 10, no máximo 4 da mesma editoria. Não repetir assunto já publicado nos últimos 2 dias (`../historico.json`), salvo fato novo.

Cuidados: tragédia e crime com respeito (sem detalhe chocante, sem expor vítima); política neutra; nada que dependa de foto de pessoa comum.

## Formato do arquivo `pautas/AAAA-MM-DD.md` e da mensagem ao dono

```
# Pauta de DD/MM (notícias de ontem, DD/MM)

1. [22/25] ECONOMIA — Feirão Limpa Nome: dívidas de até R$ 50 mil por R$ 50
   Por quê: afeta 44 milhões de pessoas e tem prazo (até 18/12).
   Fontes: g1, Agência Brasil · Imagens: print g1, foto Agência Brasil
   → vai às 07:00 (roteiro abaixo)
2. [20/25] ESPORTE — …
…
10. […]
```

Na mensagem final da sessão das 07h: o ranking (sem as fontes, para ficar curto) e "Agendado 07h: <assunto>. 12h: <nº 2>. 18h: <nº 3>."

### Quando a pauta muda durante o dia

As sessões das 12h e 18h usam a nº 2 e a nº 3 do arquivo do dia. Pule para a próxima da lista (4, 5, …) se: o assunto ficou velho ou foi desmentido; já saiu hoje num vídeo do canal (veja o `../historico.json`); ou não dá para provar com print/foto. Se surgir hoje um fato muito maior que a nº 2/3 (nota ≥ 22 na escala), ele pode entrar no lugar; anote o motivo no arquivo da pauta.
