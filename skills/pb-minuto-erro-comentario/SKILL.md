---
name: pb-minuto-erro-comentario
description: Passo a passo quando um comentário aponta erro, fake news ou ameaça de processo num post do PB Minuto (regra 16). Use ao receber alerta de state/alertas_comentarios.json ou quando o Arthur relatar reclamação.
---

# Comentário apontando erro (regra 16)

Adaptada da skill `crisis-and-moderation` (MIT, Frank Heijdenrijk). O robô NÃO responde, corrige nem apaga sozinho.

## 1. Triar (em minutos, não horas)
Ler o comentário, o post e a fonte original. Classificar:
- **Erro confirmado** (nome, cidade, foto, número ou fato errado): corrigir.
- **Crítica ou opinião** (discorda da notícia, mas o fato está certo): não apagar, não discutir.
- **Boato sobre nós** ("mentira, não ouvi tiroteio"): checar a fonte; se a fonte sustenta, manter.
- **Spam, ofensa, ameaça**: moderar no app (ocultar/apagar só isso).
- **Ameaça de processo ou pedido de remoção**: parar e avisar o Arthur; não responder publicamente.

## 2. Agir
- Erro confirmado: Actions > **corrigir-noticia** (`post_id` + o que estava errado e o certo). Vira comentário de correção fixado.
- Erro grave que muda o sentido ou caso de luto/crise: Actions > **apagar-post**, e variável `PAUSAR=true` se preciso.
- Corrigir sempre no mesmo lugar do erro, com texto curto: o que estava errado, o que é certo, sem desculpa longa.

## 3. Fechar
Conferir no post que a correção saiu; registrar o caso no log; se o erro veio de um parceiro, avisar para rever a regra de fidelidade (`parceiro.copiado`/dúvidas).

## Nunca
Discutir em comentário, apagar crítica legítima, corrigir sem checar a fonte, ou deixar o robô responder.
