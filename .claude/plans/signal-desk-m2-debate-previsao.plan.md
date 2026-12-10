# Plan: Marco 2 — Debate e previsão

**Source PRD**: `.claude/prds/signal-desk.prd.md`
**Selected Milestone**: 2 — Debate e previsão
**Complexity**: Large · **Orçamento**: ~2h30 (meta ~04h30 de 10/12, Brasília)
**Aprovação**: Ian autorizou seguir o plano sem pausa de confirmação (10/12 ~01h35).

## Summary
Três agentes com visões diferentes (otimista, pessimista, cético) argumentam sobre a ação usando **apenas os fatos verificados do marco 1**, e um juiz forma a tese. A previsão — "probabilidade de a ação superar o NIFTY 50 nas próximas 4 semanas (20 pregões)" — **não é chutada pela IA**: parte de uma âncora quantitativa escolhida por backtest, e a IA só pode ajustá-la dentro de um limite, com mediana de várias execuções.

## Decisões (alternativas comparadas)

### D1 — De onde vem a probabilidade
| Opção | Prós | Contras |
|---|---|---|
| a. Juiz LLM dá o número direto | Simples | A pesquisa mostra que LLMs ficam piores que a taxa-base; não dá para fazer backtest |
| **b. Âncora quantitativa + ajuste limitado do juiz** ✅ | Âncora testável em 10 anos de dados; a IA só ajusta com motivo citado; extremos contidos | Mais código |
| c. Só modelo quantitativo | 100% testável | Ignora notícias; não cumpre "debate" |

**Escolha: b.** A âncora é escolhida **por números**: o backtest compara (1) 50% fixo, (2) taxa-base histórica da ação e (3) regressão logística com sinais de preço, em janelas *walk-forward* sem sobreposição. Vence quem tiver o menor Brier.

### D2 — Ajuste do juiz
- Limitado a **±10 pontos percentuais** sobre a âncora, citando fatos.
- **3 execuções** do juiz com temperatura moderada → **mediana** (reduz variância) e a dispersão vira a "incerteza" mostrada.
- **Encolhimento de 50%** do ajuste em direção à âncora (a pesquisa mostra que LLMs exageram).
- O ajuste da IA **não é backtestável** (não temos notícias de datas passadas sem vazamento); isso fica declarado honestamente na interface e no README.

### D3 — Formato do debate (anti "Degeneration-of-Thought")
| Opção | Custo | Risco |
|---|---|---|
| Várias rodadas livres | Alto | Convergência para o mesmo erro |
| **Abertura independente (em paralelo) + 1 réplica + juiz** ✅ | 6 chamadas em 2 lotes paralelos + 3 do juiz | Baixo |
| Sem réplica | Menor | Debate raso |

Cada argumento é uma afirmação com `fact_ids` e passa pelo **mesmo validador de citações** do marco 1. O cético é obrigatório: procura evidência fraca, antiga ou de fonte única.

### Validação das decisões (registro)
- Backtest numérico decide a âncora (D1).
- Pesquisa (`docs/research-notes.md` §2) embasa D2 e D3.
- `ecc:council`: não acionado — trade-offs resolvidos por dados e pesquisa.

## Files to Change
| File | Action | Why |
|---|---|---|
| `signal_desk/forecast/__init__.py` | CREATE | Subpacote |
| `signal_desk/forecast/features.py` | CREATE | Sinais de preço e alvo (superar o índice em 20 pregões) |
| `signal_desk/forecast/backtest.py` | CREATE | Walk-forward, Brier, calibração; compara 3 âncoras |
| `signal_desk/forecast/anchor.py` | CREATE | Probabilidade-âncora ao vivo usando o vencedor do backtest |
| `signal_desk/debate.py` | CREATE | Agentes bull/bear/cético, réplica, juiz, agregação |
| `signal_desk/research.py` | UPDATE | Encadear debate + previsão no resultado |
| `scripts/run_backtest.py` | CREATE | Gera `docs/backtest.json` e `docs/backtest.md` |
| `app.py` | UPDATE | Cartão de previsão, debate em colunas, evidência do backtest |
| `tests/test_forecast.py` | CREATE | Brier, features sem vazamento, limites do ajuste, agregação |
| `pyproject.toml` | UPDATE | `scikit-learn` |

## Tasks
1. **Features e alvo** (TDD): sinais = excesso de retorno 20d e 60d vs índice, volatilidade 20d, distância da máxima de 52s; alvo = excesso dos **próximos** 20 pregões > 0. Teste garante que nenhum sinal usa dado futuro.
2. **Backtest** (TDD no Brier): 10 anos, 8 ações, amostras a cada 20 pregões, walk-forward por ano; métricas: Brier, Brier Skill vs 50%, calibração por faixas. Rodar e salvar em `docs/`.
3. **Âncora ao vivo**: aplica o vencedor do backtest aos dados de hoje.
4. **Debate + juiz**: abertura paralela (3), réplica paralela (3), juiz ×3 paralelo; todos só veem fatos verificados (nunca texto externo cru).
5. **Previsão final**: `âncora + 0,5 × clamp(mediana dos ajustes, ±10pp)`, limitada a [5%, 95%]; dispersão dos 3 juízes; "o que mudaria a previsão".
6. **Interface**: cartão da previsão com a decomposição âncora → ajuste → final, 3 colunas do debate, tese do juiz, expander "Como sabemos que isso funciona" com a tabela do backtest.
7. **Validar e enviar**: pytest, ruff, teste no navegador, push, checagem no app publicado.

## Validation
```bash
uv run pytest -q && uv run ruff check .
uv run python scripts/run_backtest.py
uv run streamlit run app.py
```

## Risks
| Risk | Likelihood | Mitigation |
|---|---|---|
| Âncora não ganha de 50% (mercado é quase aleatório em 4 semanas) | Alta | Reportar honestamente; usar a melhor âncora mesmo que o ganho seja pequeno — calibração honesta vale nota |
| Tempo de análise > 90s com 9+ chamadas | Média | Chamadas em paralelo (threads); cache de 1h |
| Limite de uso do Gemini | Média | Cache; reduzir juízes para 2 se necessário |
| Juiz ignora o formato | Baixa | Schema JSON + clamp em código |

## Acceptance
- [ ] Backtest publicado em `docs/backtest.md` com Brier das 3 âncoras
- [ ] Previsão sempre mostra âncora → ajuste → final, dispersão e motivos citados
- [ ] Argumentos do debate passam pelo validador de citações
- [ ] Testes e lint passam; app publicado atualizado
