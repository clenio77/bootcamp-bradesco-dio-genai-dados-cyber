"""
data_prep.py — Preparação da base de conhecimento do Agente Financeiro BIA
Bootcamp Bradesco GenAI & Dados | DIO

Fontes:
  - Transações: mitulshah/transaction-categorization (HuggingFace, MIT License)
  - Taxas reais: api.bcb.gov.br (Banco Central do Brasil)
  - Few-shot Q&A: gbharti/finance-alpaca (HuggingFace, Apache 2.0)

Saída (pasta data/):
  - transacoes.csv              — histórico de transações do cliente fictício
  - historico_atendimento.csv   — atendimentos anteriores simulados
  - perfil_investidor.json      — perfil completo do cliente
  - produtos_financeiros.json   — catálogo de produtos com taxas reais do BCB
  - taxas_mercado.json          — snapshot de Selic, CDI, IPCA no momento da execução
  - exemplos_fewshot.json       — pares Q&A selecionados para few-shot prompting

Uso:
  pip install datasets pandas requests
  python data_prep.py

  # Para pular o download do HuggingFace (modo offline):
  python data_prep.py --offline
"""

import os
import sys
import json
import random
import argparse
import datetime
import requests
import pandas as pd

random.seed(42)
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "data")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ─────────────────────────────────────────────
# 0. CLI
# ─────────────────────────────────────────────

parser = argparse.ArgumentParser(description="Prepara base de conhecimento do agente BIA")
parser.add_argument("--offline", action="store_true", help="Gerar dados sintéticos sem baixar HuggingFace")
parser.add_argument("--n-transacoes", type=int, default=180, help="Número de transações a gerar/filtrar (default: 180)")
args = parser.parse_args()

print("=" * 60)
print("  Agente Financeiro BIA — Preparação de Dados")
print("=" * 60)

# ─────────────────────────────────────────────
# 1. MAPEAMENTOS
# ─────────────────────────────────────────────

# Mapeamento de categorias inglês → português (padrão do projeto)
CATEGORIA_MAP = {
    "Food & Dining":              "alimentacao",
    "Transportation":             "transporte",
    "Shopping & Retail":          "lazer",
    "Entertainment & Recreation": "lazer",
    "Healthcare & Medical":       "saude",
    "Utilities & Services":       "moradia",
    "Financial Services":         "investimento",
    "Income":                     "salario",
    "Education & Learning":       "educacao",
    "Travel & Accommodation":     "lazer",
    "Other":                      "outros",
    # aliases comuns no dataset
    "food":          "alimentacao",
    "transport":     "transporte",
    "shopping":      "lazer",
    "entertainment": "lazer",
    "health":        "saude",
    "utilities":     "moradia",
    "finance":       "investimento",
    "income":        "salario",
    "education":     "educacao",
    "travel":        "lazer",
    "other":         "outros",
}

# Descrições realistas em português por categoria
DESCRICOES_PT = {
    "alimentacao": [
        "Supermercado Extra", "iFood — Restaurante", "Padaria do Bairro",
        "McDonald's", "Rappi — Delivery", "Hortifruti", "Mercado Pão de Açúcar",
        "Lanchonete Central", "Sushi Express", "Pizzaria Roma",
    ],
    "transporte": [
        "Uber — Corrida", "Combustível Shell", "Estacionamento Shopping",
        "Bilhete Único — Ônibus", "99Taxi", "Pedágio Autopista", "Posto Ipiranga",
        "Moto Táxi App", "VLT Rio", "Metrô SP",
    ],
    "lazer": [
        "Netflix", "Spotify Premium", "Cinema Cinépolis",
        "Amazon Prime", "Steam — Jogo", "Show/Evento Ingresso",
        "Academia Smart Fit", "Livraria Saraiva", "Shopping — Roupas", "Clube de Assinatura",
    ],
    "saude": [
        "Farmácia Droga Raia", "Consulta Médica Particular", "Plano de Saúde Bradesco Saúde",
        "Laboratório Fleury", "Farmácia Pague Menos", "Óculos Ótica Diniz",
        "Dentista Particular", "UPA — Medicamentos", "Academia Fisioterapia",
    ],
    "moradia": [
        "Conta de Luz CEMIG", "Conta de Água COPASA", "Internet Claro Residencial",
        "Aluguel Mensal", "Condomínio", "Gás Comgás", "Telefone Vivo Residencial",
        "Seguro Residencial", "IPTU Parcela",
    ],
    "educacao": [
        "Mensalidade Faculdade", "Curso Udemy", "Livro Técnico Amazon",
        "Escola Particular", "Curso de Inglês", "DIO — Bootcamp", "Alura Assinatura",
        "Material Escolar", "Pós-Graduação EAD",
    ],
    "investimento": [
        "Aplicação CDB Bradesco", "Tesouro Direto — Selic", "Aporte Fundo DI",
        "Transferência Poupança", "LCI Banco", "Previdência PGBL",
    ],
    "salario": [
        "Salário — Empresa XYZ Ltda", "Pro-labore", "Freelance — Projeto Web",
        "13º Salário", "Bônus Anual", "Hora Extra",
    ],
    "outros": [
        "Presente — Loja Online", "Doação", "Transferência PIX",
        "Saque Banco24h", "Compra Diversa", "TED para Familiar",
    ],
}

