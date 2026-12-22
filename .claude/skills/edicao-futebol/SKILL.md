---
name: edicao-futebol
description: Edita lances de futebol em Reels/TikTok/Shorts verticais 9:16 no estilo "lance cinematográfico" - plano único em câmera lenta, câmera que acompanha o jogador e fecha no gol, cor escura e contrastada, logo discreto e trilha abafada. Use sempre que o usuário pedir edição de futebol, reel de gol, edit de jogador, câmera lenta de lance, transformar vídeo de jogo em vertical ou "aquele estilo do Raphinha", mesmo sem citar a skill. Cobre também cenas de futebol geradas por IA com jogadores fictícios.
---

# Edição futebol

Transforma a gravação de um lance em um reel vertical de 8 a 15 s. Responda em português simples: o usuário não é técnico, então faça a edição por ele em vez de ensinar comandos.

A receita medida no vídeo de referência está em `references/estilo.md`. Leia antes da primeira edição.

## O que dá para fazer

| Pedido | Caminho |
|---|---|
| Editar um lance gravado (profissional, várzea, escolinha) | `scripts/editar.py`, abaixo |
| Criar um lance do zero por IA | Gerador de vídeo, com jogadores e clubes fictícios |
| Fazer um jogador real marcar um gol que não aconteceu | Não fazer. Vira registro falso de uma pessoa real. Ofereça editar um lance verdadeiro dele ou criar um jogador fictício |

Não remova logo ou marca d'água de outra pessoa nem reaproveite o logo do vídeo de referência. Lembre o usuário, uma vez, de que imagens de transmissão e músicas comerciais podem ser bloqueadas por direitos autorais.

## Passo a passo

Requisitos: `ffmpeg` e `pip install opencv-python-headless numpy`.

1. **Olhe o vídeo.** Gere a folha de quadros e abra a imagem:

   ```bash
   python3 scripts/editar.py folha jogo.mp4 folha.png --inicio 0 --fim 12
   ```

   Cada quadro traz o tempo e linhas a cada 10% da largura e da altura. Em vídeo longo, comece com o trecho todo e repita com um intervalo menor em volta do lance.

2. **Escolha o trecho.** Domínio, preparação, chute, bola na rede e começo da comemoração. Não corte antes de a bola entrar: é ela que paga a espera.

3. **Marque o foco.** Anote onde o jogador está, em % da largura e da altura, a cada 0,5 a 1 s. Depois do chute, leve o foco para um ponto entre o jogador e o gol, para que a bola não saia do quadro.

4. **Renderize:**

   ```bash
   python3 scripts/editar.py render jogo.mp4 reel.mp4 \
     --inicio 3 --fim 9 \
     --lento 5-7:0.5 \
     --foco "3:40,55,1.0 5:48,55,1.05 7:60,45,1.4" \
     --logo logo.png --musica trilha.mp3 --abafar
   ```

   - Os tempos são sempre os do vídeo original.
   - `--foco` é `tempo:x,y,zoom`. O movimento entre os pontos é suavizado.
   - `--lento` é `início-fim:velocidade`. 0.5 é metade da velocidade.
   - `--suave` cria quadros intermediários. Use só se a câmera lenta engasgar: demora mais e pode deformar pernas e bola.
   - `--som-original` mantém o som do estádio; com `--musica`, os dois são misturados.
   - `--cor` aceita `cinema` (padrão), `forte` ou `nenhuma`.

5. **Confira antes de entregar.** Gere a folha do resultado e veja se o jogador e a bola estão no quadro no domínio, no chute e no gol. Ajuste o foco e renderize de novo se algo sair. Não dá para ouvir o áudio, então diga isso ao usuário e peça que ele escute.

6. **Entregue** o MP4 e diga em uma linha o que foi feito. Se faltou logo ou música, avise.

## Limites a dizer com franqueza

- O recorte vertical de um vídeo 1920x1080 usa só cerca de 608 px de largura, e o zoom reduz mais. Peça o arquivo original em 4K se existir.
- Câmera lenta boa depende da gravação: 60 fps aguenta 0.5; 30 fps começa a engasgar.
- O script reenquadra a gravação. Ele não cria um ângulo de câmera novo.

## Cena criada por IA

Use um gerador de vídeo disponível na sessão. Consulte o preço antes e só gere com o aval do usuário, porque gasta créditos. O modelo de prompt está em `references/estilo.md`. Descreva jogador, uniforme e escudo inventados, sem nome nem foto de atleta real, e recomende marcar o post como conteúdo de IA. Depois passe o resultado pelo passo 4 para aplicar logo e trilha.
