# DETECÇÃO DE FRAUDES EM CARTÕES DE CRÉDITO

Este repositório contém uma análise aprofundada de dados e a construção de múltiplos modelos de Machine Learning e Deep Learning voltados para a identificação de transações fraudulentas em cartões de crédito.

O projeto teve início a partir de um exercício guiado pela Prof. Dra. Isadora Ferrão e foi expandido para englobar práticas avançadas e ferramentas consideradas o "estado da arte" pelas grandes instituições financeiras e bancos.

---

## 📖 Introdução e Objetivo

O projeto visa identificar transações fraudulentas de forma a proteger consumidores e instituições financeiras. A fraude, sendo uma ação deliberada de desvio, demanda análises de dados precisas para detectar comportamentos atípicos em volumes maciços de transações diárias.

O objetivo principal é aplicar e comparar diferentes técnicas de detecção, não apenas buscando a maior acurácia estatística, mas mensurando ativamente o **Impacto Financeiro (Dinheiro Salvo)** gerado pela detecção vs custos de alarme falso.

---

## 📊 Conjunto de Dados

O conjunto de dados utilizado (Kaggle) contém transações de cartões de crédito realizadas em setembro de 2013 por titulares europeus.
* **Tamanho:** 284.807 transações totais.
* **Fraudes:** Apenas 492 são fraudes.
* **Proporção:** 0,172% de fraudes — o que caracteriza um problema clássico de extrema **classe desbalanceada**.

---

## 🛠️ Tecnologias e Modelagens Aplicadas

Para solucionar a extrema assimetria do dataset e capturar os padrões ocultos, o código evoluiu pelas seguintes abordagens metodológicas:

### 1. Pré-Processamento e Detecção Básica
* Normalização de variáveis monetárias (`StandardScaler`).
* **Isolation Forest:** Modelo não supervisionado inicial para identificar anomalias primárias.
* **Random Forest + SMOTE:** Utilização de dados sintéticos para forçar o aprendizado em cenários de fraude através de uma árvore de decisão robusta.

### 2. Estado da Arte em Dados Tabulares (Gradient Boosting)
* **XGBoost:** Otimização avançada com `scale_pos_weight` para contornar o desbalanceamento sem necessidade de inflação de dados, elevando consideravelmente o Recall sem explodir os Falsos Positivos.
* **LightGBM:** Adotado pela sua velocidade de inferência e treinamento, sendo um concorrente primordial e escalável para ambientes produtivos com milhões de linhas.

### 3. Abordagem de Deep Learning (Autoencoders)
* Treinamento de uma **Rede Neural** via Keras/TensorFlow de forma *semi-supervisionada* (treinada puramente em dados normais).
* Capaz de detectar *zero-day frauds* analisando exclusivamente o **Erro de Reconstrução** da transação perante o padrão de normalidade do cliente.

### 4. Explainable AI (XAI)
* **SHAP Values:** Abertura da "caixa-preta" dos algoritmos complexos, gerando explicações visuais de quais variáveis (Features) impulsionaram a decisão de bloqueio de um cartão (Compliance-ready).

### 5. Visão Executiva e Métricas
* Adição da curva **Precision-Recall (PR-AUC)** como principal métrica técnica em detrimento da Curva ROC, dadas as características do dataset.
* **Calculadora de Impacto Financeiro:** Transformação do F1-Score em resultados de negócios. Conversão da taxa de erros (Falso Positivo / Falso Negativo) em Prejuízo Evitado (R$), evidenciando o valor corporativo do modelo entregue.

---

## ⚙️ Como Executar o Projeto

1. Clone o repositório.
2. Certifique-se de que possui as bibliotecas em seu ambiente virtual (`pandas`, `scikit-learn`, `xgboost`, `lightgbm`, `tensorflow`, `shap`, `imbalanced-learn`).
3. Baixe e inclua o arquivo `creditcard.csv` na pasta raiz.
4. Execute o notebook `Fraudes_em_cartões_bancários_machine_learning.ipynb` em seu Jupyter/VS Code.

---

**Referência Original dos Dados:** [Kaggle - Credit Card Fraud Detection](https://www.kaggle.com/mlg-ulb/creditcardfraud)