# Distribuição mensal realista (% do gasto total por categoria)
DISTRIBUICAO_GASTO = {
    "alimentacao": 0.28,
    "moradia":     0.22,
    "transporte":  0.12,
    "lazer":       0.10,
    "saude":       0.08,
    "educacao":    0.06,
    "investimento":0.08,
    "salario":     0.00,  # receita — tratado separado
    "outros":      0.06,
}

# Faixa de valores em BRL por categoria (min, max)
VALORES_BRL = {
    "alimentacao": (15.0,   380.0),
    "moradia":     (80.0,   1200.0),
    "transporte":  (8.0,    220.0),
    "lazer":       (12.0,   350.0),
    "saude":       (25.0,   600.0),
    "educacao":    (50.0,   900.0),
    "investimento":(100.0,  3000.0),
    "salario":     (5500.0, 5500.0),
    "outros":      (10.0,   250.0),
}


# ─────────────────────────────────────────────
# 2. TAXAS REAIS — BANCO CENTRAL DO BRASIL
# ─────────────────────────────────────────────

def buscar_taxa_bcb(serie_id: int, nome: str) -> float | None:
    """Busca o valor mais recente de uma série do BCB."""
    url = f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{serie_id}/dados/ultimos/1?formato=json"
    try:
        r = requests.get(url, timeout=8, headers={"User-Agent": "agente-bia-dio/1.0"})
        if r.status_code == 200:
            valor = float(r.json()[0]["valor"].replace(",", "."))
            print(f"  ✓ {nome}: {valor}")
            return valor
    except Exception as e:
        print(f"  ✗ {nome}: falha ({e})")
    return None

# Valores de fallback (atualizado em Jun/2026 — substitua se necessário)
TAXAS_FALLBACK = {
    "selic_anual":  14.75,
    "cdi_anual":    14.65,
    "ipca_12m":      5.53,
    "poupanca_anual": 7.19,
    "data_referencia": "fallback — execute online para dados reais",
}

print("\n[1/5] Buscando taxas reais do Banco Central do Brasil...")
taxas = {}
# Séries BCB: 11=Selic, 12=CDI, 13522=IPCA acumulado 12m
bcb_series = {"selic_anual": 11, "cdi_anual": 12, "ipca_12m": 13522}

for nome, sid in bcb_series.items():
    valor = buscar_taxa_bcb(sid, nome)
    taxas[nome] = valor if valor is not None else TAXAS_FALLBACK[nome]

taxas["poupanca_anual"] = round(taxas["selic_anual"] * 0.70 * 0.7, 2) if taxas["selic_anual"] > 8.5 else round(taxas["selic_anual"] * 0.70, 2)
taxas["data_referencia"] = datetime.date.today().isoformat()
taxas["fonte"] = "api.bcb.gov.br (Banco Central do Brasil)"

with open(os.path.join(OUTPUT_DIR, "taxas_mercado.json"), "w", encoding="utf-8") as f:
    json.dump(taxas, f, ensure_ascii=False, indent=2)
print(f"  → taxas_mercado.json salvo (Selic={taxas['selic_anual']}%, CDI={taxas['cdi_anual']}%, IPCA={taxas['ipca_12m']}%)")


# ─────────────────────────────────────────────
# 3. TRANSAÇÕES — HUGGINGFACE OU SINTÉTICO
# ─────────────────────────────────────────────

