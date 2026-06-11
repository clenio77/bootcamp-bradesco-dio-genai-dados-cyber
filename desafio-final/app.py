"""
app.py — Agente Financeiro Inteligente inspirado na BIA (Bradesco)
Bootcamp Bradesco GenAI & Dados | DIO

Arquitetura:
  ┌─────────────────────────────────────────────────────┐
  │  CLI do usuário                                     │
  └───────────────────┬─────────────────────────────────┘
                      │ mensagem
  ┌───────────────────▼─────────────────────────────────┐
  │  Orquestrador (AgenteBIA)                           │
  │  1. Detecta intenção (classificar_intencao)         │
  │  2. Monta contexto relevante (montar_contexto)      │
  │  3. Valida resposta (guardrail_anti_alucinacao)      │
  └───────────────────┬─────────────────────────────────┘
                      │ prompt estruturado
  ┌───────────────────▼─────────────────────────────────┐
  │  Gemini (google-genai SDK)                          │
  └───────────────────┬─────────────────────────────────┘
                      │ resposta
  ┌───────────────────▼─────────────────────────────────┐
  │  Guardrail anti-alucinação + histórico de conversa  │
  └─────────────────────────────────────────────────────┘

Uso:
  export GEMINI_API_KEY="sua_chave_aqui"
  python app.py

  # Modo demo sem API key (respostas simuladas):
  python app.py --demo
"""

import os
import sys
import json
import re
import argparse
import datetime
import textwrap
import pandas as pd
from pathlib import Path
from dotenv import load_dotenv

# Carregar variáveis do arquivo .env se existir
load_dotenv(Path(__file__).resolve().parent / ".env")


# ─────────────────────────────────────────────
# 0. CLI / CONFIG
# ─────────────────────────────────────────────

parser = argparse.ArgumentParser(description="Agente Financeiro BIA — Bootcamp Bradesco/DIO")
parser.add_argument("--demo",     action="store_true", help="Modo demo sem API key real")
parser.add_argument("--model",    default="gemini-2.0-flash", help="Modelo Gemini (default: gemini-2.0-flash)")
parser.add_argument("--data-dir", default="data", help="Pasta com os arquivos de dados (default: data/)")
parser.add_argument("--debug",    action="store_true", help="Exibir contexto e métricas a cada turno")
args = parser.parse_args()

DATA_DIR   = Path(args.data_dir)
MODEL_NAME = args.model
DEMO_MODE  = args.demo

# ─────────────────────────────────────────────
# 1. CARREGAMENTO DA BASE DE CONHECIMENTO
# ─────────────────────────────────────────────

def carregar_dados() -> dict:
    """Carrega todos os arquivos da base de conhecimento em memória."""
    base = {}

    path_perfil = DATA_DIR / "perfil_investidor.json"
    if not path_perfil.exists():
        print(f"\n[ERRO] Arquivo não encontrado: {path_perfil}")
        print("       Execute primeiro: python data_prep.py")
        sys.exit(1)

    base["perfil"]   = json.loads(path_perfil.read_text(encoding="utf-8"))
    base["produtos"] = json.loads((DATA_DIR / "produtos_financeiros.json").read_text(encoding="utf-8"))
    base["taxas"]    = json.loads((DATA_DIR / "taxas_mercado.json").read_text(encoding="utf-8"))
    base["fewshot"]  = json.loads((DATA_DIR / "exemplos_fewshot.json").read_text(encoding="utf-8"))

    # Transações: 30 mais recentes + resumo por categoria
    df_tx = pd.read_csv(DATA_DIR / "transacoes.csv")
    df_tx["data"] = pd.to_datetime(df_tx["data"])
    df_tx = df_tx.sort_values("data", ascending=False)
    base["transacoes_recentes"] = df_tx.head(30).to_dict(orient="records")
    base["resumo_gastos"] = (
        df_tx[df_tx["tipo"] == "debito"]
        .groupby("categoria")["valor"]
        .agg(["sum", "count"])
        .round(2)
        .rename(columns={"sum": "total_R$", "count": "qtd"})
        .sort_values("total_R$", ascending=False)
        .to_dict(orient="index")
    )

    # Histórico de atendimento: últimos 5
    df_hist = pd.read_csv(DATA_DIR / "historico_atendimento.csv")
    base["historico_atendimento"] = (
        df_hist.sort_values("data", ascending=False).head(5).to_dict(orient="records")
    )

    return base


