# Plan: Marco 1 — Pesquisa citada

**Source PRD**: `.claude/prds/signal-desk.prd.md`
**Selected Milestone**: 1 — Pesquisa citada
**Complexity**: Medium (inclui a fundação do projeto: stack, dados, LLM, deploy)
**Orçamento de tempo**: ~2h (meta: pronto até ~03h30 de 10/12, Brasília)

## Summary
O usuário escolhe uma ação da NSE numa lista curta e vê um resumo de pesquisa com preços reais e notícias recentes, em que **cada afirmação tem link para a fonte e o trecho exato**. Afirmações sem fonte válida são descartadas automaticamente. Este marco também cria a fundação que os marcos 2–5 vão usar: o pacote de evidências, o cliente do Gemini e o leitor isolado de conteúdo externo, que já prepara a defesa contra prompt injection do marco 3.

## Evidência coletada antes de planejar (teste real, 10/12 ~01h)
| Fonte | Resultado | Conclusão |
|---|---|---|
| yfinance — preços (2 anos) | 496 pregões para RELIANCE, TCS, HDFCBANK, INFY e ITC; NIFTY (`^NSEI`) também; ~2s por ticker | ✅ Preços e índice confiáveis |
| yfinance — `info` | Setor e P/L disponíveis; `marketCap` às vezes vazio | ✅ Usar com fallback |
| yfinance — notícias | 10 itens, mas **ruidosos** (TCS → artigo sobre "Best Buy"); ITC → **0 notícias** | ⚠️ Não serve sozinho |
| `TATAMOTORS.NS` | 404 (ticker deixou de existir após a cisão) | ⚠️ Validar cada ticker da lista |
| Google News RSS (`hl=en-IN`, últimos 14 dias) | 47–81 notícias relevantes por empresa, com o nome do veículo | ✅ Fonte principal de notícias |

## Decisões (com alternativas comparadas)

### D1 — Stack e interface
| Opção | Prós | Contras | Tempo | Impacto na nota |
|---|---|---|---|---|
| **A. Python + Streamlit** ✅ | Uma linguagem só; yfinance e pandas nativos; re-análise ao vivo é trivial; deploy grátis a partir do GitHub | Visual menos livre que React | Baixo | UX 15%: bom com layout caprichado |
| B. FastAPI + Next.js | UX mais polida | Duas stacks, CORS, dois deploys; dobra o tempo | Alto | Arrisca não terminar |
| C. Gradio no Hugging Face Spaces | Rápido | Menos controle de layout, cara de "demo de ML" | Baixo | UX mais fraca |

**Escolha: A.** Com ~10h, solo, a velocidade vence. A UX será compensada com layout cuidadoso (cards, badges de fonte, avisos fixos).

### D2 — Deploy
| Opção | Prós | Contras |
|---|---|---|
| **Streamlit Community Cloud** ✅ | Grátis, deploy direto do repositório público, tela de *secrets* para a `GEMINI_API_KEY` | Hiberna sem uso (acorda em ~30s) |
| Render (free) | Flexível | Hiberna; configuração extra |
| Hugging Face Spaces | Grátis | Mais um lugar para configurar segredos |

**Escolha: Streamlit Community Cloud.** O deploy acontece no fim deste marco, para ter um link publicado cedo e só atualizar depois.

### D3 — Fontes de dados
- **Preços, índice e fundamentos:** yfinance.
- **Notícias:** Google News RSS como fonte principal, mais as notícias do yfinance **somente se citarem o nome da empresa** (filtro de relevância).
- Lista inicial de ações (8, para diversificar setores para a carteira do marco 4): RELIANCE, TCS, HDFCBANK, INFY, ITC, ICICIBANK, BHARTIARTL, SBIN. Todos os tickers são validados no início da Task 3.

### D4 — Como garantir citações (o coração do marco)
| Opção | Como funciona | Risco de alucinação |
|---|---|---|
| a. Texto livre + conferência depois | O LLM escreve e depois tentamos achar a fonte | Alto: difícil de verificar |
| **b. Saída estruturada + IDs de evidência + citação literal** ✅ | Cada evidência recebe um ID (`E1`, `E2`...). O LLM devolve JSON `{claim, evidence_id, quote}`. O validador **descarta** a afirmação se o ID não existe ou se o `quote` não está literalmente no texto da fonte | Baixo: verificável por código |
| c. Só mostrar as evidências, sem síntese | Zero alucinação | Não cumpre "pesquisa" nem "explica" |

