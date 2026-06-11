# Pitch — Agente Financeiro BIA

## Roteiro de apresentação para avaliadores Bradesco × DIO
**Tempo sugerido: 5 minutos · Formato: slides ou terminal ao vivo**

---

## Abertura (30 segundos)

> "Bancos respondem. Consultores antecipam. Este projeto constrói um consultor."

O Bradesco atende milhões de clientes. A BIA já responde perguntas. A questão é: como evoluir de um sistema reativo para um agente que **antecipa necessidades, personaliza recomendações e age como um consultor financeiro real** — sem inventar informações?

---

## O Problema (1 minuto)

Três dores que qualquer cliente bancário conhece:

**1. Falta de clareza financeira**
O cliente sabe que tem dinheiro no banco. Não sabe se está no produto certo, se suas metas estão no prazo, nem onde está gastando demais.

**2. Barreira de acesso à assessoria**
Assessoria financeira personalizada existe — mas para clientes de alta renda. O cliente padrão recebe informação genérica.

**3. Alucinação de IAs financeiras**
Modelos de linguagem, sem controle, inventam taxas, produtos e dados do cliente. Em finanças, isso não é bug — é risco regulatório.

---

## A Solução (1 minuto 30 segundos)

Um agente financeiro com três camadas:

```
Classificador de intenção
        ↓
Contexto seletivo (estratégia MEMO)
        ↓
Gemini (temperature=0.3) + guardrail anti-alucinação
```

**O que o agente faz:**
- Identifica se o cliente quer falar de investimentos, gastos, metas ou educação financeira
- Injeta **apenas** os dados relevantes para aquela pergunta — perfil do cliente, taxas reais do BCB, produtos compatíveis com seu perfil de risco
- Valida a resposta antes de exibir: se detectar padrões suspeitos (garantia de retorno, certeza sobre futuro), aciona o fallback

**O que o agente nunca faz:**
- Inventar taxas ou saldos
- Recomendar produtos fora do perfil do cliente
- Prometer rentabilidade futura

---

## Demo ao Vivo (1 minuto)

```bash
python app.py --demo
```

Cenários demonstrados:

1. **Saudação com personalização:**
   > "Olá, Carlos! Posso ajudar com investimentos, gastos ou metas."

2. **Pergunta sobre investimento (com taxas reais do BCB):**
   > "Seu CDB 110% CDI está rendendo ~16.12% ao ano. Selic: 14.75%, CDI: 14.65%."

3. **Meta financeira com progresso real:**
   > "Sua entrada do apartamento está em 46.3% — R$ 37.050 de R$ 80.000."

4. **Fallback honesto (anti-alucinação):**
   > "Qual vai ser a Selic no próximo mês?"
   > Resposta: "Não tenho essa informação disponível."

---

## Arquitetura Técnica (30 segundos)

| Componente | Tecnologia | Decisão de design |
|---|---|---|
| Modelo de linguagem | Gemini 2.0 Flash | Rápido, custo baixo, multimodal |
| Dados do cliente | JSON + CSV | Auditável, sem banco de dados |
| Taxas de mercado | API do Banco Central do Brasil | Dados oficiais em tempo real |
| Anti-alucinação | Prompt engineering (MEMO) + guardrail regex | Dupla camada de proteção |
| Base de transações | HuggingFace + sintético (180 registros, 9 categorias) | Dataset realista, licença aberta |

**1.253 linhas de código Python.** Sem frameworks pesados. Sem banco de dados. Roda com `python app.py`.

---

## Diferenciais (30 segundos)

**1. Taxas ancoradas no BCB**
O agente não usa taxas "memorizadas" do treinamento. A cada execução, `data_prep.py` busca Selic, CDI e IPCA diretamente em `api.bcb.gov.br`. Os produtos financeiros refletem o mercado real do dia da geração.

**2. Estratégia MEMO de anti-alucinação**
Inspirada em pesquisa recente sobre arquiteturas de memória em LLMs: em vez de deixar o modelo "lembrar" dados, injetamos o dado correto no contexto e instruímos explicitamente o modelo a ignorar qualquer outra fonte.

**3. Personalização real por perfil de risco**
O catálogo de produtos é filtrado antes da injeção. Um cliente conservador nunca vê fundos de ações na resposta — não porque o modelo "aprendeu" isso, mas porque a arquitetura impede.

**4. Modo demo independente de API**
O agente funciona sem API key para apresentação. Toda a lógica de personalização, intenção e dados reais está ativa — apenas a chamada ao Gemini é simulada.

---

## Próximos Passos (opcional, se perguntado)

| Evolução | Esforço | Impacto |
|---|---|---|
| Interface web (Streamlit/Gradio) | Baixo | Alta visibilidade |
| RAG vetorial com embeddings PT-BR | Médio | Suporte a base de conhecimento maior |
| Múltiplos perfis de cliente | Médio | Testes mais realistas |
| Integração com API bancária real (Open Finance) | Alto | Caminho para produção |
| Avaliação automática (LLM-as-judge) | Médio | Maturidade de produto |

---

## Encerramento

> "Este projeto não é um chatbot financeiro. É uma demonstração de como GenAI pode ser aplicado com responsabilidade em domínios regulados: com dados reais, arquitetura anti-alucinação e personalização genuína."
>
> "O código está no GitHub, documentado, reproduzível, pronto para evoluir."

---

## Metadados do projeto

| Item | Valor |
|---|---|
| Bootcamp | Bradesco GenAI & Dados · DIO |
| Autor | Clenio Afonso — github.com/clenio77 |
| Modelo principal | Gemini 2.0 Flash |
| Linhas de código | 1.253 (app.py + data_prep.py) |
| Arquivos de dados | 6 (transações, perfil, produtos, taxas, histórico, few-shot) |
| Licença dos dados | MIT (HuggingFace) + domínio público (BCB) |
| Dependências | `google-genai`, `pandas`, `requests` |
| Comando de execução | `python app.py --demo` |
