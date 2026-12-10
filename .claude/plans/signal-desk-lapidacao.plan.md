# Plan: Lapidação — superar os concorrentes e buscar ~100% na Hack2Skill

**Base**: 1ª entrega Hack2Skill = **95,34/100 (#47/330)** — código 86 · segurança 98 · eficiência 100 · testes 95 · acessibilidade 94 · alinhamento 99.
**Concorrentes analisados** (agente, 10/12 ~02h40): rubinisk/promptwaves (#3, o mais forte), THIGAMBARAN/Veritas_AI (#2), vektor (#4), signaldesk-ai (#4), crosscheck, prooffolio. #1 não encontrado no GitHub.
**Já feito**: refatoração da UI em `signal_desk/ui/`, testes de interface (AppTest), CI (commit d5b11c2).

## O que os melhores têm e nós não (e a decisão)
| Lacuna | Quem tem | Decisão |
|---|---|---|
| Autoteste de ataques visível (scorecard) | rubinisk | **Fazer**: aba "Attack self-test" com 12 ataques determinísticos, 0 chamadas de IA, espelhada no pytest |
| Base64, injeção em hindi/tâmil, homóglifos | rubinisk, signaldesk-ai | **Fazer** no `shield.py` |
| Choque real que move visivelmente a previsão | vektor, signaldesk-ai | **Fazer**: regra macro setorial determinística (RBI alta/corte) fora do limite ±10, com explicação; boato continua 0 |
| VaR/CVaR 95% | rubinisk, signaldesk-ai | **Fazer** (histórico) |
| Tâmil (idioma indiano extra) | rubinisk, vektor, signaldesk-ai | **Fazer**: tâmil manual + voz `ta-IN` (mantém hindi e português) |
| Registro de previsões exportável | rubinisk | **Fazer**: CSV com data, ação, probabilidade, preço |
| SECURITY.md, lint estrito, gate de cobertura | rubinisk, Veritas | **Fazer**: SECURITY.md, ruff com S/B/SIM/C90, pytest-cov no CI |
| Auditoria de acessibilidade | rubinisk, Veritas | **Fazer**: teste de contraste do tema (WCAG), `lang`, descrições de gráficos; seção no README |
| README com tabela requisito → arquivo → teste | — | **Fazer** |
| Upload de PDF; perguntas livres | rubinisk | **Adiado**: grande e gasta cota |
| Checagem de unidade/período nas citações | crosscheck | **Adiado** (risco de falsos positivos) |

## Ordem de execução (~3h30)
1. Escudo endurecido + autoteste de 12 ataques (UI + pytest).
2. Regra macro setorial para choques reais.
3. VaR/CVaR; tâmil; registro de previsões.
4. Engenharia: SECURITY.md, ruff estrito, cobertura no CI, testes de acessibilidade, README.
5. Validar, roteiro do vídeo, screenshots, 2ª entrega (Hack2Skill tentativa 2 + Devfolio).
