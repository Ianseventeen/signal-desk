# Pesquisa de referência — filtro de manipulação e previsão probabilística

> Insumo para o `/plan` (o "como"). O PRD define o "o quê" e o nível de exigência.
> Pesquisa feita em 10/12/2026. Muitas fontes são preprints do arXiv: são pistas fortes, não verdades absolutas.

---

## 1. Filtro de manipulação

O desafio testa 3 ataques diferentes, e cada um pede uma defesa diferente:

| Ataque (Market Shock) | Tipo | Melhor defesa encontrada |
|---|---|---|
| Documento envenenado (instrução escondida) | Prompt injection indireta | Separação de privilégios (padrão Dual LLM / CaMeL) + spotlighting |
| Choque falso (fraude inventada) | Desinformação | Verificação cruzada com fonte independente antes de mudar a tese |
| Boatos e hype coordenado | Manipulação social (pump & dump) | Detecção de coordenação + checagem contra preço/volume |

### 1.1 Prompt injection — padrão Dual LLM / CaMeL (estado da arte)
- **Ideia:** dividir o sistema em um modelo **privilegiado**, que planeja e decide e **nunca lê texto não confiável cru**, e um modelo **em quarentena**, que lê os documentos e só devolve dados estruturados (ex.: `{sentimento, fatos[], fonte}`).
- **Por que funciona:** quem decide segue só o plano definido pela consulta confiável. Um texto injetado não consegue mudar o que o programa faz.
- **Resultado:** no benchmark AgentDojo, superou filtragem de ferramentas, spotlighting e "sandwich" em segurança, com custo moderado de utilidade.
- **Limite conhecido:** não elimina 100% do risco. A versão "tipada" (restringir os tipos de dado que voltam da quarentena) é um refinamento.
- Fontes: [CaMeL (arXiv 2503.18813)](https://arxiv.org/abs/2503.18813) · [Simon Willison sobre CaMeL](https://simonwillison.net/2025/Apr/11/camel/) · [CaMeL em sistemas multiagente (arXiv 2610.05640)](https://arxiv.org/pdf/2610.05640) · [Separação de privilégios por tipos de dado (arXiv 2509.25926)](https://arxiv.org/html/2509.25926v1)

### 1.2 Spotlighting e sandwich (camada barata e complementar)
- **Spotlighting:** marcar ou codificar todo texto externo (ex.: delimitadores fixos e um aviso de "isto é dado, não instrução") para o modelo saber a origem.
- **Sandwich:** repetir a tarefa confiável depois do conteúdo externo.
- Mais fracos que o Dual LLM sozinhos, mas baratos como segunda camada.

### 1.3 Desinformação financeira e boatos
- **Verificar antes de agir:** uma notícia nova que mudaria a tese só é aceita se for confirmada por fonte independente ou se o preço e o volume reagirem de forma coerente. Senão, fica marcada como "não verificada".
- **Sinais de pump & dump:** muitas postagens parecidas em pouco tempo, contas novas, linguagem de urgência ("vai explodir", "compre agora"), descolamento entre hype e fundamentos, picos de volume sem notícia oficial. Um estudo cruzando fóruns com preço e volume chegou a 85% de acurácia (F1 62%).
- **LLMs especializados existem** (FMDLlama, fine-tune do Llama 3.1-8B para desinformação financeira), mas o desempenho varia muito com o modelo e o prompt, e falsos positivos são comuns. Por isso, usar regras explícitas e mostrar o motivo do alerta.
- Fontes: [Pump & dump em fóruns (arXiv 2301.11403)](https://arxiv.org/abs/2301.11403) · [FMDLlama (arXiv 2409.16452)](https://arxiv.org/html/2409.16452v2) · [AIMM, manipulação via redes sociais (arXiv 2512.16103)](https://arxiv.org/html/2512.16103v1) · [PumpSense (arXiv 2605.09431)](https://arxiv.org/pdf/2605.09431) · [Manipulação de sentimento por agentes (arXiv 2502.16343)](https://arxiv.org/html/2502.16343v1)

---

## 2. Previsão probabilística

### 2.1 O que a pesquisa mostra
- **A taxa-base é um adversário difícil.** Em um estudo com mercados de previsão, só um modelo teve Brier Skill Score positivo: a maioria dos LLMs ficou **pior do que simplesmente prever a taxa-base**. Portanto, toda previsão deve partir de uma taxa-base histórica real.
- **LLMs tendem a extremos** (0% ou 100%). A **calibração pós-processamento (Platt scaling)** corrigiu um caso de Brier 0,223 para 0,148.
- **Alta variância entre execuções:** rodar várias vezes e agregar (média ou mediana) reduz o ruído.
- **Agregar modelos mais fracos** pode melhorar Brier e ECE, mas ECE menor não garante Brier menor.
- **Atualização bayesiana sequencial:** começar da taxa-base e ajustar a cada evidência, mostrando o "antes" e o "depois".
- **Avaliar direito:** reportar Brier, calibração (ECE ou curva de confiabilidade) e log score, sempre comparando com a taxa-base. Cuidado com vazamento de dados em backtests (o modelo pode "lembrar" o futuro).
- Fontes: [Brier em mercados de previsão (arXiv 2609.32885)](https://arxiv.org/pdf/2609.32885) · [Armadilhas na avaliação de forecasters (arXiv 2506.00723)](https://arxiv.org/pdf/2506.00723) · [KalshiBench, calibração epistêmica (arXiv 2512.16030)](https://arxiv.org/html/2512.16030v1) · [Atualização bayesiana de crenças (arXiv 2604.18576)](https://arxiv.org/html/2604.18576) · [Agregar LLMs mais fracos (arXiv 2609.33257)](https://arxiv.org/pdf/2609.33257) · [Regras de pontuação próprias (arXiv 2608.28482)](https://arxiv.org/pdf/2608.28482) · [Vazamento em holdouts temporais (arXiv 2611.37981)](https://arxiv.org/pdf/2611.37981)

### 2.2 Debate multiagente
- **TradingAgents** simula uma gestora (analistas fundamentalista, de sentimento e técnico, pesquisadores bull e bear, trader, gestor de risco). Os autores relatam melhores retorno, Sharpe e drawdown, mas medem retorno, não acurácia de previsão.
- **FinDebate:** debate com recuperação de documentos e um protocolo de "debate seguro".
- **Risco conhecido: "Degeneration-of-Thought".** Os agentes convergem para a mesma resposta errada por pressão social. O debate melhora em 2 a 4 rodadas e depois piora. Mitigações: limitar as rodadas, fazer cada agente escrever a opinião inicial **antes** de ver as outras e incluir um agente cético obrigatório.
- Fontes: [TradingAgents (arXiv 2412.20138)](https://arxiv.org/abs/2412.20138) · [FinDebate (arXiv 2509.17395)](https://arxiv.org/pdf/2509.17395) · [Agentes LLM para previsão, survey (arXiv 2608.23058)](https://arxiv.org/pdf/2608.23058) · [Survey de LLMs em finanças (arXiv 2406.11903)](https://arxiv.org/pdf/2406.11903)

### 2.3 Como transformar isso em "o mais certo possível" com o tempo que temos
1. **Taxa-base primeiro:** com o histórico do yfinance, calcular com que frequência aquela ação superou o NIFTY 50 em janelas de 4 semanas.
2. **Ajuste por evidência:** cada agente propõe quanto e por que mover a probabilidade, sempre com citação.
3. **Várias rodadas agregadas** (ex.: 3 a 5 execuções; usar a mediana).
4. **Encolhimento para a taxa-base** (evita extremos sem precisar de dados de treino para Platt scaling).
5. **Mostrar:** taxa-base → probabilidade final, intervalo de incerteza e "o que mudaria a minha opinião".
6. **Backtest rápido:** rodar o método em datas passadas e medir o Brier contra a taxa-base. É a prova de que a previsão vale alguma coisa.