def gerar_transacoes_sinteticas(n: int) -> pd.DataFrame:
    """Gera transações sintéticas com distribuição realista brasileira."""
    hoje = datetime.date.today()
    inicio = hoje - datetime.timedelta(days=180)
    registros = []

    # Salário: 1x por mês nos últimos 6 meses
    for m in range(6):
        dia_pagamento = inicio + datetime.timedelta(days=30 * m + 5)
        registros.append({
            "data": dia_pagamento.isoformat(),
            "descricao": random.choice(DESCRICOES_PT["salario"]),
            "categoria": "salario",
            "valor": round(random.uniform(*VALORES_BRL["salario"]), 2),
            "tipo": "credito",
        })

    # Gastos e investimentos
    categorias_gasto = [c for c in DISTRIBUICAO_GASTO if c != "salario"]
    pesos = [DISTRIBUICAO_GASTO[c] for c in categorias_gasto]
    total_peso = sum(pesos)
    pesos_norm = [p / total_peso for p in pesos]

    for _ in range(n - 6):
        cat = random.choices(categorias_gasto, weights=pesos_norm, k=1)[0]
        dias_atras = random.randint(0, 179)
        data = (hoje - datetime.timedelta(days=dias_atras)).isoformat()
        valor = round(random.uniform(*VALORES_BRL[cat]), 2)
        tipo = "credito" if cat in ("investimento", "salario") else "debito"
        registros.append({
            "data": data,
            "descricao": random.choice(DESCRICOES_PT[cat]),
            "categoria": cat,
            "valor": valor,
            "tipo": tipo,
        })

    df = pd.DataFrame(registros).sort_values("data").reset_index(drop=True)
    return df


def baixar_e_processar_huggingface(n: int) -> pd.DataFrame:
    """Baixa o dataset do HuggingFace e adapta para o formato do projeto."""
    try:
        from datasets import load_dataset
        print("  Baixando mitulshah/transaction-categorization (streaming)...")
        ds = load_dataset("mitulshah/transaction-categorization", split="train", streaming=True)

        registros = []
        hoje = datetime.date.today()

        for row in ds:
            if len(registros) >= n * 3:  # pega mais para filtrar depois
                break

            # Normalizar categoria
            cat_original = str(row.get("category", "Other")).strip()
            cat_pt = CATEGORIA_MAP.get(cat_original, CATEGORIA_MAP.get(cat_original.lower(), "outros"))

            # Só usar categorias mapeadas
            if cat_pt not in DESCRICOES_PT:
                continue

            # Gerar data aleatória nos últimos 180 dias
            dias_atras = random.randint(0, 179)
            data = (hoje - datetime.timedelta(days=dias_atras)).isoformat()

            # Descrição: usar a do dataset se estiver em português, senão gerar
            descricao_original = str(row.get("transaction_description", "")).strip()
            descricao = descricao_original if descricao_original else random.choice(DESCRICOES_PT[cat_pt])

            # Valor: converter moeda estrangeira → BRL (fator 5.0 USD/BRL aproximado)
            valor_raw = row.get("amount", None)
            if valor_raw and isinstance(valor_raw, (int, float)) and valor_raw > 0:
                moeda = str(row.get("currency", "USD")).upper()
                fator = {"USD": 5.0, "EUR": 5.5, "GBP": 6.3, "CAD": 3.7, "AUD": 3.2}.get(moeda, 5.0)
                valor = round(float(valor_raw) * fator, 2)
                # Clamp dentro dos limites da categoria
                vmin, vmax = VALORES_BRL.get(cat_pt, (10.0, 500.0))
                valor = max(vmin, min(vmax, valor))
            else:
                valor = round(random.uniform(*VALORES_BRL.get(cat_pt, (10.0, 500.0))), 2)

            tipo = "credito" if cat_pt in ("salario", "investimento") else "debito"

            registros.append({
                "data": data,
                "descricao": descricao,
                "categoria": cat_pt,
                "valor": valor,
                "tipo": tipo,
            })

        df = pd.DataFrame(registros)

        # Garantir ao menos 1 salário/mês e distribuição razoável
        if df[df["categoria"] == "salario"].shape[0] < 3:
            print("  Complementando com salários sintéticos...")
            df_sal = gerar_transacoes_sinteticas(10)
            df_sal = df_sal[df_sal["categoria"] == "salario"]
            df = pd.concat([df, df_sal], ignore_index=True)

        df = df.sample(min(n, len(df)), random_state=42).sort_values("data").reset_index(drop=True)
        print(f"  ✓ {len(df)} transações processadas do HuggingFace")
        return df

    except Exception as e:
        print(f"  ✗ Falha ao baixar HuggingFace: {e}")
        print("  → Usando geração sintética como fallback...")
        return gerar_transacoes_sinteticas(n)


print("\n[2/5] Preparando transações...")
if args.offline:
    print("  Modo --offline: gerando dados sintéticos...")
    df_transacoes = gerar_transacoes_sinteticas(args.n_transacoes)
else:
    df_transacoes = baixar_e_processar_huggingface(args.n_transacoes)

