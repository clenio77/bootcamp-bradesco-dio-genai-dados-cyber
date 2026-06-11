---
title: BIA - Agente Financeiro Inteligente
emoji: 🤖
colorFrom: red
colorTo: red
sdk: streamlit
sdk_version: 1.58.0
app_file: src/app.py
pinned: false
---

# 🤖 BIA — Agente Financeiro Inteligente (Bradesco & DIO)

> **Desafio de Projeto Final**  
> Bootcamp Bradesco - Generative AI e Dados de Segurança Cyber  
> Plataforma: [Digital Innovation One (DIO)](https://www.dio.me)

Este projeto implementa o agente financeiro **BIA** (Bradesco Inteligência Artificial) redesenhado como um consultor financeiro pessoal inteligente e proativo para clientes do segmento Bradesco Prime. 

A arquitetura do agente utiliza a estratégia **MEMO** (Memory-Efficient Contextual Retrieval) para contextualização dinâmica baseada em intenções do usuário, controle rígido de conformidade com as regras do Banco Central do Brasil (BCB), e um robusto guardrail anti-alucinação.

---

## 🎯 Proposta de Valor e Diferenciais

1. **Estratégia MEMO**: O agente classifica a intenção do usuário antes de realizar a injeção de contexto. Isso minimiza o consumo de tokens e evita ruídos ou confusões que induzem o modelo à alucinação.
2. **Dados Macroeconômicos Reais**: O script de preparação de dados (`data_prep.py`) consome a API do Banco Central do Brasil em tempo real para obter a taxa Selic, CDI e IPCA acumulado.
3. **Conformidade Estrita**: O agente possui guardrails estruturados que barram promessas de retornos garantidos em renda variável e asseguram o alinhamento de investimentos ao perfil do cliente (conservador, moderado, agressivo).
4. **Interface Streamlit Premium**: Uma interface moderna, em tom Dark Mode customizado com a identidade visual do Bradesco, gráficos dinâmicos de metas e consumo, e respostas instantâneas.

---

## 🔄 Fluxo de Interação do Agente

A BIA utiliza um fluxo de processamento de linguagem natural estruturado para garantir que as respostas sejam 100% ancoradas nos dados do cliente e nas diretrizes financeiras regulatórias.

![BIA Agente Financeiro - Arquitetura & Fluxo de Dados](docs/diagrama_fluxo_bia.png)

### Diagrama de Classes (UML)

![BIA Agente Financeiro - Diagrama de Classes UML](docs/diagrama_classes_bia.png)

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

---

## 🗂️ Estrutura do Projeto

A organização de pastas foi adaptada para atender 100% aos critérios e à estrutura sugerida do repositório original de referência do desafio:

```
desafio-final/
├── README.md                   # Documento principal (este arquivo)
├── app.py                      # Executável do Agente em modo CLI (Original / Fallback)
├── data_prep.py                # Script de preparação de dados (BCB API + datasets)
├── data/                       # Base de conhecimento gerada
│   ├── transacoes.csv          # Histórico de transações do cliente Carlos Silva
│   ├── historico_atendimento.csv # Últimas interações de atendimento
│   ├── perfil_investidor.json  # Perfil de risco e metas ativas
│   ├── produtos_financeiros.json # Produtos de investimento homologados
│   ├── taxas_mercado.json      # Taxas Selic, CDI e IPCA reais consumidos do BCB
│   └── exemplos_fewshot.json   # Pares de perguntas/respostas para poucas tentativas (Few-Shot)
├── docs/                       # Documentação teórica obrigatória do bootcamp
│   ├── 01-documentacao-agente.md # Concepção, personas, intenções e compliance
│   ├── 02-base-conhecimento.md   # Dicionário de dados e origens das informações
│   ├── 03-prompts.md            # Engenharia de prompts e Few-Shot templates
│   ├── 04-metricas.md           # Framework de avaliação (RAGTriad, Latência, Custo)
│   └── 05-pitch.md              # Roteiro e argumentação comercial do produto
└── src/                        # Código-fonte da aplicação (Estrutura de Entrega)
    ├── app.py                  # Interface Web da BIA utilizando Streamlit
    ├── agente.py               # Lógica core do Agente (Orquestrador, MEMO, Guardrails)
    ├── config.py               # Configurações centralizadas de caminhos e chaves de API
    └── requirements.txt        # Dependências de execução
```

---

## ⚡ Instalação e Configuração

### Pré-requisitos
- Python 3.10 ou superior
- Pip (instalador de pacotes do Python)

### 1. Clonar e Acessar o Projeto
Navegue até a pasta do desafio final no seu terminal:
```bash
cd desafio-final
```

### 2. Instalar Dependências
Como você está rodando em ambiente Linux, instale as dependências usando a flag `--break-system-packages` para evitar conflitos com o gerenciador de pacotes do SO, ou utilize um ambiente virtual (venv):

**Sem Venv (Global):**
```bash
pip install -r src/requirements.txt --break-system-packages
```

**Com Venv (Recomendado):**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r src/requirements.txt
```

---

## 🚀 Como Executar o Sistema

### Passo 1: Preparar os Dados (Offline ou Online)
O script `data_prep.py` é responsável por construir a pasta `data/` com todos os dados simulados e taxas reais. 

Para rodar de forma rápida (offline, sem depender do download de datasets volumosos do HuggingFace):
```bash
python3 data_prep.py --offline
```
Para rodar de forma completa (online, baixando transações reais do HuggingFace):
```bash
python3 data_prep.py
```

### Passo 2: Configurar a Chave do Gemini (Opcional)
O agente funciona em **Modo Demo (offline)** se nenhuma chave de API for fornecida. Caso possua uma chave do Google Gemini (recomendado modelo `gemini-2.0-flash`):
```bash
export GEMINI_API_KEY="sua-chave-api-gemini-aqui"
```

### Passo 3: Executar a Interface Web (Streamlit)
Inicie a interface web premium da BIA:
```bash
streamlit run src/app.py
```
A aplicação abrirá automaticamente em seu navegador padrão, normalmente no endereço `http://localhost:8501`.

### Passo 4: Executar via CLI (Alternativo / Fallback)
Se preferir a interação clássica por terminal de linha de comando:
```bash
# Modo real (com API key exportada):
python3 app.py

# Modo demo (offline, sem necessidade de API key):
python3 app.py --demo
```

---

## ⚙️ Decisões Técnicas e Arquitetura do Agente

- **Classificação Híbrida de Intenção**: A BIA analisa a mensagem e, se não encontrar palavras-chave diretas, analisa os turnos anteriores da conversa para manter o tópico atual.
- **Estratégia MEMO**: Reduz o tamanho do prompt inserindo seções seletivas. Por exemplo, perguntas de "gastos" não recebem informações detalhadas dos "produtos disponíveis", economizando tokens.
- **Guardrail de Conformidade**: Validações regex no `agente.py` interceptam a resposta bruta do LLM. Se houver termos suspeitos como "retorno garantido", o sistema levanta um alerta e substitui o trecho para garantir a segurança regulatória financeira.
- **Visualização Dinâmica**: Caso a intenção do usuário seja sobre gastos ou investimentos, o Streamlit gera dinamicamente dataframes e gráficos de barra para facilitar o consumo da informação.
