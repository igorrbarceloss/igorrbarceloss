---
name: edicao-instagram-reel
description: Edita vídeos falados (selfie, no carro, conselho, mensagem, vlog, treino) para Instagram Reels e TikTok no estilo "criador cinematográfico" - texto que entra palavra por palavra misturando letra sem serifa e itálico serifado, legenda em caixinha, cor escura de cinema, zoom lento, cartões de tela cheia e pausas encurtadas sem emenda visível. Use sempre que o usuário pedir para editar, legendar, melhorar ou preparar um vídeo para Instagram, Reels, Stories ou TikTok, mesmo sem citar a skill. Em cada vídeo novo, pergunte antes se pode usar este estilo. Para lances de jogo de futebol, use edicao-futebol.
---

# Edição Instagram Reel

Responda em português simples e faça a edição pelo usuário, em vez de ensinar comandos.

## Antes de tudo: perguntar

O usuário pediu para ser consultado a cada vídeo novo. Faça uma pergunta só, antes de editar:

> Posso usar a skill **edição instagram reel** neste vídeo?

Se ele já disse na própria mensagem para usar esta skill, isso vale como sim. Ajustes no mesmo vídeo não precisam de nova pergunta. Se ele disser não, edite do jeito que ele descrever.

## O que o usuário já disse que não gosta

São correções reais, então evite repetir os erros:

- **Vídeo acelerado.** Nem a fala, nem as pausas.
- **Cara de vários vídeos juntados.** Nada de corte seco nas pausas nem de zoom que pula. O programa procura quadros parecidos e esconde a emenda.
- **Legenda que diminui.** O tamanho é sempre o mesmo; frase longa quebra em duas linhas ou vira duas legendas.
- **Gastar créditos.** Use só ferramentas locais. Serviços pagos (vidIQ, Higgsfield e parecidos) só com o aval dele.

## Passo a passo

Requisitos: `ffmpeg` e `pip install numpy opencv-python-headless pillow openai-whisper`. O modelo de transcrição vem de `openaipublic.azureedge.net`; se a rede bloquear, peça a liberação. Trabalhe em uma pasta temporária e não coloque o vídeo do usuário no repositório.

1. **Transcreva.** Leva uns 3 minutos para 3 minutos de fala; rode em segundo plano.

   ```bash
   python3 scripts/editar.py transcrever video.mp4 pasta/
   ```

   Imprime cada palavra com número e tempo. Leia tudo e corrija de cabeça o que foi mal ouvido.

2. **Olhe o vídeo.** Extraia alguns quadros. Veja onde está o rosto, onde há espaço vazio para o texto grande e se a imagem está espelhada (texto de camisa ao contrário).

3. **Escreva o `roteiro.json`.** O formato e as escolhas de estilo estão em `references/estilo.md`; leia antes do primeiro roteiro.

4. **Veja a prévia** de alguns instantes antes de renderizar. É rápido e evita refazer tudo:

   ```bash
   python3 scripts/editar.py quadro video.mp4 pasta/ roteiro.json 1.5 a.png 20 b.png 58 c.png
   ```

   O texto grande não pode cobrir o rosto. Ajuste `altura_palavras` e `altura_legenda` se precisar.

5. **Renderize** em segundo plano (uns 3 minutos para 3 minutos de vídeo):

   ```bash
   python3 scripts/editar.py render video.mp4 pasta/ roteiro.json saida.mp4
   ```

6. **Confira.** Monte uma folha de quadros do resultado, com os cartões e as trocas de texto. Transcreva `pasta/cut.wav` com o modelo `small` e compare com as legendas para ver se nenhuma palavra foi cortada.

7. **Entregue** o MP4 (serve para Reels e TikTok) e uma sugestão de texto para o post. Diga que não consegue ouvir o áudio e peça uma escutada com fone.

## Limites a dizer com franqueza

- O programa não cria cenas de apoio nem coloca texto atrás da pessoa. Se o usuário mandar imagens próprias, dá para montar à parte.
- Música: sugira adicionar no app, onde a biblioteca já é licenciada.
- Vídeo recebido por mensagem costuma vir comprimido. Peça o original como documento se a imagem estiver ruim.
- Acima de 3 minutos, ofereça cortar repetições. Não corte fala sem perguntar.
- Copie o estilo, nunca o rosto, a marca, as imagens ou os textos do criador de referência.
