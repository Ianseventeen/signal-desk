# Signal Desk — instruções do projeto

Hackathon promptwaves 2026. PRD: `.claude/prds/signal-desk.prd.md`. Pesquisa de referência: `docs/research-notes.md`.
Prazo duro: Devfolio fecha 10/12/2026 ~11h30 (Brasília); Hack2Skill fecha 15h29 (só 2 tentativas de envio).

## Como planejar e decidir (vale para `/plan`, `/ecc:plan` e qualquer decisão técnica)

Sempre leia o PRD **e** `docs/research-notes.md` antes de planejar.

1. **Pensamento crítico obrigatório.** Para cada decisão importante (stack, arquitetura dos agentes, fonte de dados, método de previsão, defesa contra manipulação, deploy), apresente 2–3 alternativas com prós, contras, tempo estimado e impacto na nota do hackathon, e justifique a escolha. Não siga a primeira ideia.
2. **Valide com agentes e skills antes de implementar:**
   - decisões ambíguas ou trade-offs → skill `ecc:council` (debate estruturado de 4 vozes);
   - arquitetura → agente `ecc:architect` ou `ecc:planner`;
   - antes de escrever código do zero → skill `ecc:search-first` (procurar bibliotecas prontas);
   - defesa contra prompt injection e conteúdo não confiável → skill `ecc:agent-security-hardening` e agente `ecc:security-reviewer`;
   - métricas de qualidade dos agentes (previsão, filtro) → skill `ecc:eval-harness`;
   - entregas críticas → skill `ecc:santa-method` (dois revisores independentes) ou agente `ecc:code-reviewer`.
   Registre em uma linha o que cada um apontou e o que mudou por causa disso.
3. **Decida com números quando houver dúvida:** rode um teste rápido ou uma comparação (precisão, Brier score, falsos positivos, tempo, custo de API) em vez de decidir por opinião. Mostre a tabela.
4. **Testes são parte da entrega, não extra:** casos de teste do filtro de manipulação (incluindo os 3 Market Shocks), backtest da previsão contra a taxa-base e checagem de citação. Use `ecc:tdd-workflow` quando fizer sentido.
5. **Orçamento de tempo:** o pensamento crítico não pode estourar o prazo. Se uma comparação não cabe, escolha a opção mais segura, registre o porquê e siga. Corte extras antes de cortar testes.

## Regras do hackathon que o código precisa respeitar
- Repositório público, < 10 MB, **uma única branch (`main`)** — nunca criar outras branches.
- Nunca versionar `.env`, dados brutos ou vídeos.
- README em inglês: listar fontes de dados e declarar o uso de assistentes de IA.
- Apenas operações simuladas; avisos de "educação, não recomendação" na interface.
- Juízes precisam conseguir adicionar um item ao feed e rodar a análise de novo, ao vivo.