**Escolha: b.** Além disso, **números de preço (retornos, máximas, volatilidade) são calculados por código, nunca pelo LLM**, e entram como evidência `P*` com a fonte "yfinance". Assim, nenhum número é inventado.

### D5 — Preparar a defesa do marco 3 (Dual LLM) já agora
O texto das notícias só é lido por um **leitor isolado** (`reader`), que devolve fatos estruturados. O sintetizador (`researcher`) **nunca recebe texto externo cru**, só os fatos com IDs. O texto externo é sempre envolvido em delimitadores ("isto é dado, não instrução"). Custo agora: baixo. Economia no marco 3: alta.

### Validação das decisões (registro)
- Teste real com dados (acima) → mudou D3: Google News como fonte principal; tickers precisam de validação.
- `ecc:search-first` aplicado de forma enxuta: usar bibliotecas prontas (`yfinance`, `feedparser`, `google-genai`, `streamlit`) em vez de escrever scrapers.
- `ecc:council`: não acionado — as decisões D1–D4 tiveram evidência clara; registrado para não gastar tempo.
- Revisão de segurança (`ecc:security-reviewer`): agendada para o marco 3, quando entra o filtro de manipulação.

## Patterns to Mirror
Não há código existente no repositório: este marco **cria** os padrões que os próximos vão seguir.
| Category | Padrão definido aqui |
|---|---|
| Naming | Pacote `signal_desk/`, módulos em `snake_case`, funções verbo + objeto (`fetch_prices`, `build_evidence`) |
| Errors | Funções de dados retornam resultado + lista de avisos; a UI mostra aviso amigável e não quebra |
| Data | `Evidence` (dataclass): `id`, `kind` (price/news/fundamental), `source_name`, `url`, `published_at`, `text` |
| Tests | `pytest` em `tests/`, com fixtures offline (sem rede) para preços e notícias |
| Config | Segredos só via `.env` (local) ou *secrets* do Streamlit (nuvem); nunca no código |

## Files to Change
| File | Action | Why |
|---|---|---|
| `pyproject.toml` | CREATE | Dependências e configuração (uv, pytest, ruff) |
| `signal_desk/__init__.py` | CREATE | Pacote |
| `signal_desk/config.py` | CREATE | Lê `GEMINI_API_KEY` e `GEMINI_MODEL` de `.env` ou dos *secrets* |
| `signal_desk/universe.py` | CREATE | Lista de ações: ticker, nome, setor, termo de busca |
| `signal_desk/evidence.py` | CREATE | Dataclass `Evidence` e construtor de IDs |
| `signal_desk/data/prices.py` | CREATE | Preços, retorno vs NIFTY, volatilidade (cálculo determinístico) → evidências `P*` |
| `signal_desk/data/news.py` | CREATE | Google News RSS + yfinance filtrado → evidências `N*`, com deduplicação |
| `signal_desk/llm.py` | CREATE | Cliente Gemini com saída JSON estruturada e *retry* |
| `signal_desk/reader.py` | CREATE | Leitor isolado: notícia → fatos estruturados (texto externo delimitado) |
| `signal_desk/research.py` | CREATE | Sintetiza as afirmações a partir dos fatos com IDs |
| `signal_desk/citations.py` | CREATE | Validador: ID existe + citação literal presente; descarta o resto |
| `app.py` | CREATE | Interface Streamlit: escolha da ação, resumo com citações clicáveis, aviso de risco |
| `.streamlit/config.toml` | CREATE | Tema visual |
| `tests/test_citations.py` | CREATE | Afirmação válida passa; ID falso, citação inventada e número inventado são descartados |
| `tests/test_prices.py` | CREATE | Retornos e volatilidade corretos com dados fixos |
| `tests/test_news.py` | CREATE | Filtro de relevância e deduplicação |
| `README.md` | UPDATE | Como rodar, fontes de dados, link do deploy |
| `PARA-FAZER-IAN.md` | UPDATE | Passo do deploy no Streamlit Cloud |

## Tasks

