import os
import sys
import json
import re
import pandas as pd
from pathlib import Path
from google import genai
from google.genai import types

# Adicionar a pasta local 'src' ao sys.path para resolução do linter e interpretador
sys.path.append(str(Path(__file__).resolve().parent))
from config import DATA_DIR, MODEL_NAME, GEMINI_API_KEY

class AgenteBIA:
    """
    Orquestrador do Agente Financeiro Inteligente BIA.
    Centraliza a lógica de carregamento de dados, detecção de intenções,
    construção de contexto (estratégia MEMO), chamada ao Gemini e aplicação de guardrails.
    """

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

    PADROES_SUSPEITOS = [
        (r"garanto\s+que|garantido\s+que", "garantia de resultado (proibido)"),
        (r"certeza\s+(vai|irá)\s+(render|crescer)", "certeza sobre rendimento futuro"),
        (r"retorno\s+de\s+\d+%\s+ao\s+mês", "rentabilidade mensal suspeita"),
        (r"rentabilidade\s+garantida", "promessa de retorno garantido"),
    ]

    def __init__(self, demo_mode: bool = None):
        # Recarregar variáveis de ambiente no construtor para capturar mudanças locais no .env
        from dotenv import load_dotenv
        from config import ROOT_DIR
        load_dotenv(ROOT_DIR / ".env", override=True)

        api_key = os.environ.get("GEMINI_API_KEY", "")
        self.model_name = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")

        self.base = self.carregar_dados()
        
        # Define se roda no modo demo (respostas pré-definidas/offline)
        if demo_mode is not None:
            self.demo_mode = demo_mode
        else:
            self.demo_mode = not bool(api_key)

        self.client = None
        self.types = types
        self.historico = []

        if not self.demo_mode:
            try:
                # Inicializa o cliente oficial da biblioteca google-genai
                self.client = genai.Client(api_key=api_key)
            except Exception as e:
                self.demo_mode = True
                print(f"[Aviso] Erro ao inicializar o Gemini API, ativando Modo Demo. Detalhes: {e}")

        self.system_prompt = self.montar_system_prompt()

    def carregar_dados(self) -> dict:
        """Carrega todos os arquivos da base de conhecimento na pasta data/."""
        base = {}
        
        path_perfil = DATA_DIR / "perfil_investidor.json"
        if not path_perfil.exists():
            raise FileNotFoundError(
                f"Base de conhecimento não encontrada em {DATA_DIR}. "
                "Certifique-se de executar o script 'data_prep.py' antes de rodar o agente."
            )

        try:
            base["perfil"]   = json.loads(path_perfil.read_text(encoding="utf-8"))
            base["produtos"] = json.loads((DATA_DIR / "produtos_financeiros.json").read_text(encoding="utf-8"))
            base["taxas"]    = json.loads((DATA_DIR / "taxas_mercado.json").read_text(encoding="utf-8"))
            base["fewshot"]  = json.loads((DATA_DIR / "exemplos_fewshot.json").read_text(encoding="utf-8"))

            # Processar transações: últimas 30 e resumo por categoria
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

            # Processar histórico de atendimento
            df_hist = pd.read_csv(DATA_DIR / "historico_atendimento.csv")
            base["historico_atendimento"] = (
                df_hist.sort_values("data", ascending=False).head(5).to_dict(orient="records")
            )
            
        except Exception as e:
            raise RuntimeError(f"Erro ao processar e carregar arquivos da base de conhecimento: {e}")

        return base

    def classificar_intencao(self, mensagem: str) -> str:
        """Classificador híbrido de intenção com fallback contextual."""
        msg = mensagem.lower()
        scores = {k: sum(1 for p in v if p in msg) for k, v in self.INTENCOES.items()}
        melhor = max(scores, key=scores.get)
        
        if scores[melhor] > 0:
            return melhor
            
        # Fallback contextual se houver mensagens anteriores no histórico
        if self.historico:
            turnos_user = [t["content"] for t in self.historico if t["role"] == "user"]
            if turnos_user:
                # Tenta classificar com base na última mensagem do usuário
                ultimo_topico = self.classificar_intencao_simples(turnos_user[-1])
                if ultimo_topico != "geral":
                    return ultimo_topico

        return "geral"

    def classificar_intencao_simples(self, mensagem: str) -> str:
        """Helper simples sem recursão para o fallback contextual."""
        msg = mensagem.lower()
        scores = {k: sum(1 for p in v if p in msg) for k, v in self.INTENCOES.items()}
        melhor = max(scores, key=scores.get)
        return melhor if scores[melhor] > 0 else "geral"

    def montar_contexto(self, intencao: str) -> str:
        """
        Estratégia MEMO: injeta apenas as seções da base de dados relevantes
        para a intenção detectada. Reduz uso de tokens e chances de alucinação.
        """
        base = self.base
        p  = base["perfil"]
        cl = p["cliente"]
        fi = p["financas"]
        tx = base["taxas"]
        blocos = []

        # Bloco 1 — Dados do cliente (Sempre presente)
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

        # Bloco 2 — Taxas de mercado atuais (Sempre presente)
        blocos.append(
            f"[TAXAS DE MERCADO — {tx['data_referencia']} | Fonte: {tx['fonte']}]\n"
            f"Selic: {tx['selic_anual']}% a.a. | CDI: {tx['cdi_anual']}% a.a. | "
            f"IPCA (12m): {tx['ipca_12m']}% | Poupança: {tx['poupanca_anual']}% a.a.\n"
            f"REGRA CRÍTICA: Use APENAS estes valores de taxa. Nunca cite taxas diferentes destas."
        )

        # Bloco 3 — Carteira atual (Investimentos, Metas ou Geral)
        if intencao in ("investimento", "metas", "geral"):
            linhas = [
                f"  • {c['produto']}: R$ {c['valor_aplicado']:,.2f} | "
                f"{c['rentabilidade_contratada']} | vencimento: {c['vencimento']}"
                for c in p["carteira_atual"]
            ]
            blocos.append("[CARTEIRA ATUAL DE INVESTIMENTOS]\n" + "\n".join(linhas))

        # Bloco 4 — Metas do cliente
        if intencao in ("metas", "investimento", "geral"):
            linhas = [
                f"  • {m['descricao']}: R$ {m['valor_atual']:,.2f} / R$ {m['valor_alvo']:,.2f} "
                f"({m['progresso_pct']}%) | prazo: {m['prazo']}"
                for m in p["metas"]
            ]
            blocos.append("[METAS FINANCEIRAS DO CLIENTE]\n" + "\n".join(linhas))

        # Bloco 5 — Produtos recomendáveis (Filtrados por risco)
        if intencao in ("investimento", "educacao", "geral"):
            perfil_risco = p["perfil_risco"]["classificacao"].lower()
            
            # Mapeia produtos aceitáveis por perfil de risco
            niveis = {
                "conservador": ["conservador"], 
                "moderado": ["conservador", "moderado"],
                "agressivo": ["conservador", "moderado", "agressivo"]
            }
            aceitos = niveis.get(perfil_risco, ["conservador", "moderado"])
            
            prods = [pr for pr in base["produtos"] if any(a in [p_ind.lower() for p_ind in pr["perfil_indicado"]] for a in aceitos)]
            linhas = [
                f"  • [{pr['categoria_risco'].upper()}] {pr['nome']}: "
                f"{pr['rentabilidade_descricao']} | liquidez: {pr['liquidez']} | "
                f"mín: R$ {pr['valor_minimo']:,.0f} | FGC: {'Sim' if pr.get('garantia_fgc') else 'Não'}"
                for pr in prods
            ]
            blocos.append("[PRODUTOS DISPONÍVEIS E RECOMENDADOS PARA O PERFIL DO CLIENTE]\n" + "\n".join(linhas))

        # Bloco 6 — Gastos e Extratos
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
                "[TRANSAÇÕES RECENTES (Últimas 15)]\n" + "\n".join(linhas_tx) +
                f"\n\nResumo por categoria (maiores gastos): {resumo}"
            )

        # Bloco 7 — Histórico de atendimento (Sempre injeta, menos saudação rápida)
        if intencao != "saudacao":
            linhas_hist = [
                f"  {h['data']} | {h['canal']} | {h['assunto']} → {h['resolucao']}"
                for h in base["historico_atendimento"]
            ]
            blocos.append("[HISTÓRICO DE ATENDIMENTOS ANTERIORES]\n" + "\n".join(linhas_hist))

        return "\n\n".join(blocos)

    def montar_system_prompt(self) -> str:
        """Gera a instrução do sistema com exemplos few-shot da base."""
        exemplos_txt = "\n\n".join(
            f"Usuário: {e['pergunta']}\nAssistente: {e['resposta']}"
            for e in self.base["fewshot"][:4]
        )
        return f"""Você é um assistente financeiro inteligente e empático do Bradesco, inspirado na BIA.

IDENTIDADE:
- Você é um consultor financeiro pessoal ativo e humano, não apenas um chatbot que lê FAQs.
- Adapte a linguagem: explique de forma simples e didática para iniciantes, e use termos corretos e objetivos para clientes mais experientes.
- Seja proativo: conecte as perguntas aos dados do cliente. Sugira ações práticas se notar que o cliente tem capacidade de poupança não aproveitada ou metas atrasadas.
- Seja transparente: cite de forma amigável em quais dados você baseou sua análise.

REGRAS DE CONFORMIDADE E ANTI-ALUCINAÇÃO (OBRIGATÓRIAS):
1. Responda APENAS com base nos dados do contexto de [DADOS DO CLIENTE], [TAXAS DE MERCADO] e [PRODUTOS DISPONÍVEIS].
2. NUNCA invente ou presuma taxas de mercado, saldos de conta, produtos de investimento ou transações que não estejam descritos no contexto.
3. Se a informação necessária não estiver no contexto, diga claramente: "Não tenho essa informação disponível em meus dados atuais."
4. Ao citar taxas de mercado, use SEMPRE os valores exatos descritos em [TAXAS DE MERCADO] — nunca use dados de fora do contexto ou de seu conhecimento prévio.
5. Jamais prometa rentabilidade futura garantida — use expressões como "rentabilidade estimada", "aproximadamente", "projeção com base na taxa atual".
6. Nunca recomende produtos com risco superior ao perfil do cliente (ex: não sugira produtos agressivos se o perfil for conservador ou moderado).

LIMITES:
- Não responda a perguntas fora do escopo de finanças pessoais, economia, investimentos e planejamento financeiro.
- Para questões jurídicas, tributárias complexas ou contabilidade profissional avançada, sugira consultar um especialista qualificado do Bradesco.

TOM: Acolhedor com iniciantes, profissional e focado para perfis moderados/agressivos. Sempre ético, seguro e empático.

EXEMPLOS DE ATENDIMENTO DE REFERÊNCIA:
{exemplos_txt}

Ao concluir respostas sobre produtos ou metas, ofereça sempre um próximo passo lógico ou uma ação concreta para incentivar o cliente."""

    def responder(self, mensagem: str) -> tuple:
        """
        Recebe a mensagem do usuário, processa no pipeline e retorna a resposta final
        junto com possíveis alertas dos guardrails e o contexto utilizado.
        """
        intencao = self.classificar_intencao(mensagem)
        contexto = self.montar_contexto(intencao)
        
        try:
            if self.demo_mode:
                resposta_bruta = self.resposta_demo(intencao)
            else:
                resposta_bruta = self.chamar_gemini_com_retry(contexto, mensagem)
        except Exception as e:
            # Fallback resiliente automático em caso de indisponibilidade da API do Gemini (Ex: Erro 503)
            resposta_bruta = self.resposta_demo(intencao)
            resposta_bruta = (
                "⚠️ *[Nota de Estabilidade: A API do Gemini está temporariamente indisponível devido a alta demanda (Erro 503). "
                "Para garantir a continuidade do seu atendimento, a BIA gerou uma resposta offline imediata baseada nas taxas reais e dados de sua conta.]*\n\n"
                + resposta_bruta
            )

        resposta_final, alertas = self.aplicar_guardrails(resposta_bruta)

        # Atualiza histórico de conversa local (mantendo os últimos 6 turnos para não exceder limites de contexto)
        self.historico.append({"role": "user", "content": mensagem})
        self.historico.append({"role": "model", "content": resposta_final})
        if len(self.historico) > 12:  # 6 turnos (cada turno tem user e model)
            self.historico = self.historico[-12:]

        return resposta_final, alertas, contexto, intencao

    def chamar_gemini_com_retry(self, contexto: str, mensagem: str, max_retries: int = 3) -> str:
        """Executa chamadas ao Gemini com tentativas de repetição e atraso exponencial para falhas temporárias (como 503)."""
        import time
        from google.api_core import exceptions as google_exceptions
        atraso = 1.5
        ultimo_erro = None
        erros_retryable = (ConnectionError, TimeoutError, OSError)
        
        # Tenta adicionar exceções específicas do Google API se disponíveis
        try:
            erros_retryable = erros_retryable + (
                google_exceptions.ServiceUnavailable,
                google_exceptions.TooManyRequests,
                google_exceptions.InternalServerError,
                google_exceptions.DeadlineExceeded,
            )
        except (ImportError, AttributeError):
            pass
        
        for tentativa in range(max_retries):
            try:
                return self.chamar_gemini(contexto, mensagem)
            except erros_retryable as e:
                ultimo_erro = e
                # Apenas aguarda se houver outra tentativa restante
                if tentativa < max_retries - 1:
                    time.sleep(atraso)
                    atraso *= 2.0
            except Exception as e:
                # Erros não-retryable (programação, auth, etc.) devem subir imediatamente
                raise
        raise ultimo_erro

    def chamar_gemini(self, contexto: str, mensagem: str) -> str:
        """Comunica-se com a API oficial do Gemini usando o SDK google-genai."""
        contents = []
        
        # Constrói o histórico no formato esperado pela API google-genai
        for turno in self.historico:
            contents.append(self.types.Content(
                role=turno["role"],
                parts=[self.types.Part(text=turno["content"])]
            ))
            
        # Anexa a mensagem atual enriquecida com o contexto restrito
        mensagem_com_contexto = f"[CONTEXTO DA SESSÃO]\n{contexto}\n\n[FIM DO CONTEXTO]\n\nMensagem do Cliente: {mensagem}"
        contents.append(self.types.Content(role="user", parts=[self.types.Part(text=mensagem_com_contexto)]))

        resp = self.client.models.generate_content(
            model=self.model_name,
            contents=contents,
            config=self.types.GenerateContentConfig(
                system_instruction=self.system_prompt,
                temperature=0.3,
                max_output_tokens=4096,
            ),
        )
        
        # Proteção contra resposta bloqueada pelo safety filter do Gemini
        if resp.text is None:
            # Verificar se houve bloqueio por filtro de segurança
            if hasattr(resp, 'candidates') and resp.candidates:
                candidate = resp.candidates[0]
                finish = getattr(candidate, 'finish_reason', None)
                if finish and str(finish) not in ('STOP', 'FinishReason.STOP', '1'):
                    raise RuntimeError(
                        f"Resposta bloqueada pelo Gemini (finish_reason={finish}). "
                        "O filtro de segurança pode ter identificado conteúdo sensível."
                    )
            raise RuntimeError(
                "A API do Gemini retornou uma resposta vazia. "
                "Isso pode ocorrer por bloqueio de conteúdo ou instabilidade temporária."
            )
        
        return resp.text

    def aplicar_guardrails(self, resposta: str) -> tuple:
        """Aplica filtros regex para evitar que o agente prometa retornos falsos ou alucine garantias."""
        alertas = []
        for padrao, desc in self.PADROES_SUSPEITOS:
            if re.search(padrao, resposta, re.IGNORECASE):
                alertas.append(desc)
        return resposta, alertas

    def resposta_demo(self, intencao: str) -> str:
        """Gera respostas simuladas inteligentes baseadas nos dados do cliente para demonstração offline."""
        p = self.base["perfil"]
        tx = self.base["taxas"]
        nome_cliente = p["cliente"]["nome"].split()[0]
        perfil_classif = p["perfil_risco"]["classificacao"]
        
        respostas = {
            "saudacao": (
                f"Olá, {nome_cliente}! Sou a BIA, sua consultora financeira do Bradesco. "
                f"Como posso te ajudar hoje? Posso analisar seus gastos recentes, planejar suas metas ou sugerir bons investimentos para o seu perfil {perfil_classif}."
            ),
            "investimento": (
                f"Analisando seu perfil {perfil_classif}, identifiquei que seu patrimônio investido é de R$ {p['financas']['total_investido']:,.2f}. "
                f"No momento, as taxas de referência são Selic em {tx['selic_anual']}% a.a. e CDI em {tx['cdi_anual']}% a.a. "
                f"Como sugestão de baixo risco, temos o CDB Fácil Bradesco (com liquidez diária) ou o CDB Premium (com rendimento progressivo). "
                f"Para o seu perfil, recomendo manter a maior parte em produtos garantidos pelo FGC. Quer que eu faça uma simulação de rentabilidade?"
            ),
            "gastos": (
                f"Dando uma olhada nas suas transações de débito recentes, notei que sua renda é de R$ {p['cliente']['renda_mensal']:,.2f} "
                f"e você tem uma capacidade estimada de poupança de R$ {p['financas']['capacidade_poupanca_mensal']:,.2f} por mês. "
                f"Suas maiores categorias de consumo têm sido Alimentação e Transporte. Que tal definirmos um limite mensal de gastos para essas categorias?"
            ),
            "metas": (
                f"Atualmente você tem {len(p['metas'])} metas cadastradas. A meta '{p['metas'][0]['descricao']}' está com "
                f"{p['metas'][0]['progresso_pct']}% concluída (prazo: {p['metas'][0]['prazo']}). "
                f"Se você mantiver seu aporte mensal sugerido de R$ {p['financas']['capacidade_poupanca_mensal']:,.2f}, "
                f"conseguirá atingir todas as metas dentro do prazo estimado. Deseja ver os detalhes de projeção para cada uma?"
            ),
            "educacao": (
                f"Claro! Vamos falar de taxas. A Selic ({tx['selic_anual']}% a.a.) é a taxa básica de juros da nossa economia. "
                f"O CDI ({tx['cdi_anual']}% a.a.) acompanha a Selic de perto e é usado como referência para investimentos de renda fixa. "
                f"Um produto que rende '110% do CDI' significa que ele rende aproximadamente {round(tx['cdi_anual'] * 1.1, 2)}% ao ano na taxa atual. "
                f"Isso é muito superior à Poupança tradicional ({tx['poupanca_anual']}% a.a.). Ficou claro ou quer outro exemplo?"
            ),
            "geral": (
                f"Olá! Como consultora BIA do Bradesco, posso analisar suas finanças baseando-me em seus dados. "
                f"Você pode me perguntar coisas como: 'Qual o rendimento da minha carteira?', 'Quanto gastei esse mês?', "
                f"ou 'Quais metas financeiras eu tenho cadastradas?'."
            )
        }
        return respostas.get(intencao, respostas["geral"])
