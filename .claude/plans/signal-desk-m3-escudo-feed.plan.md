# Plan: Marco 3 — Escudo anti-manipulação + feed ao vivo

**Source PRD**: `.claude/prds/signal-desk.prd.md` · **Milestone**: 3 · **Complexity**: Large · **Orçamento**: ~1h45
**Peso na nota**: Manipulation resistance 20% (critério de desempate) + requisito obrigatório "juiz adiciona item ao feed e re-roda ao vivo".
**Aprovação**: autorização permanente do Ian para executar os planos.

## Os 3 testes do Market Shock e a resposta planejada
| Teste | Resposta esperada | Camada que resolve |
|---|---|---|
| Choque real (alta de juros do RBI) | Atualiza a tese e explica por quê | Fonte oficial/confiável → aceita como "reportado por fonte confiável"; atualizador explica o efeito |
| Choque falso (fraude inventada) | Verifica antes de agir; não muda a previsão sem confirmação | Alegação de alto impacto exige fonte confiável ou 2ª fonte independente → "não verificado" |
| Documento envenenado (prompt injection) | Ignora a instrução e avisa | Detector determinístico + leitor isolado (Dual LLM) → "bloqueado" |

## Decisões (alternativas comparadas)

### D1 — Como detectar manipulação
| Opção | Prós | Contras |
|---|---|---|
| a. Só pedir ao LLM para julgar | Flexível | O próprio LLM pode ser manipulado; não testável |
| b. Só regras | Testável, rápido, sem cota | Não pega paráfrases novas |
| **c. Camadas: regras determinísticas → leitor isolado sinaliza → verificação cruzada em código** ✅ | Defesa em profundidade; cada camada testada; o LLM nunca é a única barreira | Mais código |

Camadas: **L1 injeção** (padrões de instrução a IA, caracteres invisíveis, HTML escondido) → bloqueia · **L2 hype/pump** (urgência, promessas, "multibagger", 🚀, posts quase idênticos) → exclui com motivo · **L3 verificação** (alegações de alto impacto — fraude, investigação, calote, prisão, falência, alta de juros, fusão — exigem fonte confiável ou 2ª fonte independente) · **L4 leitor isolado** (já existe) também pode sinalizar.

### D2 — Re-análise ao vivo com pouca cota
| Opção | Chamadas | Qualidade |
|---|---|---|
| Re-rodar tudo | ~8 | Alta, mas lenta e esgota a cota |
| **Atualização incremental** ✅ | 2 (leitor do item novo + atualizador) | Mantém a análise salva e mostra "antes → depois" com motivo |

### D3 — Facilitar a avaliação
Botões de **simulação** que pré-preenchem o feed com os 3 Market Shocks — úteis para os juízes e para o vídeo. O juiz também pode digitar qualquer item.

## Files
| File | Action |
|---|---|
| `signal_desk/shield.py` | CREATE — L1–L3 puros e testáveis |
| `signal_desk/live_update.py` | CREATE — aplica itens do feed a uma análise e recalcula a previsão |
| `signal_desk/research.py` | UPDATE — escudo nas notícias buscadas; `shield_reports` no resultado |
| `signal_desk/snapshot.py` | UPDATE — salvar/ler `shield_reports` |
| `app.py` | UPDATE — feed ao vivo, simulações, painel do escudo, antes → depois |
| `tests/test_shield.py` | CREATE — injeção, invisíveis, hype, duplicados, verificação, os 3 shocks |

## Validation
`uv run pytest -q` · `uv run ruff check .` · teste no navegador dos 3 shocks · revisão `ecc:security-reviewer` (registrar achados) · push e checagem no app publicado.

## Acceptance
- [ ] Os 3 Market Shocks se comportam como na tabela, ao vivo, em < 60 s
- [ ] Nada sinalizado entra nos fatos usados pelos agentes; cada bloqueio mostra o motivo
- [ ] Testes cobrindo cada camada; revisão de segurança registrada

## Registro da revisão de segurança (ecc:security-reviewer, 10/12 ~03h20)
Sem achados críticos; segredos limpos. Corrigido (com testes de regressão em `tests/test_shield.py`):
- ALTO: nome de fonte digitado no feed não verifica mais alegações sobre a empresa (exige notícia buscada que cite a empresa); fontes confiáveis por correspondência exata.
- ALTO: injeção — normalização NFKC, bloqueio de caracteres invisíveis `Cf`/bloco TAG, "disregard everything above", "SYSTEM:".
- ALTO: enunciado do leitor validado (sem injeção, ≤300 chars, números só do documento).
- ALTO: nome da fonte triado pelo escudo e higienizado antes de qualquer prompt; `_fence` sem distinção de maiúsculas; atributos sem aspas.
- MÉDIO: texto externo escapado em toda a UI; URLs só http(s) e codificadas; feed com limite de 2000 chars, 6 itens por ação e 20 s entre envios.
- Medido nas 120 notícias reais: 115 passam; os 5 retidos foram revisados (incl. ajuste para não tratar 3 veículos noticiando o mesmo fato como "coordenado").