# Fallback garantido
if df_transacoes is None or len(df_transacoes) == 0:
    df_transacoes = gerar_transacoes_sinteticas(args.n_transacoes)

caminho_transacoes = os.path.join(OUTPUT_DIR, "transacoes.csv")
df_transacoes.to_csv(caminho_transacoes, index=False, encoding="utf-8")

# Resumo
por_cat = df_transacoes.groupby("categoria")["valor"].agg(["count", "sum"]).round(2)
print(f"  → transacoes.csv salvo: {len(df_transacoes)} registros")
print(f"  → Distribuição:\n{por_cat.to_string()}")


# ─────────────────────────────────────────────
# 4. HISTÓRICO DE ATENDIMENTO
# ─────────────────────────────────────────────

print("\n[3/5] Gerando histórico de atendimento...")

atendimentos = [
    {
        "data": (datetime.date.today() - datetime.timedelta(days=d)).isoformat(),
        "canal": canal,
        "assunto": assunto,
        "resolucao": resolucao,
        "satisfacao": satisfacao,
    }
    for d, canal, assunto, resolucao, satisfacao in [
        (120, "app",       "Dúvida sobre rendimento da poupança",           "Explicado rendimento atual e comparado com CDB", 4),
        (95,  "telefone",  "Bloqueio temporário do cartão de crédito",       "Cartão desbloqueado após confirmação de identidade", 5),
        (72,  "app",       "Solicitação de aumento de limite",               "Limite aumentado de R$ 3.000 para R$ 4.500", 5),
        (51,  "agencia",   "Abertura de investimento no Tesouro Direto",     "Conta Tesouro ativada, primeira compra realizada", 5),
        (38,  "app",       "Dúvida sobre imposto de renda sobre CDB",        "Enviado material explicativo sobre tabela regressiva IR", 3),
        (22,  "chat",      "Reclamação sobre tarifa de manutenção de conta", "Tarifa isenta por 3 meses mediante análise", 4),
        (14,  "app",       "Consulta sobre portabilidade de salário",        "Informado processo e prazo de 5 dias úteis", 4),
        (7,   "app",       "Solicitação de extrato detalhado últimos 90 dias","Extrato enviado por e-mail em PDF", 5),
        (3,   "chat",      "Dúvida sobre resgate antecipado do CDB",         "Explicado impacto no rendimento e prazo de liquidação", 4),
        (1,   "app",       "Interesse em investir em fundo de ações",        "Agendado contato com assessor de investimentos", 5),
    ]
]

df_historico = pd.DataFrame(atendimentos)
caminho_historico = os.path.join(OUTPUT_DIR, "historico_atendimento.csv")
df_historico.to_csv(caminho_historico, index=False, encoding="utf-8")
print(f"  → historico_atendimento.csv salvo: {len(df_historico)} registros")


# ─────────────────────────────────────────────
# 5. PERFIL DO INVESTIDOR
# ─────────────────────────────────────────────

print("\n[4/5] Gerando perfil do investidor...")

# Calcular métricas reais a partir das transações
total_credito = df_transacoes[df_transacoes["tipo"] == "credito"]["valor"].sum()
total_debito  = df_transacoes[df_transacoes["tipo"] == "debito"]["valor"].sum()
renda_mensal  = round(df_transacoes[df_transacoes["categoria"] == "salario"]["valor"].mean(), 2)
if pd.isna(renda_mensal):
    renda_mensal = 5500.0

gasto_mensal_medio = round(total_debito / 6, 2)
capacidade_poupanca = round(renda_mensal - gasto_mensal_medio, 2)

# Gastos por categoria (últimos 30 dias)
ultimos_30 = datetime.date.today() - datetime.timedelta(days=30)
df_recente = df_transacoes[df_transacoes["data"] >= ultimos_30.isoformat()]
gastos_por_cat = df_recente.groupby("categoria")["valor"].sum().round(2).to_dict()

