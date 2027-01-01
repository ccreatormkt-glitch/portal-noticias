---
name: pb-minuto-teste-ab
description: Desenha e lê testes A/B do PB Minuto (gancho da manchete, horário, editoria, Stories). Use quando o Arthur quiser saber "o que funciona melhor" ou decidir entre duas versões com dados em vez de opinião.
---

# Teste A/B no PB Minuto

Adaptada da skill `experimentation-and-ab-testing` (MIT, Frank Heijdenrijk) para o perfil @pbminuto.

## Regra de ouro
Muda UMA coisa por teste. A regra de decisão é escrita ANTES de publicar. Perfil orgânico não tem
significância estatística: o resultado é direção, não prova. Empate é resposta válida. Nunca inventar resultado.

## O que já está rodando
- **Gancho A/B** (`editor.py`): A = fato primeiro, B = efeito no leitor primeiro. Variável `AB_GANCHO`:
  `ab` alterna post a post (padrão); `A` ou `B` fixa a vencedora. A versão de cada post fica na tabela `variantes`.
- **Stories dos mais vistos** (01/01/2027, `STORIES=top`): o vídeo de parceiro só vai aos Stories se estiver
  no top 30% do perfil dele (`STORIES_PERCENTIL`).

## Como montar um teste (modelo)
1. **Hipótese** em uma frase. Ex.: "Gancho B rende mais alcance que A em Campina Grande."
2. **Variável única** e tudo o mais igual (editoria, categoria do mix, janela de horário).
3. **Métrica principal** e **métrica de proteção** (ex.: alcance sobe, mas salvamentos/alcance não piora).
4. **Regra de decisão** antes de começar: "B ganha se alcance médio for 20% maior ou mais".
5. **Amostra**: no mínimo 7 dias e 10 posts por versão; repetir 3 vezes antes de virar regra.
6. **Registro**: anotar em `state/relatorios/` (o relatório semanal já traz a tabela por versão).

## Testes que valem a pena (do mais para o menos útil)
1. Gancho A x B por categoria (cg, jp, sertao, brasil): o vencedor pode ser diferente em cada uma.
2. `STORIES_PERCENTIL` 70 x 50: Stories a mais trazem visitas ao perfil ou só gastam vaga da cota de 100/24h?
3. Horário: faixas do relatório (`FAIXAS` em `relatorio.py`) com a mesma editoria.
4. Capa do vídeo (segundo 1 x 4 da prévia) no vídeo de parceiro.

## Como ler
Rodar `python main.py insights` e depois `python main.py relatorio` (ou Actions > relatorio). Só mudar a
variável quando a diferença passar de 20% (abaixo disso o relatório já trata como ruído) e o teste tiver se repetido.

## Não fazer
Mudar gancho e horário juntos; decidir com um post viral só; trocar `AB_GANCHO` no meio do teste.
