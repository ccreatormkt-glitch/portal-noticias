---
name: pb-minuto-stories
description: Regras e ajustes dos Stories do PB Minuto (só os vídeos de parceiro mais vistos, STORIES=top). Use ao mudar quantos Stories saem, o corte de views ou ao avaliar se os Stories valem a vaga.
---

# Stories do PB Minuto

Adaptada da skill `stories-strategy`. Regra completa: `REGRAS.md`, seção 8.

## Como está (desde 01/01/2027, pedido do Arthur)
- `STORIES=top`: só o vídeo de parceiro da Paraíba (cg, jp, sertao, pb) que ficou acima do percentil
  `STORIES_PERCENTIL` (70 = top 30%) dos posts do perfil dele na rodada. Métrica: `parceiro.metrica`
  (views pela HikerAPI; sem views, curtidas + comentários). Código: `parceiro.destaque`, `publish.story_se_paraiba`.
- Notícia do portal, Brasil e Mundo: só no feed.
- Cada Story gasta 1 das 100 publicações/24h e dobra a espera do ritmo.
- Voltar ao antigo: `STORIES=paraiba`. Desligar: `nenhum`.

## Como ajustar
- Poucos Stories demais: baixar `STORIES_PERCENTIL` (50 = metade dos posts).
- Stories sem resultado: subir (80 ou 90) ou comparar com `pb-minuto-metricas`.
- Decidir por dado: testar 2 semanas em cada valor (ver `pb-minuto-teste-ab`), sem mudar mais nada.

## Boas práticas do formato
O Story é o mesmo vídeo do feed, cortado em 59 s. Começar forte nos primeiros 2 s (o gancho da manchete já faz isso).
Medir: toques para avançar e saídas (Insights do Instagram), não só views.