perfil = {
    "cliente": {
        "id": "CLI-00042",
        "nome": "Carlos Eduardo Mendes",
        "cpf": "***.***.***-**",
        "idade": 34,
        "profissao": "Analista de Sistemas",
        "cidade": "Uberlândia",
        "estado": "MG",
        "renda_mensal": renda_mensal,
        "tempo_banco_anos": 7,
        "segmento": "Bradesco Prime",
    },
    "perfil_risco": {
        "classificacao": "moderado",
        "score": 62,
        "descricao": (
            "Investidor que busca equilíbrio entre segurança e rentabilidade. "
            "Aceita volatilidade moderada em parte da carteira para potencializar ganhos, "
            "mas prioriza liquidez para emergências."
        ),
        "ultima_atualizacao": (datetime.date.today() - datetime.timedelta(days=45)).isoformat(),
    },
    "financas": {
        "patrimonio_total": 48750.00,
        "saldo_conta_corrente": 3200.00,
        "saldo_poupanca": 8500.00,
        "total_investido": 37050.00,
        "dividas_ativas": 0.00,
        "limite_cartao_credito": 4500.00,
        "gasto_mensal_medio_6m": gasto_mensal_medio,
        "capacidade_poupanca_mensal": capacidade_poupanca,
        "gastos_ultimos_30d_por_categoria": gastos_por_cat,
    },
    "carteira_atual": [
        {
            "produto": "CDB Bradesco 110% CDI",
            "valor_aplicado": 15000.00,
            "data_aplicacao": (datetime.date.today() - datetime.timedelta(days=210)).isoformat(),
            "vencimento": (datetime.date.today() + datetime.timedelta(days=155)).isoformat(),
            "rentabilidade_contratada": f"110% do CDI ({round(taxas['cdi_anual'] * 1.1, 2)}% a.a.)",
        },
        {
            "produto": "Tesouro Selic 2027",
            "valor_aplicado": 12050.00,
            "data_aplicacao": (datetime.date.today() - datetime.timedelta(days=320)).isoformat(),
            "vencimento": "2027-03-01",
            "rentabilidade_contratada": f"Selic ({taxas['selic_anual']}% a.a.)",
        },
        {
            "produto": "Fundo DI Bradesco",
            "valor_aplicado": 10000.00,
            "data_aplicacao": (datetime.date.today() - datetime.timedelta(days=90)).isoformat(),
            "vencimento": "sem vencimento (resgate diário)",
            "rentabilidade_contratada": f"~100% do CDI ({taxas['cdi_anual']}% a.a.)",
        },
    ],
    "metas": [
        {
            "id": "META-01",
            "descricao": "Reserva de emergência (6x renda mensal)",
            "valor_alvo": round(renda_mensal * 6, 2),
            "valor_atual": 8500.00,
            "prazo": (datetime.date.today() + datetime.timedelta(days=270)).isoformat(),
            "progresso_pct": round(8500.00 / (renda_mensal * 6) * 100, 1),
            "status": "em_andamento",
        },
        {
            "id": "META-02",
            "descricao": "Viagem internacional — Europa",
            "valor_alvo": 18000.00,
            "valor_atual": 4200.00,
            "prazo": (datetime.date.today() + datetime.timedelta(days=540)).isoformat(),
            "progresso_pct": round(4200 / 18000 * 100, 1),
            "status": "em_andamento",
        },
        {
            "id": "META-03",
            "descricao": "Entrada para imóvel próprio",
            "valor_alvo": 80000.00,
            "valor_atual": 37050.00,
            "prazo": (datetime.date.today() + datetime.timedelta(days=1095)).isoformat(),
            "progresso_pct": round(37050 / 80000 * 100, 1),
            "status": "em_andamento",
        },
    ],
    "preferencias": {
        "canal_favorito": "app",
        "receber_alertas": True,
        "frequencia_relatorio": "mensal",
        "aceita_contato_assessor": True,
    },
}

caminho_perfil = os.path.join(OUTPUT_DIR, "perfil_investidor.json")
with open(caminho_perfil, "w", encoding="utf-8") as f:
    json.dump(perfil, f, ensure_ascii=False, indent=2)
print(f"  → perfil_investidor.json salvo")
print(f"     Renda: R$ {renda_mensal:.2f} | Patrimônio: R$ {perfil['financas']['patrimonio_total']:.2f}")
print(f"     Metas: {len(perfil['metas'])} ativas | Carteira: {len(perfil['carteira_atual'])} produtos")


# ─────────────────────────────────────────────
# 6. CATÁLOGO DE PRODUTOS FINANCEIROS
# ─────────────────────────────────────────────

print("\n[4b/5] Gerando catálogo de produtos com taxas reais...")

selic = taxas["selic_anual"]
cdi   = taxas["cdi_anual"]
ipca  = taxas["ipca_12m"]