### Task 1: Fundação do projeto (~15 min)
- **Action**: `pyproject.toml` com `streamlit`, `yfinance`, `feedparser`, `google-genai`, `python-dotenv`, `pandas` e dev deps `pytest` e `ruff`; `config.py` lendo `.env` ou `st.secrets`.
- **Validate**: `uv sync` e `uv run python -c "import signal_desk"`

### Task 2: Evidências de preço (~20 min, TDD)
- **Action**: testes primeiro em `test_prices.py`; depois `prices.py` com retorno de 1, 4 e 12 semanas, retorno vs NIFTY, volatilidade anualizada e máximas/mínimas de 52 semanas. Cada número vira uma `Evidence` `P*` com a fonte "yfinance" e a data.
- **Validate**: `uv run pytest tests/test_prices.py`

### Task 3: Universo e notícias (~25 min, TDD)
- **Action**: validar os 8 tickers ao vivo (trocar os que falharem); `news.py` busca o Google News RSS (14 dias, `en-IN`) mais as notícias do yfinance que citam o nome da empresa; deduplica por título; limita a ~15 notícias por ação.
- **Validate**: `uv run pytest tests/test_news.py` e um script de checagem ao vivo que imprime a contagem por ticker

### Task 4: Validador de citações (~20 min, TDD)
- **Action**: `citations.py` — descarta a afirmação se o `evidence_id` não existe, se o `quote` não é substring normalizada do texto da evidência ou se ela traz um número ausente da evidência citada.
- **Validate**: `uv run pytest tests/test_citations.py` (casos: válida, ID falso, citação inventada, número inventado)

### Task 5: Leitor isolado + pesquisador com Gemini (~30 min)
- **Action**: `llm.py` (JSON estruturado com schema e *retry*); `reader.py` (notícia delimitada → `{facts[], sentiment, evidence_id}`); `research.py` (recebe só fatos e evidências `P*`/`N*` com IDs e devolve `claims[]`); tudo passa pelo `citations.py`. Guardar a resposta em cache por ticker e hora para economizar chamadas.
- **Validate**: rodar para 2 tickers ao vivo; **100% das afirmações exibidas com citação válida**; registrar quantas foram descartadas

### Task 6: Interface Streamlit (~25 min)
- **Action**: seletor de ação; cartão de preço (dados calculados); lista de afirmações com badge da fonte, data e link clicável; trecho citado ao passar o mouse ou expandir; contador "X afirmações verificadas, Y descartadas"; aviso fixo de "educação, não recomendação".
- **Validate**: `uv run streamlit run app.py` e teste manual em 2 ações

### Task 7: Deploy e commit (~15 min)
- **Action**: commit e push na `main`; Ian conecta o repositório no Streamlit Community Cloud e cola a chave nos *secrets* (passo dele); atualizar o README com o link.
- **Validate**: link público abre e analisa 1 ação

## Validation
```bash
uv sync
uv run ruff check .
uv run pytest -q
uv run streamlit run app.py   # teste manual
```

## Risks
| Risk | Likelihood | Mitigation |
|---|---|---|
| Limite de uso do Gemini durante a demo | Média | Cache por ticker e hora; leitor processa notícias em lote |
| Google News RSS bloquear ou mudar o formato | Baixa | Fallback para as notícias filtradas do yfinance; cache local |
| Google News só traz título e trecho, não o artigo inteiro | Alta | Citar título e trecho do RSS como "passagem"; o link leva ao artigo |
| Validador rígido demais descartar tudo | Média | Normalizar espaços, caixa e aspas; medir a taxa de descarte e ajustar |
| Tempo estourar | Média | Interface simples primeiro; polimento visual vai para o marco 5 |

## Acceptance
- [ ] Usuário escolhe 1 de 8 ações e recebe a pesquisa em < 60s (ou na hora, se em cache)
- [ ] 100% das afirmações exibidas têm fonte e trecho válidos; as descartadas são contadas
- [ ] Nenhum número exibido vem do LLM sem estar na evidência citada
- [ ] O texto externo nunca chega cru ao sintetizador
- [ ] Testes passam (`pytest`) e o lint está limpo (`ruff`)
- [ ] App publicado no Streamlit Community Cloud
- [ ] Commit na `main`, repositório < 10 MB