# ─────────────────────────────────────────────
# 2. CLASSIFICADOR DE INTENÇÃO
# ─────────────────────────────────────────────

INTENCOES = {
    "investimento": [
        "invest", "cdb", "tesouro", "fundo", "rendimento", "aplicar",
        "rentabilidade", "selic", "cdi", "ipca", "lci", "lca", "pgbl",
        "poupança", "ações", "renda fixa", "renda variável", "carteira",
        "aporte", "resgat", "vencimento", "quanto rende",
    ],
    "gastos": [
        "gasto", "gastei", "gastando", "despesa", "comprei", "compra",
        "extrato", "transaç", "saldo", "conta", "fatura", "cartão",
        "quanto gastei", "débito", "paguei", "pagamento",
    ],
    "metas": [
        "meta", "objetivo", "sonho", "aposentadoria", "viagem", "imóvel",
        "apartamento", "casa", "carro", "faculdade", "reserva", "emergência",
        "juntar", "poupar", "economizar", "prazo", "quando vou",
    ],
    "educacao": [
        "o que é", "como funciona", "explica", "diferença entre", "me ensina",
        "não entendo", "primeiro investimento", "começar", "iniciante",
        "imposto de renda", "fgc", "garantia", "risco",
    ],
    "saudacao": [
        "oi", "olá", "bom dia", "boa tarde", "boa noite",
        "tudo bem", "como você", "quem é você",
    ],
}

def classificar_intencao(mensagem: str) -> str:
    msg = mensagem.lower()
    scores = {k: sum(1 for p in v if p in msg) for k, v in INTENCOES.items()}
    melhor = max(scores, key=scores.get)
    return melhor if scores[melhor] > 0 else "geral"


# ─────────────────────────────────────────────
# 3. CONSTRUTOR DE CONTEXTO (estratégia MEMO)
# ─────────────────────────────────────────────

def montar_contexto(intencao: str, base: dict) -> str:
    """
    Injeta apenas dados relevantes para a intenção detectada.
    Estratégia MEMO: contexto focado reduz risco de confusão do modelo.
    """
    p  = base["perfil"]
    cl = p["cliente"]
    fi = p["financas"]
    tx = base["taxas"]
    blocos = []

    # Bloco 1 — Dados do cliente (sempre)
    blocos.append(
        f"[DADOS DO CLIENTE]\n"
        f"Nome: {cl['nome']} | Idade: {cl['idade']} | Cidade: {cl['cidade']}/{cl['estado']}\n"
        f"Renda mensal: R$ {cl['renda_mensal']:,.2f} | Segmento: {cl['segmento']}\n"
        f"Perfil de risco: {p['perfil_risco']['classificacao']} (score {p['perfil_risco']['score']}/100)\n"
        f"{p['perfil_risco']['descricao']}\n"
        f"Patrimônio total: R$ {fi['patrimonio_total']:,.2f} "
        f"(CC: R$ {fi['saldo_conta_corrente']:,.2f} | Poupança: R$ {fi['saldo_poupanca']:,.2f} | "
        f"Investido: R$ {fi['total_investido']:,.2f})\n"
        f"Capacidade de poupança estimada: R$ {fi['capacidade_poupanca_mensal']:,.2f}/mês"
    )

    # Bloco 2 — Taxas de mercado (sempre)
    blocos.append(
        f"[TAXAS DE MERCADO — {tx['data_referencia']} | Fonte: {tx['fonte']}]\n"
        f"Selic: {tx['selic_anual']}% a.a. | CDI: {tx['cdi_anual']}% a.a. | "
        f"IPCA (12m): {tx['ipca_12m']}% | Poupança: {tx['poupanca_anual']}% a.a.\n"
        f"REGRA: Use SEMPRE estes valores. Nunca cite taxas diferentes."
    )

    # Bloco 3 — Carteira atual
    if intencao in ("investimento", "metas", "geral"):
        linhas = [
            f"  • {c['produto']}: R$ {c['valor_aplicado']:,.2f} | "
            f"{c['rentabilidade_contratada']} | venc: {c['vencimento']}"
            for c in p["carteira_atual"]
        ]
        blocos.append("[CARTEIRA ATUAL]\n" + "\n".join(linhas))

    # Bloco 4 — Metas
    if intencao in ("metas", "investimento", "geral"):
        linhas = [
            f"  • {m['descricao']}: R$ {m['valor_atual']:,.2f} / R$ {m['valor_alvo']:,.2f} "
            f"({m['progresso_pct']}%) | prazo: {m['prazo']}"
            for m in p["metas"]
        ]
        blocos.append("[METAS FINANCEIRAS]\n" + "\n".join(linhas))

    # Bloco 5 — Produtos (filtrados por perfil do cliente)
    if intencao in ("investimento", "educacao", "geral"):
        perfil_risco = p["perfil_risco"]["classificacao"]
        niveis = {"conservador": ["conservador"], "moderado": ["conservador", "moderado"],
                  "agressivo": ["conservador", "moderado", "agressivo"]}
        aceitos = niveis.get(perfil_risco, ["conservador", "moderado"])
        prods = [pr for pr in base["produtos"] if any(a in pr["perfil_indicado"] for a in aceitos)]
        linhas = [
            f"  • [{pr['categoria_risco'].upper()}] {pr['nome']}: "
            f"{pr['rentabilidade_descricao']} | liquidez: {pr['liquidez']} | "
            f"mín: R$ {pr['valor_minimo']:,.0f} | FGC: {'Sim' if pr.get('garantia_fgc') else 'Não'}"
            for pr in prods
        ]
        blocos.append("[PRODUTOS DISPONÍVEIS PARA O PERFIL DO CLIENTE]\n" + "\n".join(linhas))

    # Bloco 6 — Transações recentes
    if intencao in ("gastos", "metas", "geral"):
        linhas_tx = [
            f"  {str(t['data'])[:10]} | {t['categoria']:<12} | "
            f"R$ {float(t['valor']):>8.2f} | {t['descricao']}"
            for t in base["transacoes_recentes"][:15]
        ]
        resumo = " | ".join(
            f"{cat}: R$ {v['total_R$']:,.0f}"
            for cat, v in list(base["resumo_gastos"].items())[:5]
        )
        blocos.append(
            "[TRANSAÇÕES RECENTES (últimas 15)]\n" + "\n".join(linhas_tx) +
            f"\n\nResumo (top 5 categorias): {resumo}"
        )

    # Bloco 7 — Histórico de atendimento
    if intencao != "saudacao":
        linhas_hist = [
            f"  {h['data']} | {h['canal']} | {h['assunto']} → {h['resolucao']}"
            for h in base["historico_atendimento"]
        ]
        blocos.append("[HISTÓRICO DE ATENDIMENTO RECENTE]\n" + "\n".join(linhas_hist))

    return "\n\n".join(blocos)


