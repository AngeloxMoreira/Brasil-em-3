# Roteiro — ~60 segundos, narrado com a voz clonada do dono

## Tamanho e ritmo

- **60 s ≈ 135 a 150 palavras** de fala (a voz clonada fala ~2,4 palavras/s contando os respiros entre cenas). Abaixo de 125, fica curto; acima de 160, passa de 70 s.
- **7 a 9 cenas**, de 5 a 9 s cada. Nenhuma cena parada mais de ~9 s: se a fala é longa, divida.
- Não repetir o mesmo tipo de cena duas vezes seguidas.

## Estrutura

1. **Gancho (0–3 s)** — cena `gancho`. A primeira frase é o fato, em até 8–10 palavras, com o nome que a pessoa reconhece e o número ou o resultado. Nada de contexto antes do fato, nada de "bom dia", nada de logo. (Dado real do canal: 78,6% pularam nos 3 primeiros segundos quando o vídeo abria com cabeçalho.)
2. **Prova (≈ 3–15 s)** — pelo menos **uma cena `print`** com a manchete real de um veículo conhecido (veículo e data na tela). Se der, duas manchetes de veículos diferentes, em cenas separadas.
3. **Explicação (≈ 15–40 s)** — o que aconteceu, com número traduzido (cena `numero`), fala real de quem decidiu ou de quem é afetado (cena `citacao`), foto do lugar (cena `foto`).
4. **O que muda pra você / o outro lado (≈ 40–52 s)** — o efeito prático, prazo, valor; em política, o que diz cada lado.
5. **Fecho (≈ 52–60 s)** — cena `final`. Uma das opções, variando:
   - destinatário concreto: "conhece alguém que tem dívida no nome? Manda pra ela, o prazo é até dia 18";
   - pergunta específica para comentar: "você trocaria de banco por isso?";
   - motivo para seguir ligado ao conteúdo: "amanhã às sete tem a próxima".

## Jeito de escrever (é a voz do dono, descontraída)

- Escrever **para ser falado**: frases de tamanhos diferentes, conectores de conversa ("olha", "aí que tá", "ou seja", "na prática", "detalhe:", "resumindo:"), "tá?", "né", "beleza". Como quem conta a notícia para um amigo.
- No máximo **uma** exclamação por vídeo.
- **Frases proibidas** (cara de robô): "Vamos checar!", "Comenta aí!", "Segue a gente!", "E você?", "Fica ligado", "Você sabia?", "Neste vídeo", "Confira", "Não perca", "Isso mesmo!", "Mas não é bem assim", "Bora". Não repetir abertura ou fecho dos últimos 3 dias.
- **Número sempre traduzido**: "44 milhões de pessoas, é um em cada quatro adultos".
- Escreva números e siglas como se leem quando houver dúvida ("três e" vira "treze" na fala: prefira "três... e").
- Manchete e fala citada **exatas**, copiadas da fonte, até 15 palavras (corte com "…").
- Política neutra: mesmo espaço para cada lado, sem adjetivo opinativo.

## Uma camada de texto por tela

A legenda da narração aparece sozinha em todas as cenas, **menos** no `gancho` (a manchete grande já é a fala) e na `citacao` (a citação já está na tela). Para mudar isso numa cena, use `"legenda": true/false`.

## Arquivos de cada vídeo — `producao/AAAA-MM-DD/<slot>/`

### `roteiro.json` (o que o motor lê)

```json
{
  "id": "2026-12-11_07h",
  "slot": "07h",
  "ordem": "1 DE 3",
  "editoria": "ECONOMIA",
  "data": "11/12",
  "destaques": ["Serasa", "R$ 50", "18/12"],
  "cenas": [
    {"tipo": "gancho", "fala": "Quarenta e quatro milhões de brasileiros podem limpar o nome pagando cinquenta reais.",
     "titulo": "Limpa nome|por *R$ 50*", "imagem": "foto_serasa.jpg", "credito": "Fulano/Agência Brasil"},
    {"tipo": "print", "fala": "…", "imagem": "print_g1.png", "veiculo": "g1 *•* 10/12"},
    {"tipo": "numero", "fala": "…", "numero": "*44* milhões", "rotulo": "de pessoas podem negociar"},
    {"tipo": "citacao", "fala": "…", "citacao": "…frase exata…", "autor": "Nome", "cargo": "cargo", "fonte": "via g1 · 10/12"},
    {"tipo": "foto", "fala": "…", "imagem": "foto2.jpg", "credito": "…/Agência Brasil"},
    {"tipo": "final", "fala": "…", "texto": "Manda pra quem|tem *nome sujo*"}
  ],
  "capa": {"titulo": "Limpa nome|por *R$ 50*", "chamada": "Vai até 18/12. Veja quem pode ➜", "imagem": "foto_serasa.jpg", "credito": "…"}
}
```

- `fala`: o que a voz fala naquela cena (o `engine/narrar.py` gera cena por cena). Frases curtas: a voz clonada erra menos.
- Marcação de texto na tela: `*palavra*` = marca-texto amarelo · `_palavra_` = verde · `|` = quebra de linha.
- `destaques`: palavras que ficam verdes na legenda (nomes, números, prazos).
- Tipos de cena: `gancho`, `print`, `foto`, `numero`, `citacao`, `final`. Imagens ficam na própria pasta.
- `ordem`: "1 DE 3" (07h), "2 DE 3" (12h), "3 DE 3" (18h).

### `roteiro.md`

Só o texto corrido, um parágrafo por cena (gerado pelo `conferir_roteiro.py`). Serve para ler a narração inteira de uma vez e conferir o tom.

### Escrever para a voz clonada

- Siglas e nomes difíceis: veja se estão em `engine/textnorm.py` (PRON); se não estiverem, acrescente como se pronuncia antes de narrar.
- Números grandes por extenso quando a leitura for ambígua; datas como se falam ("dia dezesseis").
- Evite parênteses, aspas longas e listas na fala: a voz lê tudo do mesmo jeito.
- Se o `narrar.py` avisar conferência baixa numa cena, reescreva só a fala dessa cena (mais curta, sem sigla rara) e rode de novo.

## Imagens

- **Print de manchete/página/post:** `node engine/print_manchete.js <url> producao/.../print_<veiculo>.png` (captura o topo da matéria em tela de celular). Abra com Read e confira: manchete legível, sem banner de cookie cobrindo. Na cena, `veiculo` com nome e data.
- **Foto:** `python3 engine/fotos.py <url da matéria da Agência Brasil> <nome>` (salva em `assets/fotos/`; copie para a pasta do vídeo). Só fotos com crédito da Agência Brasil; o script recusa as de agências parceiras.
- Fotos soltas de pessoas (político, famoso, pessoa comum) não entram: pessoa aparece no print da matéria ou na cena `citacao`.
- Nunca recriar um post ou uma manchete: print é print.
