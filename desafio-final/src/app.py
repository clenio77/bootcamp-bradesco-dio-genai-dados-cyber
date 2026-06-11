import streamlit as st
import pandas as pd
import sys
from pathlib import Path

# Garantir que a pasta raiz e a pasta local 'src' estejam no path para as importações
sys.path.append(str(Path(__file__).resolve().parent.parent))
sys.path.append(str(Path(__file__).resolve().parent))

from agente import AgenteBIA
from config import GEMINI_API_KEY

# ────────────────────────────────────────────────────────
# 1. CONFIGURAÇÃO DA PÁGINA E DESIGN SYSTEM (CSS)
# ────────────────────────────────────────────────────────
st.set_page_config(
    page_title="BIA — Agente Financeiro Inteligente",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Estilização CSS Premium Customizada (Bradesco Cherry + Dark Mode)
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&display=swap');
    
    /* Global Styles */
    html, body, [class*="css"] {
        font-family: 'Outfit', sans-serif;
    }
    
    /* Sidebar styling */
    section[data-testid="stSidebar"] {
        background-color: #111318 !important;
        border-right: 1px solid #22252e;
    }
    section[data-testid="stSidebar"] .stMarkdown h2 {
        color: #ffffff;
        font-weight: 600;
        letter-spacing: -0.5px;
    }
    
    /* Header Card styles */
    .header-card {
        background: linear-gradient(135deg, #cc092f 0%, #7d0016 100%);
        border-radius: 16px;
        padding: 30px;
        color: white;
        margin-bottom: 25px;
        box-shadow: 0 8px 32px 0 rgba(204, 9, 47, 0.15);
    }
    .header-card h1 {
        font-size: 2.2rem;
        font-weight: 700;
        margin: 0;
        color: white !important;
        letter-spacing: -1px;
    }
    .header-card p {
        font-size: 1.1rem;
        opacity: 0.9;
        margin: 10px 0 0 0;
    }
    
    /* Elegant Info Cards */
    .info-card {
        background-color: #1c1f26;
        border: 1px solid #2b2f3a;
        border-radius: 12px;
        padding: 15px;
        margin-bottom: 12px;
        transition: all 0.3s ease;
    }
    .info-card:hover {
        transform: translateY(-2px);
        border-color: #cc092f;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.2);
    }
    
    /* Glassmorphism for KPI metrics */
    .kpi-container {
        display: flex;
        justify-content: space-between;
        gap: 10px;
        margin-bottom: 15px;
    }
    .kpi-card {
        flex: 1;
        background: rgba(28, 31, 38, 0.6);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.05);
        border-radius: 10px;
        padding: 12px;
        text-align: center;
    }
    .kpi-value {
        font-size: 1.3rem;
        font-weight: 700;
        color: #ff2e59;
    }
    .kpi-label {
        font-size: 0.75rem;
        color: #8c96a8;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        margin-top: 4px;
    }
    
    /* Quick Action Buttons */
    .stButton > button {
        background-color: #1c1f26 !important;
        color: #e2e8f0 !important;
        border: 1px solid #2b2f3a !important;
        border-radius: 8px !important;
        padding: 8px 16px !important;
        font-weight: 500 !important;
        transition: all 0.2s ease !important;
        width: 100%;
        text-align: left;
    }
    .stButton > button:hover {
        border-color: #cc092f !important;
        color: #ff2e59 !important;
        background-color: #22252e !important;
        box-shadow: 0 4px 12px rgba(204, 9, 47, 0.1);
    }
    
    /* Chat message styles */
    .stChatMessage {
        background-color: #171920 !important;
        border-radius: 12px !important;
        border: 1px solid #2b2f3a !important;
        padding: 12px !important;
        margin-bottom: 12px !important;
        color: #f8fafc !important;
    }
    
    /* Garantir contraste do texto em qualquer modo do navegador */
    .stChatMessage [data-testid="stMarkdownContainer"] p,
    .stChatMessage [data-testid="stMarkdownContainer"] li,
    .stChatMessage [data-testid="stMarkdownContainer"] span,
    .stChatMessage p,
    .stChatMessage span,
    .stChatMessage div {
        color: #f8fafc !important;
    }
    
    /* Destacar mensagens da BIA com uma sutil borda Bradesco */
    .stChatMessage[data-testid="stChatMessageAssistant"] {
        border-left: 4px solid #cc092f !important;
        background-color: #1a1c24 !important;
    }
    
    /* Adjust input area position */
    .stChatInput {
        border-radius: 12px !important;
    }
</style>
""", unsafe_allow_html=True)


# ────────────────────────────────────────────────────────
# 2. INICIALIZAÇÃO DO AGENTE BIA E ESTADO DO CHAT
# ────────────────────────────────────────────────────────
import os
from dotenv import load_dotenv
from config import ROOT_DIR

# Forçar recarregamento das variáveis de ambiente a cada rerun do Streamlit para detectar alterações no .env
load_dotenv(ROOT_DIR / ".env", override=True)
api_key_atual = os.environ.get("GEMINI_API_KEY", "")
model_atual = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")

# Reinicializar o orquestrador dinamicamente se a chave ou o modelo mudaram no arquivo .env
if ("agente" not in st.session_state or 
    st.session_state.get("api_key_antiga") != api_key_atual or 
    st.session_state.get("model_antigo") != model_atual):
    with st.spinner("Inicializando consultoria financeira BIA com configurações do .env..."):
        try:
            st.session_state.agente = AgenteBIA()
            st.session_state.api_key_antiga = api_key_atual
            st.session_state.model_antigo = model_atual
        except Exception as e:
            st.error(f"Erro crítico ao carregar dados do agente: {e}")
            st.stop()

agente = st.session_state.agente
base = agente.base
p = base["perfil"]
cl = p["cliente"]
fi = p["financas"]
tx = base["taxas"]

if "chat_history" not in st.session_state:
    st.session_state.chat_history = [
        {"role": "assistant", "content": f"Olá, {cl['nome'].split()[0]}! Sou a BIA, sua consultora financeira inteligência do Bradesco. Em que posso te ajudar hoje?"}
    ]

# ────────────────────────────────────────────────────────
# 3. SIDEBAR — PERFIL DO CLIENTE & TAXAS DO MERCADO
# ────────────────────────────────────────────────────────
with st.sidebar:
    st.image("https://upload.wikimedia.org/wikipedia/commons/8/83/Bradesco_logo.svg", width=50)
    st.markdown("## Perfil do Cliente")
    
    # Informações gerais
    st.markdown(f"""
    <div class="info-card">
        <div style="font-weight: 600; color: #fff; font-size: 1.1rem;">{cl['nome']}</div>
        <div style="font-size: 0.85rem; color: #ff2e59; font-weight: 500;">Segmento: {cl['segmento']}</div>
        <div style="font-size: 0.85rem; color: #8c96a8; margin-top: 8px;">Idade: {cl['idade']} anos | {cl['cidade']}/{cl['estado']}</div>
        <div style="font-size: 0.85rem; color: #8c96a8;">Renda Mensal: R$ {cl['renda_mensal']:,.2f}</div>
    </div>
    """, unsafe_allow_html=True)
    
    # Patrimônio e Risco
    perfil_risco = p["perfil_risco"]["classificacao"]
    perfil_score = p["perfil_risco"]["score"]
    
    st.markdown(f"""
    <div class="info-card">
        <div style="font-size: 0.8rem; color: #8c96a8; text-transform: uppercase;">Patrimônio Total</div>
        <div style="font-size: 1.5rem; font-weight: 700; color: #ffffff;">R$ {fi['patrimonio_total']:,.2f}</div>
        <div style="display: flex; justify-content: space-between; font-size: 0.8rem; color: #8c96a8; margin-top: 8px;">
            <span>CC: R$ {fi['saldo_conta_corrente']:,.0f}</span>
            <span>Poup: R$ {fi['saldo_poupanca']:,.0f}</span>
            <span>Inv: R$ {fi['total_investido']:,.0f}</span>
        </div>
        <hr style="border-color: #22252e; margin: 10px 0 8px 0;">
        <div style="font-size: 0.8rem; color: #8c96a8; text-transform: uppercase;">Perfil de Risco</div>
        <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 4px;">
            <span style="font-weight: 600; color: #ff2e59;">{perfil_risco}</span>
            <span style="font-size: 0.85rem; color: #ffffff;">Score: {perfil_score}/100</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Taxas de Mercado (KPIs Glassmorphism)
    st.markdown("## Indicadores de Mercado")
    st.markdown(f"""
    <div class="kpi-container">
        <div class="kpi-card">
            <div class="kpi-value">{tx['selic_anual']}%</div>
            <div class="kpi-label">Selic</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-value">{tx['cdi_anual']}%</div>
            <div class="kpi-label">CDI</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-value">{tx['ipca_12m']}%</div>
            <div class="kpi-label">IPCA</div>
        </div>
    </div>
    <div style="font-size: 0.7rem; color: #5a6578; text-align: center; margin-bottom: 15px;">
        Referência: {tx['data_referencia']} | Fonte: {tx['fonte']}
    </div>
    """, unsafe_allow_html=True)

    # Metas Financeiras com progresso visual
    st.markdown("## Metas Ativas")
    for m in p["metas"]:
        progresso = m["progresso_pct"] / 100.0
        st.markdown(f"""
        <div style="font-size: 0.85rem; color: #e2e8f0; display: flex; justify-content: space-between; margin-bottom: 2px;">
            <span>{m['descricao']}</span>
            <span style="color: #ff2e59; font-weight: 600;">{m['progresso_pct']}%</span>
        </div>
        """, unsafe_allow_html=True)
        st.progress(min(max(progresso, 0.0), 1.0))
        st.markdown(f"""
        <div style="font-size: 0.75rem; color: #8c96a8; display: flex; justify-content: space-between; margin-top: -8px; margin-bottom: 8px;">
            <span>R$ {m['valor_atual']:,.0f} / R$ {m['valor_alvo']:,.0f}</span>
            <span>Prazo: {m['prazo']}</span>
        </div>
        """, unsafe_allow_html=True)

    # Status de Execução do Agente
    st.markdown("---")
    if agente.demo_mode:
        st.info("🤖 **Modo Demo Ativo** (offline, respostas simuladas)")
    else:
        st.success(f"⚡ **Conectado ao Gemini** (Modelo: {agente.model_name})")


# ────────────────────────────────────────────────────────
# 4. ÁREA PRINCIPAL — CHAT E DASHBOARD DINÂMICO
# ────────────────────────────────────────────────────────

# Header Banner
st.markdown(f"""
<div class="header-card">
    <h1>BIA — Consultoria Financeira Personalizada</h1>
    <p>Olá, {cl['nome']}. Analisamos seu patrimônio de R$ {fi['patrimonio_total']:,.2f} com base no seu perfil <b>{perfil_risco.lower()}</b> para otimizar suas metas.</p>
</div>
""", unsafe_allow_html=True)

# Container das mensagens de chat anteriores
for msg in st.session_state.chat_history:
    avatar = "🤖" if msg["role"] == "assistant" else "👤"
    with st.chat_message(msg["role"], avatar=avatar):
        st.write(msg["content"])

# Sugestões Rápidas (Quick Actions)
st.markdown("<h4 style='color: #a3aab9; font-size: 0.95rem; margin-top: 20px; margin-bottom: 10px;'>Ações Rápidas Sugeridas:</h4>", unsafe_allow_html=True)
col1, col2, col3, col4 = st.columns(4)

sugestao = None
with col1:
    if st.button("📊 Analisar meus gastos recentes"):
        sugestao = "Pode fazer um resumo das minhas transações recentes e gastos?"
with col2:
    if st.button("📈 Sugestões de Investimento"):
        sugestao = "Quais produtos de investimento são recomendados para o meu perfil?"
with col3:
    if st.button("🎯 Verificar minhas Metas"):
        sugestao = "Como está o andamento das minhas metas financeiras? Vou conseguir atingi-las?"
with col4:
    if st.button("📚 O que é a Taxa Selic e CDI?"):
        sugestao = "Explique de forma simples a relação entre a Selic e o CDI."

# Processamento da entrada do usuário (seja via chat input ou via botão de sugestão)
entrada_usuario = st.chat_input("Pergunte algo à BIA (ex: 'onde posso investir meu saldo?')")

# Tratar clique em sugestão rápida
if sugestao and not entrada_usuario:
    entrada_usuario = sugestao

if entrada_usuario:
    # Mostra a mensagem do usuário no chat imediatamente
    st.session_state.chat_history.append({"role": "user", "content": entrada_usuario})
    with st.chat_message("user", avatar="👤"):
        st.write(entrada_usuario)

    # Chama o agente para responder
    with st.spinner("BIA está analisando seus dados e preparando a resposta..."):
        resposta, alertas, contexto, intencao = agente.responder(entrada_usuario)

    # Exibe alertas dos guardrails se ativados (compliance)
    if alertas:
        st.warning(f"⚠️ **Compliance Financeiro**: Detectado potencial comportamento irregular na resposta original ({', '.join(alertas)}). A resposta foi ajustada para conformidade.")

    # Se a intenção for de gastos ou metas, podemos injetar uma exibição visual dinâmica no chat!
    # Isso enriquece drasticamente a experiência do usuário de forma premium (Diretriz "Rich Aesthetics").
    extensao_visual = None
    if intencao == "gastos":
        # Cria um mini DataFrame de gastos para mostrar no chat
        df_gastos = pd.DataFrame.from_dict(base["resumo_gastos"], orient='index')
        if not df_gastos.empty:
            df_gastos = df_gastos.reset_index().rename(columns={"index": "Categoria", "total_R$": "Total (R$)", "qtd": "Transações"})
            extensao_visual = df_gastos
    elif intencao == "investimento":
        # Cria um DataFrame dos investimentos atuais
        df_inv = pd.DataFrame(p["carteira_atual"])
        if not df_inv.empty:
            df_inv = df_inv.rename(columns={"produto": "Produto", "valor_aplicado": "Valor Aplicado (R$)", "rentabilidade_contratada": "Rentabilidade", "vencimento": "Vencimento"})
            extensao_visual = df_inv

    # Mostra a resposta da BIA
    st.session_state.chat_history.append({"role": "assistant", "content": resposta})
    with st.chat_message("assistant", avatar="🤖"):
        st.write(resposta)
        
        # Mostra tabelas/gráficos adicionais para wow factor!
        if extensao_visual is not None:
            st.markdown("##### 📊 Dados Consolidados da sua Análise:")
            if intencao == "gastos":
                st.dataframe(extensao_visual, hide_index=True, width="stretch")
                st.bar_chart(data=extensao_visual, x="Categoria", y="Total (R$)", color="#ff2e59")
            elif intencao == "investimento":
                st.dataframe(extensao_visual, hide_index=True, width="stretch")

    # Recarrega a página para exibir no fluxo do chat corretamente
    st.rerun()

# Rodapé de compliance e segurança
st.markdown("---")
st.markdown(
    "<div style='font-size: 0.75rem; color: #5a6578; text-align: center;'>"
    "A BIA é um agente virtual de orientação financeira. As análises são baseadas nas suas informações históricas fornecidas "
    "e não constituem garantia de rentabilidade futura. Transações protegidas de acordo com as normas do Banco Central do Brasil."
    "</div>", 
    unsafe_allow_html=True
)