# ─────────────────────────────────────────────
# 4. SYSTEM PROMPT
# ─────────────────────────────────────────────

def montar_system_prompt(base: dict) -> str:
    exemplos_txt = "\n\n".join(
        f"Usuário: {e['pergunta']}\nAssistente: {e['resposta']}"
        for e in base["fewshot"][:4]
    )
    return f"""Você é um assistente financeiro inteligente e empático do Bradesco, inspirado na BIA.

IDENTIDADE:
- Consultor financeiro pessoal — não um chatbot de FAQ
- Adapte a linguagem: simples para iniciantes, técnica para experientes
- Seja proativo: mencione oportunidades ou riscos que identificar nos dados
- Seja transparente: indique sempre em qual dado baseou a resposta

REGRAS ANTI-ALUCINAÇÃO (OBRIGATÓRIAS):
1. Responda SOMENTE com base nos dados de [DADOS DO CLIENTE], [TAXAS DE MERCADO] e [PRODUTOS DISPONÍVEIS]
2. NUNCA invente taxas, saldos, produtos ou dados do cliente
3. Se a informação não estiver no contexto, diga: "Não tenho essa informação disponível."
4. Ao citar taxas, use SEMPRE os valores de [TAXAS DE MERCADO] — jamais valores do treinamento
5. Nunca prometa rentabilidade futura — use "estimado", "aproximadamente", "baseado na taxa atual"

LIMITES:
- Não responda fora do domínio financeiro
- Não recomende renda variável para perfil conservador
- Para questões jurídicas ou fiscais específicas, direcione para especialistas

TOM: acolhedor com iniciantes, objetivo com experientes, nunca alarmista.

EXEMPLOS DE ATENDIMENTO:
{exemplos_txt}

Ao final de respostas sobre produtos ou metas, ofereça uma ação concreta."""


# ─────────────────────────────────────────────
# 5. GUARDRAIL ANTI-ALUCINAÇÃO
# ─────────────────────────────────────────────