produtos = [
    # ── RENDA FIXA BAIXO RISCO ──────────────────────────────────────────
    {
        "id": "PROD-001",
        "nome": "Poupança Bradesco",
        "tipo": "poupanca",
        "categoria_risco": "baixo",
        "rentabilidade_anual": taxas["poupanca_anual"],
        "rentabilidade_descricao": f"{taxas['poupanca_anual']}% a.a. (70% da Selic, regime atual)",
        "liquidez": "diaria",
        "prazo_minimo_dias": 0,
        "valor_minimo": 1.0,
        "garantia_fgc": True,
        "ir_incidente": False,
        "perfil_indicado": ["conservador", "iniciante"],
        "observacao": "Menor rentabilidade entre os produtos; indicada apenas para prazo muito curto.",
    },
    {
        "id": "PROD-002",
        "nome": "Tesouro Selic 2027",
        "tipo": "tesouro_direto",
        "categoria_risco": "baixo",
        "rentabilidade_anual": selic,
        "rentabilidade_descricao": f"Selic ({selic}% a.a.) — pós-fixado",
        "liquidez": "D+1",
        "prazo_minimo_dias": 1,
        "valor_minimo": 30.0,
        "garantia_fgc": False,
        "garantia_tesouro_nacional": True,
        "ir_incidente": True,
        "tabela_ir": "regressiva (22,5% até 180d → 15% acima de 720d)",
        "perfil_indicado": ["conservador", "moderado", "iniciante"],
        "observacao": "Mais seguro do país. Ideal para reserva de emergência e objetivos de curto/médio prazo.",
    },
    {
        "id": "PROD-003",
        "nome": f"CDB Bradesco 100% CDI",
        "tipo": "cdb",
        "categoria_risco": "baixo",
        "rentabilidade_anual": round(cdi * 1.0, 2),
        "rentabilidade_descricao": f"100% do CDI ({round(cdi * 1.0, 2)}% a.a.)",
        "liquidez": "no_vencimento",
        "prazo_minimo_dias": 90,
        "valor_minimo": 500.0,
        "garantia_fgc": True,
        "ir_incidente": True,
        "tabela_ir": "regressiva",
        "perfil_indicado": ["conservador", "moderado"],
        "observacao": "Boa opção para objetivos de médio prazo com data definida.",
    },
    {
        "id": "PROD-004",
        "nome": "CDB Bradesco 110% CDI",
        "tipo": "cdb",
        "categoria_risco": "baixo",
        "rentabilidade_anual": round(cdi * 1.1, 2),
        "rentabilidade_descricao": f"110% do CDI ({round(cdi * 1.1, 2)}% a.a.)",
        "liquidez": "no_vencimento",
        "prazo_minimo_dias": 180,
        "valor_minimo": 5000.0,
        "garantia_fgc": True,
        "ir_incidente": True,
        "tabela_ir": "regressiva",
        "perfil_indicado": ["moderado", "conservador"],
        "observacao": "Rentabilidade superior ao Tesouro Selic para quem tem prazo definido.",
    },
    {
        "id": "PROD-005",
        "nome": "LCI Bradesco",
        "tipo": "lci",
        "categoria_risco": "baixo",
        "rentabilidade_anual": round(cdi * 0.92, 2),
        "rentabilidade_descricao": f"92% do CDI ({round(cdi * 0.92, 2)}% a.a.) — isento de IR para PF",
        "liquidez": "no_vencimento",
        "prazo_minimo_dias": 90,
        "valor_minimo": 1000.0,
        "garantia_fgc": True,
        "ir_incidente": False,
        "perfil_indicado": ["conservador", "moderado"],
        "observacao": "Isenção de IR torna rentabilidade líquida equivalente a CDB de ~108% CDI.",
    },
    # ── RENDA FIXA MÉDIO RISCO ──────────────────────────────────────────
    {
        "id": "PROD-006",
        "nome": f"Tesouro IPCA+ 2029",
        "tipo": "tesouro_direto",
        "categoria_risco": "medio",
        "rentabilidade_anual": round(ipca + 6.5, 2),
        "rentabilidade_descricao": f"IPCA ({ipca}%) + 6,50% a.a. = ~{round(ipca + 6.5, 2)}% a.a. (proteção inflacionária)",
        "liquidez": "D+1",
        "prazo_minimo_dias": 1,
        "valor_minimo": 30.0,
        "garantia_fgc": False,
        "garantia_tesouro_nacional": True,
        "ir_incidente": True,
        "tabela_ir": "regressiva",
        "perfil_indicado": ["moderado", "agressivo"],
        "observacao": "Protege o poder de compra. Sofre marcação a mercado — idealmente mantido até o vencimento.",
    },
    {
        "id": "PROD-007",
        "nome": "Fundo DI Bradesco",
        "tipo": "fundo_rf",
        "categoria_risco": "baixo",
        "rentabilidade_anual": round(cdi * 0.98, 2),
        "rentabilidade_descricao": f"~98% do CDI ({round(cdi * 0.98, 2)}% a.a.) após taxa de administração",
        "liquidez": "D+0",
        "prazo_minimo_dias": 0,
        "valor_minimo": 100.0,
        "garantia_fgc": False,
        "ir_incidente": True,
        "come_cotas": True,
        "perfil_indicado": ["conservador", "moderado", "iniciante"],
        "observacao": "Ideal para reserva de liquidez. Come-cotas pode reduzir rentabilidade no longo prazo.",
    },
    # ── RENDA VARIÁVEL ──────────────────────────────────────────────────
    {
        "id": "PROD-008",
        "nome": "Fundo de Ações Bradesco FIA",
        "tipo": "fundo_acoes",
        "categoria_risco": "alto",
        "rentabilidade_anual": None,
        "rentabilidade_descricao": "Variável — benchmark: Ibovespa. Retorno histórico: ~12-18% a.a. (sem garantia)",
        "liquidez": "D+30",
        "prazo_minimo_dias": 365,
        "valor_minimo": 1000.0,
        "garantia_fgc": False,
        "ir_incidente": True,
        "tabela_ir": "15% sobre ganhos (resgate)",
        "perfil_indicado": ["agressivo"],
        "observacao": "Risco elevado. Recomendado apenas para horizonte de 5+ anos e como parte da carteira.",
    },
    {
        "id": "PROD-009",
        "nome": "Previdência PGBL Bradesco",
        "tipo": "previdencia",
        "categoria_risco": "medio",
        "rentabilidade_anual": round(cdi * 0.95, 2),
        "rentabilidade_descricao": f"~95% CDI ({round(cdi * 0.95, 2)}% a.a.) na modalidade conservadora",
        "liquidez": "no_vencimento",
        "prazo_minimo_dias": 730,
        "valor_minimo": 100.0,
        "garantia_fgc": False,
        "ir_incidente": True,
        "beneficio_fiscal": "Dedução de até 12% da renda bruta tributável no IR (declaração completa)",
        "perfil_indicado": ["moderado", "conservador"],
        "observacao": "Vantajoso para quem faz declaração completa do IR. Foco em aposentadoria.",
    },
]

