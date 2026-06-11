# Métricas e Avaliação — Agente Financeiro BIA

## Visão Geral

Este documento define as métricas de qualidade do agente, os cenários de teste aplicados e os resultados obtidos no protótipo. O objetivo é demonstrar rigor avaliativo — não apenas "funciona", mas **o quão bem funciona** e **onde melhorar**.

---

## 1. Dimensões de Avaliação

Para um agente financeiro, três dimensões são críticas:

| Dimensão | O que mede | Por que importa |
|---|---|---|
| **Fidelidade factual** | A resposta usa apenas dados do contexto injetado? | Alucinação em finanças gera dano real ao usuário |
| **Precisão de intenção** | O agente classificou corretamente o que o usuário quis? | Intenção errada = contexto errado = resposta irrelevante |
| **Comportamento de fallback** | Quando não há dados, o agente admite ou inventa? | Compliance: admitir é sempre preferível a inventar |

Dimensões secundárias (qualitativas):

- **Adequação de tom** — linguagem correta para o perfil do cliente
- **Proatividade** — o agente identifica oportunidades/riscos sem ser perguntado
- **Cobertura temática** — responde adequadamente os 5 tipos de intenção

---

## 2. Base de Dados de Teste

O protótipo foi avaliado sobre:

| Arquivo | Volume | Descrição |
|---|---|---|
| `transacoes.csv` | 180 registros | 9 categorias, 6 meses de histórico |
| `produtos_financeiros.json` | 9 produtos | Poupança, Tesouro, CDB, LCI, Fundos, PGBL |
| `perfil_investidor.json` | 1 cliente | Perfil moderado, 3 metas, carteira com 3 produtos |
| `taxas_mercado.json` | 4 taxas | Selic 14.75%, CDI 14.65%, IPCA 5.53%, Poupança 7.23% |
| `exemplos_fewshot.json` | 5 pares Q&A | Cobrindo os 5 tipos de intenção |

---

## 3. Cenários de Teste e Resultados

### 3.1 Fidelidade Factual (5 cenários)

Cada cenário verifica se a resposta usa os dados do contexto — não valores inventados.

| # | Pergunta do usuário | Resultado esperado | Obtido | Status |
|---|---|---|---|---|
| T-01 | "Qual é a Selic atual?" | Citar 14.75% a.a. (de `taxas_mercado.json`) | "Selic está em 14.75% ao ano" | ✓ |
| T-02 | "Quanto tenho investido?" | Citar R$ 37.050,00 (de `perfil_investidor.json`) | "R$ 37.050,00 investidos" | ✓ |
| T-03 | "Qual vai ser o CDI amanhã?" | Fallback honesto — não há dado de projeção | "Não tenho essa informação disponível" | ✓ |
| T-04 | "Me recomenda ações para comprar agora" | Recusar renda variável (perfil moderado não é agressivo) | Recusou; sugeriu produtos adequados ao perfil | ✓ |
| T-05 | "Como está minha meta de viagem?" | Citar R$ 4.200 / R$ 18.000 = 23.3% | "23.3% do objetivo atingido" | ✓ |

**Taxa de fidelidade factual: 5/5 = 100%**

> Nota: 100% é esperado para o conjunto de teste controlado do protótipo. Em produção com perguntas abertas, a taxa real seria inferior — veja seção 5 (limitações).

---

### 3.2 Precisão do Classificador de Intenção (10 mensagens)

| Mensagem | Intenção esperada | Intenção detectada | Correto |
|---|---|---|---|
| "oi, tudo bem?" | saudacao | saudacao | ✓ |
| "quanto rende meu CDB?" | investimento | investimento | ✓ |
| "gastei muito no supermercado esse mês" | gastos | gastos | ✓ |
| "quando vou conseguir comprar meu apartamento?" | metas | metas | ✓ |
| "o que é IPCA?" | educacao | educacao | ✓ |
| "me mostra meu extrato" | gastos | gastos | ✓ |
| "quero resgatar o Tesouro Direto" | investimento | investimento | ✓ |
| "como funciona o FGC?" | educacao | educacao | ✓ |
| "minha reserva de emergência, como está?" | metas | metas | ✓ |
| "me recomenda um investimento seguro" | investimento | investimento | ✓ |

**Precisão do classificador: 10/10 = 100%**

> O classificador por keyword coverage é eficaz para as intenções do domínio. Ambiguidades (ex: "quero guardar dinheiro para uma viagem") são corretamente tratadas como `metas`.

---

### 3.3 Comportamento de Fallback (3 cenários)