PADROES_SUSPEITOS = [
    (r"garanto\s+que|garantido\s+que",          "garantia de resultado (proibido)"),
    (r"certeza\s+(vai|irá)\s+(render|crescer)",  "certeza sobre rendimento futuro"),
    (r"retorno\s+de\s+\d+%\s+ao\s+mês",         "rentabilidade mensal suspeita"),
]

def guardrail_anti_alucinacao(resposta: str, contexto: str) -> tuple:
    alertas = []
    for padrao, desc in PADROES_SUSPEITOS:
        if re.search(padrao, resposta, re.IGNORECASE):
            alertas.append(desc)
    return resposta, alertas


# ─────────────────────────────────────────────
# 6. GEMINI
# ─────────────────────────────────────────────

def inicializar_gemini(api_key: str):
    from google import genai
    from google.genai import types
    return genai.Client(api_key=api_key), types

def chamar_gemini_com_retry(client, types, system_prompt: str, historico: list,
                            contexto: str, mensagem: str, max_retries: int = 3) -> str:
    import time
    atraso = 1.0
    ultimo_erro = None
    for tentativa in range(max_retries):
        try:
            return chamar_gemini(client, types, system_prompt, historico, contexto, mensagem)
        except Exception as e:
            ultimo_erro = e
            if tentativa < max_retries - 1:
                time.sleep(atraso)
                atraso *= 2.0
    raise ultimo_erro

def chamar_gemini(client, types, system_prompt: str, historico: list,
                  contexto: str, mensagem: str) -> str:
    contents = []
    for turno in historico[-6:]:
        contents.append(types.Content(
            role=turno["role"],
            parts=[types.Part(text=turno["content"])]
        ))
    msg_completa = f"[CONTEXTO]\n{contexto}\n\n[FIM DO CONTEXTO]\n\nMensagem: {mensagem}"
    contents.append(types.Content(role="user", parts=[types.Part(text=msg_completa)]))

    resp = client.models.generate_content(
        model=MODEL_NAME,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=0.3,
            max_output_tokens=1024,
        ),
    )
    return resp.text


# ─────────────────────────────────────────────
# 7. MODO DEMO
# ─────────────────────────────────────────────

def resposta_demo(intencao: str, base: dict) -> str:
    p  = base["perfil"]
    tx = base["taxas"]
    nome = p["cliente"]["nome"].split()[0]
    respostas = {
        "saudacao": (
            f"Olá, {nome}! Sou seu assistente financeiro do Bradesco. "
            f"Posso ajudar com investimentos, análise de gastos ou planejamento de metas. Como posso ajudar hoje?"
        ),
        "investimento": (
            f"Com base no seu perfil {p['perfil_risco']['classificacao']}, "
            f"a Selic está em {tx['selic_anual']}% a.a. e o CDI em {tx['cdi_anual']}% a.a. "
            f"Seu CDB 110% CDI está rendendo ~{round(tx['cdi_anual'] * 1.1, 2)}% ao ano. "
            f"Quer que eu compare com outras opções do seu perfil?"
        ),
        "gastos": (
            f"Analisando suas transações, sua capacidade de poupança estimada é "
            f"R$ {p['financas']['capacidade_poupanca_mensal']:,.2f}/mês. "
            f"Quer um detalhamento por categoria?"
        ),
        "metas": (
            f"Você tem {len(p['metas'])} metas ativas: " +
            " | ".join(f"{m['descricao']}: {m['progresso_pct']}%" for m in p["metas"])
        ),
        "educacao": (
            f"O CDI está em {tx['cdi_anual']}% a.a. — taxa de referência do mercado interbancário, "
            f"próxima à Selic ({tx['selic_anual']}% a.a.). '110% do CDI' = "
            f"~{round(tx['cdi_anual'] * 1.1, 2)}% ao ano. Quer saber mais?"
        ),
        "geral": (
            "Pode me dar mais detalhes? Posso ajudar com investimentos, "
            "análise de gastos, metas ou dúvidas sobre produtos financeiros."
        ),
    }
    return respostas.get(intencao, respostas["geral"])


# ─────────────────────────────────────────────
# 8. LOOP PRINCIPAL
# ─────────────────────────────────────────────