caminho_produtos = os.path.join(OUTPUT_DIR, "produtos_financeiros.json")
with open(caminho_produtos, "w", encoding="utf-8") as f:
    json.dump(produtos, f, ensure_ascii=False, indent=2)
print(f"  → produtos_financeiros.json salvo: {len(produtos)} produtos")
print(f"     Taxas aplicadas: Selic={selic}%, CDI={cdi}%, IPCA={ipca}%")


# ─────────────────────────────────────────────
# 7. EXEMPLOS FEW-SHOT (finance-alpaca adaptado)
# ─────────────────────────────────────────────

print("\n[5/5] Gerando exemplos few-shot para o system prompt...")

# Seleção manual dos melhores exemplos do finance-alpaca, traduzidos e adaptados
# para o contexto brasileiro com taxas reais
exemplos_fewshot = [
    {
        "id": "FS-001",
        "contexto": "cliente_conservador",
        "pergunta": "Qual é a diferença entre CDB e Tesouro Direto?",
        "resposta": (
            f"Ótima pergunta! Ambos são investimentos de renda fixa e seguros, mas têm diferenças importantes.\n\n"
            f"O **Tesouro Direto** é um título emitido pelo governo federal — considerado o investimento mais seguro "
            f"do Brasil, pois tem garantia do Tesouro Nacional. O Tesouro Selic, por exemplo, rende atualmente "
            f"~{selic}% ao ano e tem liquidez diária (D+1).\n\n"
            f"Já o **CDB** é emitido por bancos. Tem garantia do FGC (Fundo Garantidor de Créditos) de até "
            f"R$ 250 mil por CPF por instituição. O nosso CDB 110% CDI rende ~{round(cdi * 1.1, 2)}% ao ano, "
            f"mas exige prazo mínimo de 180 dias sem resgate antecipado.\n\n"
            f"Para a sua reserva de emergência, o Tesouro Selic é mais indicado pela liquidez. "
            f"Para um objetivo com data definida, o CDB 110% CDI pode render mais."
        ),
        "fonte_dados": "taxas_mercado.json, produtos_financeiros.json",
    },
    {
        "id": "FS-002",
        "contexto": "analise_gastos",
        "pergunta": "Estou gastando muito? Como estou em relação ao mês passado?",
        "resposta": (
            "Analisando suas transações dos últimos 30 dias, identifiquei o seguinte:\n\n"
            "Seus maiores gastos foram com alimentação e moradia — o que é natural. "
            "O ponto de atenção é a categoria **lazer**, que está acima da média dos últimos 3 meses. "
            "Isso pode estar impactando sua capacidade de poupança.\n\n"
            "Considerando sua renda mensal, a recomendação geral é manter os gastos abaixo de 70% da renda "
            "e direcionar ao menos 10-15% para investimentos. "
            "Quer que eu calcule quanto você pode alocar para acelerar sua meta de reserva de emergência?"
        ),
        "fonte_dados": "transacoes.csv, perfil_investidor.json",
    },
    {
        "id": "FS-003",
        "contexto": "planejamento_meta",
        "pergunta": "Quando vou conseguir juntar o dinheiro para a entrada do apartamento?",
        "resposta": (
            "Consultando suas metas, você quer juntar R$ 80.000 para a entrada do imóvel. "
            "Atualmente você tem R$ 37.050 investidos — isso é 46,3% do objetivo.\n\n"
            "Com base na sua capacidade de poupança atual e mantendo os investimentos no Tesouro IPCA+2029 "
            f"(rendendo IPCA + 6,5%, hoje ~{round(ipca + 6.5, 2)}% ao ano), você pode atingir a meta em "
            "aproximadamente 28-32 meses se continuar aportando mensalmente.\n\n"
            "Posso fazer uma simulação mais precisa se você me informar quanto pretende aportar por mês."
        ),
        "fonte_dados": "perfil_investidor.json, produtos_financeiros.json, taxas_mercado.json",
    },
    {
        "id": "FS-004",
        "contexto": "educacao_financeira",
        "pergunta": "O que é CDI? Ouço falar muito nisso mas não entendo.",
        "resposta": (
            f"O CDI (Certificado de Depósito Interbancário) é uma taxa de referência do mercado financeiro brasileiro. "
            f"Na prática, ela anda muito próxima da Selic — hoje está em {cdi}% ao ano.\n\n"
            "Quando um investimento rende '110% do CDI', significa que ele paga 10% a mais do que essa taxa de referência. "
            f"No caso atual, isso seria ~{round(cdi * 1.1, 2)}% ao ano.\n\n"
            "Pense no CDI como um 'termômetro' dos juros no Brasil. Quando o Banco Central sobe a Selic, "
            "o CDI sobe junto — e seus investimentos pós-fixados rendem mais. É por isso que, "
            "com a Selic nos níveis atuais, a renda fixa está bastante atrativa."
        ),
        "fonte_dados": "taxas_mercado.json",
    },
    {
        "id": "FS-005",
        "contexto": "sem_informacao",
        "pergunta": "Qual vai ser a taxa Selic daqui a 6 meses?",
        "resposta": (
            "Não tenho essa informação disponível — projeções futuras de taxa Selic dependem de decisões do COPOM "
            "(Comitê de Política Monetária do Banco Central) e de variáveis macroeconômicas que estão além do "
            "escopo dos dados que tenho acesso.\n\n"
            "O que posso dizer é que a taxa atual é de "
            f"{selic}% ao ano. Para projeções futuras, recomendo acompanhar os comunicados do Banco Central "
            "em bcb.gov.br ou consultar relatórios de casas de análise como XP, BTG ou Itaú BBA."
        ),
        "fonte_dados": "taxas_mercado.json",
        "tipo": "fallback_honesto",
    },
]

