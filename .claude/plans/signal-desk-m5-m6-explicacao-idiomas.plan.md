# Plan: Marcos 5 + 6 — Explicação simples, voz, idiomas e acessibilidade

**Source PRD**: `.claude/prds/signal-desk.prd.md` · **Milestones**: 5 e 6 · **Orçamento**: ~1h30
**Peso**: Explainability & UX 15% + bônus "Voice or an Indian language" (requisito 07). Pedido do Ian: acessibilidade, interculturalidade, idiomas e boa UX.

## Decisões (alternativas comparadas)

### D1 — Explicação para o investidor iniciante
| Opção | Prós | Contras |
|---|---|---|
| a. Resumo escrito por LLM | Fluente | Gasta a cota escassa; pode inventar; precisa de nova validação |
| **b. Resumo gerado por código a partir dos dados verificados** ✅ | Zero alucinação, zero cota, traduzível, testável | Menos "criativo" |

Conteúdo: "O que isso significa para você" em 4 frases (desempenho recente vs índice, risco/volatilidade, o que a previsão diz e por que ~50% é honesto, o que observar) + **glossário** (índice, volatilidade, drawdown, Sharpe, beta, probabilidade) em linguagem simples.

### D2 — Idiomas (interculturalidade)
| Opção | Prós | Contras |
|---|---|---|
| a. Traduzir tudo com LLM em tempo real | Cobre texto dinâmico | Cota, latência, risco de erro em números |
| **b. Textos da interface e do resumo traduzidos manualmente (inglês, हिन्दी, português); texto das fontes fica no idioma original, com aviso** ✅ | Rápido, confiável, sem cota | Afirmações citadas continuam em inglês (honesto: são citações) |

Interculturalidade: valores em **₹ com agrupamento indiano** (₹10,00,000), exemplos com NSE/NIFTY/RBI, sem jargão americano.

### D3 — Voz
| Opção | Prós | Contras |
|---|---|---|
| a. ElevenLabs | Voz excelente | Precisa de chave; sem créditos confirmados |
| **b. Leitura em voz alta do navegador (Web Speech API), voz `hi-IN`/`en-IN`/`pt-BR`** ✅ | Grátis, sem chave | Qualidade depende do dispositivo |

Plano B futuro: se a checagem horária conseguir créditos do ElevenLabs, trocar por eles.

### D4 — Acessibilidade (WCAG 2.2 AA, no que o Streamlit permite)
- Informação nunca só por cor: postura com emoji **e** texto.
- Gráficos com descrição textual ao lado.
- Contraste do tema conferido (texto #0F172A sobre branco; primária #0F766E ≥ 4.5:1).
- Linguagem simples; botão de voz para baixa visão ou baixa alfabetização.
- Atributo `lang` da página conforme o idioma (leitores de tela).

## Files
| File | Action |
|---|---|
| `signal_desk/i18n.py` | CREATE — textos em en/hi/pt, formatação ₹ indiana |
| `signal_desk/explain.py` | CREATE — resumo em linguagem simples e glossário a partir dos dados |
| `tests/test_explain.py` | CREATE — números do resumo vêm dos dados; ₹ indiano; os 3 idiomas completos |
| `app.py` | UPDATE — seletor de idioma, cartão "O que isso significa", glossário, botão de voz, descrições de gráficos |

## Acceptance
- [ ] Resumo simples aparece no topo de cada análise, nos 3 idiomas, sem IA
- [ ] Botão "Ouvir" lê o resumo no idioma escolhido
- [ ] Todas as chaves de tradução existem nos 3 idiomas (teste)
- [ ] Nada transmitido só por cor; gráficos com descrição textual