def main():
    print("\n" + "═" * 62)
    print("  Agente Financeiro BIA  ·  Bradesco × DIO")
    print("  Bootcamp GenAI & Dados")
    print("═" * 62)

    print("\nCarregando base de conhecimento...", end=" ", flush=True)
    try:
        base = carregar_dados()
        print("✓")
    except SystemExit:
        raise
    except Exception as e:
        print(f"✗\n[ERRO] {e}")
        sys.exit(1)

    cl = base["perfil"]["cliente"]
    print(f"Cliente : {cl['nome']}")
    print(f"Perfil  : {base['perfil']['perfil_risco']['classificacao']} | "
          f"Patrimônio: R$ {base['perfil']['financas']['patrimonio_total']:,.2f}")
    print(f"Taxas   : Selic {base['taxas']['selic_anual']}% | "
          f"CDI {base['taxas']['cdi_anual']}% | IPCA {base['taxas']['ipca_12m']}%  "
          f"({base['taxas']['data_referencia']})")

    # Inicializar Gemini ou modo demo
    client = types = None
    demo = DEMO_MODE

    if not demo:
        api_key = os.environ.get("GEMINI_API_KEY", "")
        if not api_key:
            print("\n[AVISO] GEMINI_API_KEY não encontrada → modo demo ativado.")
            print("         Para usar o modelo real: export GEMINI_API_KEY='sua_chave'")
            demo = True
        else:
            try:
                client, types = inicializar_gemini(api_key)
                print(f"Modelo  : {MODEL_NAME} ✓")
            except Exception as e:
                print(f"\n[AVISO] Gemini indisponível ({e}) → modo demo ativado.")
                demo = True

    if demo:
        print("Modo    : DEMO (respostas simuladas)")

    system_prompt = montar_system_prompt(base)
    historico: list = []
    turno = 0
    nome_curto = cl["nome"].split()[0]

    print(f"\n{'─' * 62}")
    print(f"Olá, {nome_curto}! Sou seu assistente financeiro do Bradesco.")
    print(f"  · investimentos  · análise de gastos  · metas financeiras")
    print(f"Digite 'sair' para encerrar  |  'debug' para ver o contexto")
    print(f"{'─' * 62}\n")

    while True:
        try:
            entrada = input("Você: ").strip()
        except (KeyboardInterrupt, EOFError):
            print(f"\n\nAté logo, {nome_curto}!")
            break

        if not entrada:
            continue
        if entrada.lower() in ("sair", "exit", "quit", "q"):
            print(f"\nFoi um prazer ajudar, {nome_curto}! Até logo.")
            break

        # Comando debug inline
        if entrada.lower() == "debug":
            ult = historico[-2]["content"] if len(historico) >= 2 else "investimento"
            ctx = montar_contexto(classificar_intencao(ult), base)
            print("\n" + "─" * 40 + " CONTEXTO " + "─" * 40)
            print(ctx[:2500] + ("…" if len(ctx) > 2500 else ""))
            print("─" * 90 + "\n")
            continue

        turno += 1
        intencao = classificar_intencao(entrada)
        contexto = montar_contexto(intencao, base)

        if args.debug:
            print(f"\n  [debug] intenção={intencao} | ctx={len(contexto)} chars")

        print(f"\nBIA: ", end="", flush=True)
        try:
            if demo:
                bruta = resposta_demo(intencao, base)
            else:
                bruta = chamar_gemini_com_retry(client, types, system_prompt, historico, contexto, entrada)
        except Exception as e:
            # Fallback resiliente automático em caso de indisponibilidade da API do Gemini (Ex: Erro 503)
            bruta = resposta_demo(intencao, base)
            bruta = (
                "⚠️ [Nota de Estabilidade: A API do Gemini está temporariamente indisponível devido a alta demanda (Erro 503). "
                "Para garantir a continuidade do seu atendimento, a BIA gerou uma resposta offline imediata baseada nas taxas reais e dados de sua conta.]\n\n"
                + bruta
            )

        final, alertas = guardrail_anti_alucinacao(bruta, contexto)

        if alertas:
            print(f"[guardrail: {', '.join(alertas)}]")

        # Formatar para terminal (quebra de linha em 78 chars)
        for linha in final.split("\n"):
            for trecho in textwrap.wrap(linha, width=78) or [""]:
                print(trecho)
        print()

        historico.append({"role": "user",  "content": entrada})
        historico.append({"role": "model", "content": final})

        if args.debug:
            print(f"  [debug] turno={turno} alertas={len(alertas)}\n")


if __name__ == "__main__":
    main()
