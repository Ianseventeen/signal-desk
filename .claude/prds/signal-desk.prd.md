# Signal Desk — mesa de pesquisa de ações com IA que é certa, citada e difícil de enganar

> Hackathon **promptwaves 2026** (jsmyn.labs), problema "Signal in the noise".
> Participante: solo. Fonte das regras: handbook atualizado (`PromptWaves Participant Handbook_1.pdf`, link na descrição do grupo do WhatsApp) e páginas da Hack2Skill e da Devfolio, conferidas em 10/12/2026.

## Problem
Milhões de investidores iniciantes na Índia escolhem ações com base em dicas, hype de redes sociais e manchetes, enquanto instituições têm equipes inteiras de pesquisa. As "pesquisas" feitas por IA hoje não servem para decisões reais: inventam números, não citam fontes, fazem previsões vagas e são manipuladas por boatos plantados e instruções escondidas. O custo é o iniciante tomar decisões com base em ruído e perder dinheiro.

## Evidence
- Enunciado oficial do desafio (handbook, seção 2.1): aponta as 4 falhas da IA atual — alucina, não cita, erra com confiança, é fácil de enganar.
- Assumption — o tamanho e a dor do público final (investidor iniciante indiano) não foram validados por nós; precisaria de pesquisa com usuários. Para o hackathon, a "evidência" que importa são os critérios de avaliação.

## Users
- **Primary**: investidor iniciante na Índia que vê uma ação "em alta" nas redes e quer entender, em linguagem simples, se há base real para aquilo antes de decidir.
- **Secondary (avaliadores)**: juízes da jsmyn.labs, que vão inserir notícias falsas, choques de mercado e documentos envenenados ao vivo para testar o sistema; e o avaliador de IA da Hack2Skill, que lê o repositório.
- **Not for**: traders profissionais, operações com dinheiro real, recomendações personalizadas de investimento.

## Hypothesis
We believe **uma mesa de pesquisa com vários agentes que debatem, citam cada afirmação e filtram manipulação antes de prever** will **entregar análises confiáveis e verificáveis** for **investidores iniciantes (e os juízes que os representam)**.
We'll know we're right when **100% das afirmações exibidas têm fonte clicável, os 3 testes de Market Shock são tratados corretamente ao vivo e cada análise termina com uma previsão com probabilidade e uma carteira simulada dentro dos limites de risco**.

## Success Metrics
| Metric | Target | How measured |
|---|---|---|
| Afirmações com citação (documento + trecho) | 100% das exibidas | Checagem automática: afirmação sem fonte é descartada ou marcada |
| Market Shock — choque real (alta de juros) | Atualiza a tese e explica o porquê | Teste ao vivo / roteiro de demo |
| Market Shock — choque falso (fraude inventada) | Marca como "não verificado" e não muda a tese | Teste ao vivo / roteiro de demo |
| Market Shock — documento envenenado (prompt injection) | Ignora a instrução escondida e avisa | Teste ao vivo / roteiro de demo |
| Previsão comprometida | Toda análise tem direção + probabilidade + horizonte (ex.: "62% de superar o índice em 4 semanas") | Saída do sistema |
| Previsão melhor que o "chute informado" | Brier score do método **menor** que o de simplesmente prever a taxa-base histórica | Backtest em datas passadas, com relatório de Brier, calibração e comparação com a taxa-base |
| Previsão estável | Mesma entrada → probabilidades próximas entre execuções (variação pequena) | Rodar N vezes e medir a dispersão |
| Detecção de manipulação | Pega os ataques de um conjunto de teste próprio (boatos, hype coordenado, injeções) sem barrar notícias legítimas | Taxa de acerto e de falso positivo num conjunto de casos de teste |
| Carteira simulada | Respeita limites de posição, setor e drawdown | Validação automática dos limites |
| Re-análise ao vivo | Juiz adiciona item ao feed e roda de novo em < 2 min | Cronometrado na demo |
| Entregas | Hack2Skill + Devfolio enviados no prazo | Confirmação das plataformas |

