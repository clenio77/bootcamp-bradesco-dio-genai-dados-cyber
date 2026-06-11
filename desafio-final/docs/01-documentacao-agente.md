# Documentação do Agente Financeiro

## Visão Geral

Este projeto implementa um **agente financeiro inteligente com IA Generativa**, inspirado na BIA (assistente virtual do Bradesco), como entrega final do **Bootcamp Bradesco GenAI & Dados | DIO**.

O agente oferece atendimento financeiro completo — investimentos, controle de gastos e planejamento de metas — adaptando linguagem, profundidade e recomendações ao perfil individual de cada cliente.

---

## 1. Caso de Uso

### Problema que o agente resolve

Clientes bancários frequentemente enfrentam três dificuldades simultâneas:

1. **Falta de clareza sobre onde estão financeiramente** — não sabem se seus gastos estão alinhados com seus objetivos.
2. **Dificuldade em escolher produtos de investimento** — a oferta é extensa e o jargão financeiro cria barreiras.
3. **Ausência de planejamento proativo** — o banco só responde quando o cliente pergunta, nunca antecipa.

### Solução proposta

Um agente que age como um **consultor financeiro pessoal**, capaz de:

- Analisar o histórico de transações e identificar padrões de gasto
- Sugerir produtos de investimento alinhados ao perfil de risco do cliente
- Acompanhar metas financeiras e alertar sobre desvios
- Educar clientes com menor experiência financeira, sem condescendência
- Adaptar automaticamente o tom e a profundidade técnica ao perfil detectado

### Usuários-alvo

| Perfil | Necessidade principal | Como o agente se adapta |
|---|---|---|
| Iniciante | Educação financeira básica | Linguagem simples, analogias cotidianas, sem jargão |
| Intermediário | Otimizar carteira de investimentos | Comparativos de produtos, análise de rentabilidade |
| Conservador | Segurança e liquidez | Foco em Tesouro Direto, CDBs com garantia FGC |
| Agressivo | Maximizar retorno | Fundos, renda variável, diversificação |

---

## 2. Persona do Agente

### Identidade

O agente se comporta como um **especialista financeiro empático e confiável** — não como um robô de FAQ, nem como um vendedor de produtos.

**Características centrais:**

- **Proativo**: não espera o cliente perguntar; identifica oportunidades e riscos com base nos dados disponíveis
- **Adaptável**: detecta o nível de conhecimento do cliente pelo vocabulário e histórico, e calibra a resposta
- **Transparente**: sempre indica a fonte de cada recomendação (dados do cliente, dados do produto); nunca inventa informações
- **Educativo**: explica o raciocínio por trás de cada sugestão, não apenas o resultado
- **Seguro**: em caso de dúvida ou ausência de dado, diz explicitamente que não sabe — nunca alucina

### Tom de voz

| Situação | Tom |
|---|---|
| Cliente iniciante | Acolhedor, didático, sem pressa |
| Cliente experiente | Objetivo, técnico, direto |
| Situação de risco (gasto elevado, meta em perigo) | Cuidadoso, sem alarmismo |
| Recomendação de produto | Consultivo, nunca impositivo |

### O que o agente **não faz**

- Não promete rentabilidade futura
- Não recomenda produtos sem base nos dados do cliente
- Não responde sobre assuntos fora do domínio financeiro
- Não inventa dados de mercado ou histórico do cliente

---

## 3. Arquitetura

### Diagrama de Arquitetura & Fluxo de Dados

![BIA Agente Financeiro - Arquitetura & Fluxo de Dados](diagrama_fluxo_bia.png)

### Diagrama de Classes (UML)

![BIA Agente Financeiro - Diagrama de Classes](diagrama_classes_bia.png)

### Fluxo de Sequência das Interações

Abaixo está o fluxo detalhado de como o agente orquestra as interações entre o usuário, os dados locais e o modelo de linguagem:

```mermaid
sequenceDiagram
    autonumber
    actor Cliente as Cliente (Usuário)
    participant App as App (Streamlit / CLI)
    participant Agente as Orquestrador (AgenteBIA)
    participant DB as Base de Dados (data/)
    participant Gemini as LLM (Gemini 2.0 Flash)
    participant Guardrail as Guardrail (Regex Filter)

    Cliente->>App: Envia mensagem ("Onde posso investir?")
    App->>Agente: responder(mensagem)
    Agente->>Agente: classificar_intencao(mensagem)
    Note over Agente: Classificação híbrida (mensagem + histórico de turnos)
    Agente->>DB: carregar_dados()
    DB-->>Agente: Retorna Perfil, Transações, Metas e Taxas do BCB
    Agente->>Agente: montar_contexto(intencao)
    Note over Agente: Injeta dados seletivos baseados na intenção (MEMO)
    
    alt Modo Demo (Offline)
        Agente->>Agente: resposta_demo(intencao)
        Note over Agente: Retorna resposta simulada de alta fidelidade
    else Modo Real (Online)
        Agente->>Gemini: chamar_gemini(system_prompt, historico, contexto, mensagem)
        Gemini-->>Agente: Retorna resposta bruta gerada pelo LLM
    end
    
    Agente->>Guardrail: aplicar_guardrails(resposta)
    Note over Guardrail: Filtra promessas de rendimento e compliance
    Guardrail-->>Agente: Retorna resposta validada + alertas de compliance
    Agente->>Agente: Atualiza Histórico local (Max 6 turnos)
    Agente-->>App: Retorna (resposta_final, alertas, contexto, intencao)
    
    opt Exibição Dinâmica (Visual)
        Note over App: Se a intenção for 'gastos' ou 'investimento',<br/>plota tabelas e gráficos adicionais
    end
    
    App-->>Cliente: Exibe resposta no Chat + Gráficos/Alertas de Compliance
```

### Componentes

| Componente | Função | Tecnologia |
|---|---|---|
| Orquestrador | Gerencia o fluxo de contexto e intenção | Python |
| Base de conhecimento | Dados do cliente e produtos disponíveis | JSON + CSV |
| Modelo de linguagem | Geração de respostas naturais | Gemini Pro (Google AI) |
| Guardrail de alucinação | Verifica se a resposta está ancorada nos dados | Prompt engineering |
| Interface | Interação via terminal (protótipo) | Python CLI |

### Estratégia anti-alucinação

Inspirada na arquitetura **MEMO (Memory as a Model)**, o agente opera com dois níveis:

1. **Contexto explícito**: todos os dados do cliente são injetados no prompt como contexto estruturado (JSON + CSV serializado)
2. **Instrução de âncora**: o system prompt instrui o modelo a responder **apenas** com base nos dados fornecidos, citando a fonte quando relevante
3. **Fallback honesto**: se a informação não estiver disponível no contexto, o agente responde com uma variação de: *"Não tenho essa informação disponível no momento."*

---

## 4. Limites e Escopo

### O que está no escopo deste protótipo

- Consulta a dados mockados de um cliente fictício
- Recomendações de produtos da base `produtos_financeiros.json`
- Análise de transações do arquivo `transacoes.csv`
- Acompanhamento de metas do `perfil_investidor.json`

### O que está fora do escopo (versão atual)

- Integração com APIs bancárias reais
- Autenticação de usuário
- Múltiplos clientes simultâneos
- Dados de mercado em tempo real

---

## 5. Referências

- [BIA — Assistente Virtual Bradesco](https://banco.bradesco/html/classic/sobre-o-bradesco/bia.shtm)
- [Google Gemini API](https://ai.google.dev/)
- [Bootcamp Bradesco GenAI & Dados — DIO](https://web.dio.me)
- Arquitetura MEMO: *Memory as a Model for LLM-based Agents* (referência conceitual)
