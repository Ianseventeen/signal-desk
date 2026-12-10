# Plan: Marco 4 — Carteira simulada com gestão de risco

**Source PRD**: `.claude/prds/signal-desk.prd.md` · **Milestone**: 4 · **Complexity**: Medium · **Orçamento**: ~1h
**Peso na nota**: Risk management 15% (no handbook antigo: Sharpe e drawdown). **0 chamadas de IA** (tudo em código, testável).

## Requisito do desafio
"Paper portfolio within position, sector and drawdown limits, stress-tested."

## Decisões (alternativas comparadas)

### D1 — Como definir os pesos
| Opção | Prós | Contras |
|---|---|---|
| a. Peso igual | Simples, robusto | Ignora risco e as previsões |
| b. Otimização média-variância | "Ótima" no papel | Instável com 8 ativos e 1 ano de dados; superestima o retorno esperado |
| **c. Paridade de risco (inverso da volatilidade) + leve inclinação pela previsão + limites** ✅ | Robusta, explicável a um iniciante, usa as previsões sem confiar demais nelas | Não maximiza retorno |

Inclinação: peso × (1 + 2 × (p − 0,5)), ou seja, uma previsão de 60% aumenta o peso em 20%. Como o backtest mostrou que as previsões são quase 50%, a inclinação é pequena — de propósito.

### D2 — Limites (aplicados em código, iterativamente)
- Posição máxima **20%** · setor máximo **35%** · caixa mínimo **5%**.
- **Regra de drawdown**: se a carteira cair **10%** do pico, a exposição cai para 50% até recuperar (mostrado no backtest).

### D3 — Teste de estresse
1. **Pior janela histórica de 20 pregões** da carteira no último ano.
2. **Cenários hipotéticos** via beta de cada ação vs NIFTY 50: queda de mercado de −10% e −20%; **alta de juros** (−6% em financeiras, −3% nas demais).
3. **Backtest de 1 ano** (pesos fixos; rotulado como ilustrativo): retorno, volatilidade, **Sharpe**, **drawdown máximo**, comparado com peso igual e com o NIFTY 50.

## Files
| File | Action |
|---|---|
| `signal_desk/portfolio.py` | CREATE — pesos com limites, métricas, estresse, regra de drawdown |
| `tests/test_portfolio.py` | CREATE — limites respeitados, soma 100%, Sharpe/drawdown corretos, estresse |
| `app.py` | UPDATE — abas "Pesquisa da ação" / "Carteira simulada" |

## Acceptance
- [ ] Limites de posição, setor e caixa sempre respeitados (testes)
- [ ] Sharpe, drawdown máximo e estresse visíveis e explicados em linguagem simples
- [ ] Avisos: carteira simulada, sem dinheiro real, educação e não recomendação