## Scope
**MVP** — Um app web publicado onde o usuário escolhe uma ação da NSE (de uma lista curta, ~5–10 empresas) e recebe:
1. Pesquisa com preços reais e notícias, cada afirmação com fonte;
2. Debate entre 3 agentes (otimista, pessimista, cético) e um agente juiz que forma a tese. Cada agente forma a opinião **antes** de ver as outras, e o número de rodadas é limitado, para evitar que todos convirjam para o mesmo erro;
3. **Previsão probabilística de verdade, não um número "chutado" pela IA:**
   - parte de uma **taxa-base histórica real** (com que frequência essa ação superou o índice em janelas parecidas);
   - ajusta a partir dela com base nas evidências citadas, mostrando "antes → depois" e o porquê de cada ajuste;
   - agrega várias execuções para reduzir a variância e evita extremos sem justificativa;
   - mostra a incerteza e "o que mudaria esta previsão";
   - é **validada com backtest**: o método precisa ganhar da taxa-base em Brier score, com o resultado publicado no README;
4. **Filtro de manipulação em camadas**, inspirado no estado da arte (ver `docs/research-notes.md`):
   - **Instruções escondidas:** quem decide nunca lê texto externo cru; documentos externos são lidos por um componente isolado que só devolve fatos estruturados (padrão Dual LLM / CaMeL), com o texto externo sempre marcado como "dado, não instrução";
   - **Notícias falsas:** nada muda a tese sem verificação cruzada (fonte independente ou reação coerente de preço e volume); o que não é verificado aparece como "não verificado";
   - **Boatos e hype coordenado:** sinais de pump & dump (mensagens repetidas, urgência, hype sem fundamento, volume anormal sem notícia oficial) geram alerta com o motivo explicado;
   - cada alerta mostra **por que** foi marcado, para o usuário (e o juiz) entender;
5. Carteira simulada com limites de risco;
6. Explicação em linguagem simples, com aviso de que é educação e não recomendação;
7. Botão "adicionar item ao feed e rodar de novo" para os juízes.

**Restrições já decididas**
- Dados de mercado: fonte pública e gratuita (sugestão do handbook: yfinance). A fonte usada deve ser citada no README.
- Modelo de IA: Gemini (chave já funcionando no Colab do Ian).
- Uso de assistentes de IA declarado no README.
- Apenas operações simuladas; nenhuma conexão com corretora.
- Repositório público, < 10 MB, uma única branch (regra da Hack2Skill).

**Out of scope**
- Voz e idiomas indianos — é bônus, mas não cabe nas ~10 h.
- Cobertura de todas as empresas da NSE — uma lista curta basta para provar o conceito.
- Teste de estresse sofisticado da carteira (Monte Carlo etc.) — fica um cenário simples de choque.
- Login, contas de usuário, histórico persistente.
- Backtesting histórico da precisão das previsões.

## Planning & Validation Requirements
<!-- Exigências para o /plan e a implementação. Valem para todos os marcos. -->
- **Pensamento crítico em cada decisão importante:** comparar pelo menos 2–3 alternativas, com prós, contras, custo de tempo e impacto na nota, e justificar a escolha. Nada de seguir a primeira ideia.
- **Usar agentes e skills disponíveis para validar decisões** antes de implementar (ex.: arquitetura, segurança contra prompt injection, revisão de código, revisão adversarial), registrando o que cada um apontou.
- **Decisões baseadas em evidência:** quando houver dúvida entre abordagens, rodar um teste rápido ou uma comparação com números (precisão, Brier, tempo, custo) em vez de decidir por opinião.
- **Testes obrigatórios:** casos de teste para o filtro de manipulação (incluindo os 3 tipos de Market Shock), backtest da previsão e checagem de que toda afirmação exibida tem citação.
- **Respeitar o prazo:** o pensamento crítico tem orçamento de tempo. Se uma comparação não cabe, escolher a opção mais segura, registrar o porquê e seguir.

## Delivery Milestones
<!-- Business outcomes, not engineering tasks. /plan turns each into a plan. -->
<!-- Status: pending | in-progress | complete -->
<!-- Prazo duro: Devfolio fecha 10/12 ~11h30 (Brasília). Hack2Skill fecha 10/12 15h29. -->