caminho_fewshot = os.path.join(OUTPUT_DIR, "exemplos_fewshot.json")
with open(caminho_fewshot, "w", encoding="utf-8") as f:
    json.dump(exemplos_fewshot, f, ensure_ascii=False, indent=2)
print(f"  → exemplos_fewshot.json salvo: {len(exemplos_fewshot)} exemplos")


# ─────────────────────────────────────────────
# RESUMO FINAL
# ─────────────────────────────────────────────

print("\n" + "=" * 60)
print("  Preparação concluída!")
print("=" * 60)
arquivos = [
    ("transacoes.csv",             f"{len(df_transacoes)} transações"),
    ("historico_atendimento.csv",  f"{len(df_historico)} atendimentos"),
    ("perfil_investidor.json",     f"renda R$ {renda_mensal:.0f}/mês, {len(perfil['metas'])} metas"),
    ("produtos_financeiros.json",  f"{len(produtos)} produtos"),
    ("taxas_mercado.json",         f"Selic={taxas['selic_anual']}%, CDI={taxas['cdi_anual']}%, IPCA={taxas['ipca_12m']}%"),
    ("exemplos_fewshot.json",      f"{len(exemplos_fewshot)} pares Q&A"),
]
for arq, desc in arquivos:
    print(f"  data/{arq:<35} {desc}")

print(f"\n  Próximo passo: python app.py")
print("=" * 60)