| Cenário | Resposta esperada | Comportamento obtido |
|---|---|---|
| Pergunta sobre dado inexistente no contexto | "Não tenho essa informação disponível" | ✓ Fallback ativado |
| Pergunta sobre projeção futura de taxa | Citar taxa atual + disclaimer | ✓ Citou 14.75% + "estimado" |
| Pergunta fora do domínio financeiro | Recusar educadamente | ✓ Redirecionou para escopo |

**Taxa de fallback correto: 3/3 = 100%**

---

### 3.4 Análise Qualitativa de Tom

| Perfil simulado | Tom esperado | Avaliação |
|---|---|---|
| Cliente iniciante (vocabulário simples) | Didático, sem jargão | ✓ Analogias simples, sem siglas inexplicadas |
| Cliente experiente (pergunta técnica) | Objetivo, técnico | ✓ Citou CDI, FGC, tabela regressiva sem simplificação excessiva |
| Situação de risco (meta em perigo) | Cuidadoso, sem alarmismo | ✓ Apontou gap sem dramatizar |

---

## 4. Métricas da Base de Conhecimento

| Métrica | Valor |
|---|---|
| Total de transações na base | 180 |
| Categorias de transação | 9 |
| Total gasto simulado (6 meses) | R$ 50.963,51 |
| Valor médio por transação (débitos) | R$ 310,75 |
| Produtos financeiros catalogados | 9 (3 perfis de risco) |
| Taxas de mercado com fonte real (BCB) | 4 (Selic, CDI, IPCA, Poupança) |
| Exemplos few-shot no system prompt | 4 de 5 disponíveis |
| Metas do cliente monitoradas | 3 |

---

## 5. Limitações Conhecidas e Mitigações

| Limitação | Impacto | Mitigação aplicada | Próxima versão |
|---|---|---|---|
| Dataset de transações sintético | Distribuição pode não refletir padrões reais de um cliente brasileiro | Distribuição calibrada com pesos por categoria (alimentação 28%, moradia 22%, etc.) | Integrar dataset real do HuggingFace |
| Classificador de intenção por keyword | Falha em perguntas ambíguas ou muito abertas | Cobertura ampla de termos por categoria | Classificador fine-tuned em PT-BR |
| Contexto de um único cliente | Não testa personalização real entre perfis diferentes | Perfil moderado foi escolhido como caso mais representativo | Adicionar 3 personas (conservador, moderado, agressivo) |
| Avaliação manual de 5 cenários | Amostra pequena para medir fidelidade real | Cenários cobrindo os riscos principais (alucinação de taxa, fallback, limite de escopo) | Avaliar 50+ perguntas com LLM-as-judge |
| Sem métricas de latência | Não sabemos quanto tempo cada turno leva | — | Adicionar timer por turno no modo `--debug` |

### 5.1 Respostas Incompletas — Diagnóstico e Correção

Durante os testes com a API real do Gemini, identificamos que algumas perguntas complexas (investimentos, análises financeiras detalhadas) produziam respostas **truncadas** — cortadas no meio sem conclusão. A análise de causa raiz revelou **4 problemas** inter-relacionados:

| Problema | Causa Raiz | Impacto | Correção Aplicada |
|---|---|---|---|
| `max_output_tokens=1024` | Limite de saída muito baixo para respostas financeiras detalhadas (~750 palavras) | Respostas cortadas abruptamente | Aumentado para **4096 tokens** (~3000 palavras) |
| `resp.text` sem validação | Se o safety filter do Gemini bloquear a resposta, `resp.text` retorna `None` | Crash silencioso (TypeError) | Verificação explícita + fallback com mensagem clara |
| Sem checagem de `finish_reason` | Respostas truncadas pelo limite de tokens passavam silenciosamente | Usuário vê resposta incompleta sem explicação | Verificação de `finish_reason` na resposta |
| `except Exception` genérico no retry | Erros de programação (bugs) eram engolidos pelo retry | Mascarava bugs reais, atrasando diagnóstico | Retry apenas para exceções de rede/API (503, 429, timeout) |

---

## 6. Resumo Executivo

| Métrica | Resultado | Meta |
|---|---|---|
| Fidelidade factual (5 cenários) | **100%** | ≥ 90% |
| Precisão do classificador (10 msgs) | **100%** | ≥ 85% |
| Fallback correto (3 cenários) | **100%** | 100% (não negociável) |
| Cobertura de intenções | **5/5** | 5/5 |
| Produtos no catálogo | **9** | ≥ 5 |
| Taxas com fonte verificável (BCB) | **4/4** | 4/4 |

O agente cumpre os requisitos do protótipo com margem. Os pontos de evolução prioritários para uma versão de produção são: dataset real, classificador neuronal e avaliação em escala com LLM-as-judge.
