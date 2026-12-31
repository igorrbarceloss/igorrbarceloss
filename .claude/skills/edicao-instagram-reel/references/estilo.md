# Estilo e roteiro

## De onde veio

Medido em quatro Reels de @pedro.andradeok: `DNB92SoMJL7` (conselho para a câmera, vertical; é a base principal), `DfyVhseRL8Z` (cinematográfico, com imagens de apoio), `DeVIyCrx29Y` (tutorial) e `C0cqnQHL6f0` (mais antigo, legenda amarela; não seguido).

| Elemento | Na referência | Aqui |
|---|---|---|
| Abertura | Preto e branco que ganha cor em ~0,2 s | Igual (`abertura_pb`) |
| Texto do gancho | Empilhado à esquerda, palavra por palavra, linhas coladas | Igual, no espaço vazio acima do rosto |
| Letra | Sem serifa pesada, espaçamento negativo, off-white | Inter Display Bold, -4,5%, `#F0EADE` |
| Ênfase | Itálico serifado em uma palavra | Instrument Serif Italic, entre `*asteriscos*` |
| Legenda | 1 a 4 palavras, caixinha preta justa, a ~61% da altura, pequena | Mesma posição, porém maior, a pedido do usuário |
| Cor | Escura, dessaturada, sombras frias, pele quente | `cinema` |
| Câmera | Aproximação lenta, mais forte na frase-chave | Igual, sempre suave |
| Tela cheia | Fundo branco com letra preta, ~0,4 a 1,5 s | `cartoes`, branco ou preto |
| Entrada do texto | Seca, no tempo da fala, sem efeito | Igual |
| Volume | -14,4 LUFS | -14 LUFS |

## Roteiro

Os números são os índices das palavras impressos pela transcrição. `ate` é a palavra que encerra o elemento (exclusiva); `null` vai até o fim.

```json
{
  "espelhar": true,
  "inicio": 0.45,
  "fim": 204.4,
  "cor": "cinema",
  "gancho": {"linhas": ["não espere", "2027 pra", "*recomeçar*"], "dura": 4.6},
  "legendas": [[0, 1, "Fala, turma!"], [2, 3, "Bom dia,"], [4, 4, ""]],
  "palavras": [{"linhas": [[97, "altos"], [98, "e *baixos*"]], "ate": 100}],
  "cartoes": [{"linhas": [[169, "é de"], [171, "*recomeçar*"]], "ate": 173, "fundo": "branco"}],
  "pasta_imagens": "pasta/img",
  "imagens": [{"arquivo": "halteres.jpg", "de": 28, "ate": 31}],
  "zooms": [{"de": 112, "ate": 125, "z": 1.1}]
}
```

- `legendas`: `[primeira, última, texto]`, cobrindo todas as palavras em ordem; texto vazio esconde. Use 2 a 5 palavras e quebre onde a pessoa respira.
- `palavras`: texto grande no espaço vazio. A legenda some enquanto ele aparece; `"com_legenda": true` mantém as duas, só para textos diferentes.
- `cartoes`: `"t": 77.2` começa em um tempo da gravação em vez de uma palavra. Uma pausa longa debaixo de um cartão é encurtada sem emenda visível, então use cartões nas pausas em que a pessoa se mexe muito.
- `imagens`: foto (ganha movimento lento) ou vídeo em tela cheia, no tempo das palavras. A voz continua. Texto grande e legenda aparecem por cima.
- Opcionais: `pausa` (0.4), `zoom_lento` (0.05), `rosto` (`[0.5, 0.48]`), `altura_palavras` (250), `altura_legenda` (1235), `abertura_pb` (true), `cor`: `cinema`, `suave` ou `nenhuma`.

## Como escolher

- **Gancho:** a ideia mais forte do vídeo em até 6 palavras, tirada do que a pessoa disse. Muita gente começa com "bom dia, turma", e o gancho segura quem ainda não sabe o assunto.
- **Itálico:** uma palavra por bloco, a que carrega o sentimento. Se tudo é destaque, nada é.
- **Texto grande:** um a cada 10 a 15 s. Listas funcionam bem ("paz / amor / prosperidade"), somando uma linha por vez.
- **Imagens:** 1,5 a 4 s cada, na palavra que cita o assunto. Volte sempre ao rosto: ele deve ocupar a maior parte do vídeo, inclusive o começo e o fim.
- **Cartões:** 3 ou 4 em um vídeo de 3 minutos, de 1 a 3 s, nas viradas de assunto.
- **Zoom de ênfase:** nas frases que a pessoa gostaria de ver compartilhadas, com `z` entre 1.08 e 1.13.
- **Margens:** nada importante nos 250 px do topo, nos 400 px de baixo ou nos 120 px da direita, onde ficam os botões dos apps.
