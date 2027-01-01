---
name: pb-minuto-marcas
description: Como o PB Minuto remove marcas d'água, logos e textos fixos dos portais em vídeos e fotos (regra 18). Use ao calibrar um perfil novo, investigar marca que sobrou no vídeo ou avaliar um motor de inpainting.
---

# Remoção de marcas (regra 18)

Vale para todo vídeo e foto de parceiro e de viral autorizado. O fluxo já roda sozinho em `parceiro.montar`; esta skill diz como conferir e melhorar.

## O que o sistema faz hoje (em ordem)
1. **Faixa e moldura**: `recortar_grade` (opção `grade`), `cortar_topo` (`topo=N`), `cortar_faixa` (`faixa`): tiram a moldura e a faixa de manchete do parceiro.
2. **Logo fixo translúcido**: `tirar_marca_fixa` (ffmpeg `removelogo`) apaga o traço do logo; vale para todos os perfis (`semmarca` desliga).
3. **Marca parada e texto fixo**: `detectar_marcas` acha o que fica parado enquanto a imagem mexe e desfoca (`PARCEIRO_AUTO_MARCA`).
4. **Fotos**: LaMa apaga a marca nas imagens dos posts de imagem.
5. **Cobertura final**: degradê preto no alto e embaixo, bloco da logo do PB Minuto e manchete própria.

## Conferir
- Rodar Actions > parceiro > `amostra` ou `teste-parceiro` com o ID do Reels e olhar os quadros da prévia (ramo `previa-parceiro`):
  a marca do portal não pode aparecer no quadro de 1 s e de 4 s.
- Marca que sobrou: `calibrar-marca` aprende a marca fixa de um perfil comparando vários posts; depois ajustar `topo=`, `faixa=` ou `PARCEIRO_COBRIR`.

## Motor novo (inpainting de vídeo) — só com decisão do Arthur
Marca em movimento ou sobre fundo que muda pede inpainting de vídeo (ex.: ProPainter, serviços como RunComfy ou each::sense).
Antes de ligar: (1) licença (ProPainter tende a ser só uso não comercial); (2) enviar o vídeo do parceiro a um serviço de fora
precisa de OK e de chave própria; (3) custo e tempo por vídeo 4K. Ligar por variável, nunca por padrão.
