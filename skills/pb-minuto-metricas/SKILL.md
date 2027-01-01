---
name: pb-minuto-metricas
description: Lê e explica as métricas do PB Minuto (alcance, views, Stories, parceiros, editorias, horários) e transforma em decisões. Use ao montar ou interpretar o relatório semanal ou quando perguntarem "o que está dando resultado".
---

# Métricas e relatório do PB Minuto

Adaptada da skill `analytics-and-reporting` (MIT, Frank Heijdenrijk).

## Fontes
- `python main.py insights`: lê as métricas dos posts na API da Meta e grava no banco.
- `pbminuto/publicacao/relatorio.py` (Actions > relatorio, segundas 08h43 de Fortaleza): tabelas por categoria do
  mix, editoria, horário, origem e versão do gancho, mais 3 recomendações.
- `state/parceiro.json`: por vídeo de parceiro, `categoria`, `editoria`, `story` (id do Story, se saiu) e
  `alcance` (views ou curtidas+comentários do post original, gravado na publicação desde 01/01/2027).

## Como analisar (nesta ordem)
1. **Meta do período**: alcance médio por post e quantos posts saíram (cota: 100 publicações/24h, Story conta 1).
2. **O que rendeu**: comparar cada grupo com a média geral. Menos de 20% de diferença é ruído.
3. **Parceiro x portal**: origem "parceiro" contra "notícia do portal", por categoria.
4. **Stories**: posts com `story` preenchido contra os sem; o alcance original (`alcance`) do parceiro prevê o resultado no nosso perfil?
   Se sim, o corte `STORIES_PERCENTIL` está certo; se não, subir ou descer.
5. **Três ações**: cada uma com número, prazo e variável a mexer (`MIX`, `AB_GANCHO`, `STORIES_PERCENTIL`).

## Regras
- Mostrar o número e a base ("12 posts"), nunca só o percentual.
- Amostra pequena (menos de 10 posts no grupo) vira "ainda sem base".
- Correlação não é causa: para provar, usar a skill `pb-minuto-teste-ab`.
- Não inventar métrica que a API não devolve (sem views da Meta para Reels de terceiros: usa curtidas+comentários).
