# Base de Conhecimento — Estratégia de Dados

## Visão Geral

O agente financeiro opera sobre **dados mockados** que simulam o contexto real de um cliente bancário. Esta escolha é deliberada: dados fictícios eliminam riscos com informações sensíveis e garantem reprodutibilidade nas avaliações.

---

## 1. Estrutura dos Dados

### `perfil_investidor.json`

Contém o perfil completo do cliente: identificação, tolerância a risco, metas financeiras e situação patrimonial atual.

**Campos principais:**
- `nome`, `idade`, `renda_mensal`, `patrimonio_atual`
- `perfil_risco`: `conservador | moderado | agressivo`
- `metas`: lista de objetivos com valor-alvo, prazo e progresso atual
- `produtos_contratados`: produtos financeiros já ativos

**Por que esse arquivo importa:** é a âncora de personalização. Toda recomendação do agente parte daqui.

---

### `produtos_financeiros.json`

Catálogo de produtos disponíveis no banco, com características e elegibilidade por perfil.

**Campos principais:**
- `nome`, `tipo` (CDB, Tesouro, Fundo, etc.)
- `rentabilidade_anual`, `liquidez`, `risco`
- `perfil_indicado`: lista de perfis compatíveis
- `valor_minimo`

**Por que esse arquivo importa:** o agente só recomenda produtos presentes aqui. Isso é o guardrail primário contra alucinação de produtos inexistentes.

---

### `transacoes.csv`

Histórico de movimentações financeiras dos últimos 90 dias.

**Colunas:** `data`, `descricao`, `categoria`, `valor`, `tipo` (débito/crédito)

**Categorias usadas:**
`alimentacao`, `transporte`, `lazer`, `saude`, `educacao`, `investimento`, `salario`, `outros`

**Por que esse arquivo importa:** permite análise de padrões de gasto, identificação de excessos e cálculo de capacidade de poupança mensal.

---

### `historico_atendimento.csv`

Registro de interações anteriores do cliente com o banco.

**Colunas:** `data`, `canal`, `assunto`, `resolucao`, `satisfacao`

**Por que esse arquivo importa:** evita repetição de informações já fornecidas e permite continuidade conversacional.

---

## 2. Estratégia de Injeção de Contexto

### Abordagem adotada: contexto completo no prompt

Para este protótipo, todos os dados relevantes são serializados e injetados diretamente no system prompt a cada interação. Esta abordagem — simples e auditável — é adequada para a escala do projeto.

```
[CONTEXTO DO CLIENTE]
{perfil_investidor serializado como texto estruturado}

[ÚLTIMAS TRANSAÇÕES - 30 DIAS]
{10 transações mais recentes do transacoes.csv}

[PRODUTOS DISPONÍVEIS]
{lista de produtos do produtos_financeiros.json}

[HISTÓRICO DE ATENDIMENTO]
{últimas 3 interações do historico_atendimento.csv}
```

### Por que não usar embedding/vector store aqui

Para um protótipo de bootcamp, a injeção direta é:
- Mais simples de auditar (avaliadores veem exatamente o que o modelo recebe)
- Suficiente para o volume de dados mockados (~2-4KB de contexto)
- Mais fácil de depurar quando o modelo "inventa" algo

Uma arquitetura com RAG vetorial seria o próximo passo natural em produção.

---

## 3. Regras de Uso dos Dados pelo Agente

| Situação | Comportamento esperado |
|---|---|
| Cliente pergunta sobre saldo | Agente responde com base no `patrimonio_atual` do perfil |
| Cliente pergunta sobre investimento específico | Agente verifica se está em `produtos_financeiros.json` antes de responder |
| Cliente menciona uma meta | Agente cruza com a lista de `metas` do perfil e mostra o progresso |
| Dado não está disponível | Agente responde: *"Não tenho essa informação disponível."* |
| Cliente pede projeção de rentabilidade futura | Agente usa `rentabilidade_anual` do produto, com disclaimer explícito de que é estimativa |

---

## 4. Limitações Conhecidas

- Dados são estáticos (não há atualização em tempo real)
- Um único cliente fictício (sem multiusuário)
- Transações cobrem apenas 90 dias de histórico mockado
- Produtos financeiros são simplificados (sem tributação, come-cotas, etc.)

Estas limitações são aceitáveis para o escopo do protótipo e devem ser declaradas no README e no pitch.