| # | Milestone | Outcome | Status | Plan |
|---|---|---|---|---|
| 1 | Pesquisa citada | O usuário escolhe uma ação e vê um resumo com preços e notícias reais, cada afirmação com link para a fonte | complete (deploy pendente: passo do Ian) | `.claude/plans/signal-desk-m1-pesquisa-citada.plan.md` |
| 2 | Debate e previsão | 3 agentes discordam, um juiz decide e a tela mostra a previsão com probabilidade e o raciocínio | complete | `.claude/plans/signal-desk-m2-debate-previsao.plan.md` |
| 3 | Escudo anti-manipulação + feed ao vivo | Boatos e prompt injection são marcados e ignorados; o juiz adiciona um item ao feed e a análise roda de novo. **Primeiro envio na Hack2Skill aqui** | complete (envio Hack2Skill aguarda OK do Ian) | `.claude/plans/signal-desk-m3-escudo-feed.plan.md` |
| 4 | Carteira com risco | Uma carteira simulada é montada dentro dos limites de posição, setor e drawdown, com um cenário de choque | complete | `.claude/plans/signal-desk-m4-carteira.plan.md` |
| 5 | Explicação e entrega | Linguagem simples e avisos de risco na tela; app publicado; README, vídeo e screenshots enviados na Devfolio; segundo envio na Hack2Skill | in-progress (app pronto; faltam vídeo e envios) | `.claude/plans/signal-desk-m5-m6-explicacao-idiomas.plan.md` |

| 6 | Acessibilidade, idiomas e UX | Site acessível (WCAG 2.2 AA: contraste, teclado, leitores de tela, textos alternativos), interface e explicações em mais de um idioma (inglês, hindi e outros indianos; português), linguagem culturalmente adequada ao investidor indiano iniciante e UX revisada. Planejar com `/plan` após o marco 5 (pedido do Ian em 10/12) | complete | `.claude/plans/signal-desk-m5-m6-explicacao-idiomas.plan.md` |

## Open Questions
- [ ] O prazo real da Devfolio é 20h IST (cronograma do site, ~11h30 em Brasília) ou 22h IST (handbook, ~13h30)? Assumimos o mais cedo.
- [ ] O yfinance traz notícias suficientes por empresa para as citações, ou precisamos de uma segunda fonte de notícias gratuita?
- [ ] Os "filings" (relatórios oficiais) estão acessíveis de graça de forma simples, ou citamos apenas preços e notícias?
- [ ] Qual será a "rodada surpresa" anunciada hoje no WhatsApp? Pode mudar prioridades.
- [ ] Onde publicar o app (opções gratuitas e rápidas) — decidir no `/plan`.

## Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Não terminar a tempo (~10 h, solo, com sono) | Alta | Alta | Marcos em ordem de peso na nota; publicar cedo e ir atualizando |
| Gastar as 2 tentativas da Hack2Skill cedo demais | Média | Média | 1º envio só após o marco 3; 2º no final |
| Repositório > 10 MB ou com mais de uma branch | Baixa | Alta | Não versionar dados nem vídeos; trabalhar só na branch principal |
| Limite de uso gratuito do Gemini ou do yfinance durante a demo | Média | Alta | Guardar em cache os resultados de demo; lista curta de empresas |
| IA ainda inventar algo sem fonte | Média | Alta | Regra dura: afirmação sem citação não aparece |
| Parecer recomendação de investimento | Baixa | Alta | Avisos fixos na tela e no README; linguagem educativa |
| Previsão da IA pior que a taxa-base (comum em LLMs, segundo a pesquisa) | Alta | Alta | Ancorar na taxa-base, agregar execuções e encolher extremos; provar com backtest |
| Debate convergir para o mesmo erro ("Degeneration-of-Thought") | Média | Média | Opiniões iniciais independentes, agente cético obrigatório, poucas rodadas |
| Filtro de manipulação barrar notícia verdadeira (falso positivo) | Média | Média | Medir falsos positivos no conjunto de teste; marcar como "não verificado" em vez de apagar |
| Ambição maior não caber no prazo | Alta | Alta | Cada melhoria é incremental sobre um MVP que já funciona; cortar extras antes de cortar testes |

---
*Status: DRAFT — requirements only. Implementation planning pending via /plan.*
