# Imagens de apoio sem custo

Use só material próprio do usuário ou com licença livre. Não baixe de Google Imagens, Pinterest ou perfis de outras pessoas.

## Open Images (fotos, funciona sem chave)

Fotos do Flickr com licença CC BY 2.0: uso livre, com crédito ao autor.

1. Baixe de `https://storage.googleapis.com/openimages/`: `v7/oidv7-class-descriptions.csv`, `2018_04/{validation,test}/{validation,test}-images-with-rotation.csv` e `v7/oidv7-{val,test}-annotations-human-imagelabels.csv` (uns 180 MB).
2. Procure por etiqueta (`Fireworks`, `Dumbbell`, `Alarm clock`, `Calendar`, `Hammock`, `Sunset`) e por palavra em inglês na coluna `Title` (`marathon`, `running`, `sunrise`, `gym`, `construction`). O título encontra o que a etiqueta não tem.
3. Baixe candidatas de `https://open-images-dataset.s3.amazonaws.com/<validation|test>/<ImageID>.jpg`, monte uma folha de miniaturas e escolha olhando. Etiqueta errada é comum.
4. Recorte em 9:16 e aumente: `python3 scripts/melhorar.py foto.jpg pasta/ img/nome.jpg 0.5 0.5 1` (centro x, centro y, parte da altura usada). Olhe o recorte.
5. Guarde `Author`, `Title` e `OriginalLandingURL` e entregue os créditos prontos para colar.

## Wikimedia Commons (fotos e vídeos)

`commons.wikimedia.org/w/api.php` tem vídeos, mas costuma recusar por excesso de pedidos. Respeite o `retry-after`; se continuar recusando, siga com as fotos.

## Como escolher

- Uma imagem que qualquer pessoa liga ao assunto em um segundo.
- Prefira objetos, paisagens, silhuetas e pessoas de costas. Evite rosto reconhecível de desconhecido, criança em close e marca d'água.
- Cuidado com texto em outro idioma e com data ou ano errado.
- Para fé, confirme se o símbolo combina com a crença da pessoa. Céu e luz servem a todos.
