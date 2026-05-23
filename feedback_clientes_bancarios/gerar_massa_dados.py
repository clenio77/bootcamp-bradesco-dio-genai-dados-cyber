import csv
import random
from datetime import datetime, timedelta

# Listas de dados para geração sintética realista
canais = ["App", "Chat", "Telefone"]
perfis = ["PF", "PJ"]
produtos = ["Pix", "Conta Corrente", "Cartão de Crédito", "Empréstimo", "Investimentos"]

# Modelos de comentários por categoria e produto
comentarios_bugs = {
    "Pix": [
        "O aplicativo fecha sozinho quando tento fazer Pix acima de R$ 1.000.",
        "Dá erro de timeout na tela de confirmação do Pix e o dinheiro sai da conta mas demora a chegar.",
        "Não consigo ler o QR Code do Pix de jeito nenhum pela câmera do app.",
        "O Pix de PJ com chave CNPJ trava o aplicativo inteiro e preciso reiniciar."
    ],
    "Conta Corrente": [
        "Saldo sumiu da tela inicial após a atualização do sistema.",
        "O extrato não carrega, fica apenas um círculo girando infinitamente.",
        "Erro de login 'Conexão falhou' mesmo com internet funcionando perfeitamente.",
        "O aplicativo diz que minha senha está incorreta, mas é a mesma de sempre."
    ],
    "Cartão de Crédito": [
        "Não consigo ver a fatura atual do cartão, a tela fica em branco.",
        "Erro ao tentar gerar o cartão virtual temporário, diz 'serviço indisponível'.",
        "O limite disponível no app está diferente do valor correto contratado.",
        "Botão para contestar compra não funciona, clico e nada acontece."
    ],
    "Empréstimo": [
        "A tela de simulação de crédito trava na hora de selecionar as parcelas.",
        "Dá erro interno do servidor ao aceitar os termos do contrato de crédito.",
        "O aplicativo não carrega os boletos para adiantamento de parcelas do empréstimo."
    ],
    "Investimentos": [
        "Gráfico de rendimentos está bugado, mostrando valores zerados.",
        "Erro ao tentar resgatar o valor do CDB de liquidez diária, diz 'tente mais tarde'.",
        "O app trava toda vez que entro na aba de ações da Bolsa."
    ]
}

comentarios_reclamacoes = {
    "Pix": [
        "Limite diário de Pix é muito baixo e o processo de aumento demora mais de 24h para aprovar.",
        "Pix demorou mais de 2 horas para cair na conta do favorecido hoje.",
        "Taxa de Pix para cliente PJ é abusiva em comparação com outros bancos."
    ],
    "Conta Corrente": [
        "A fila de espera do chat está demorando mais de 50 minutos para um atendente humano responder.",
        "O call center telefônico transfere a ligação várias vezes e ninguém resolve o problema de bloqueio.",
        "Tarifa de manutenção de conta PJ subiu sem nenhum aviso prévio.",
        "O assistente virtual do chat é muito burro, não entende termos simples e não passa para um humano."
    ],
    "Cartão de Crédito": [
        "Cobrança de anuidade indevida em um cartão que deveria ser gratuito.",
        "Demora de mais de uma semana para analisarem meu pedido de aumento de limite.",
        "Fui tentar resolver uma compra duplicada no call center e desisti após 40 minutos de espera."
    ],
    "Empréstimo": [
        "Taxa de juros do empréstimo pessoal oferecida no app está muito mais alta que a dos concorrentes.",
        "Falta de transparência no custo efetivo total (CET) da simulação de financiamento."
    ],
    "Investimentos": [
        "O suporte do chat para investimentos PJ é péssimo, os atendentes não sabem tirar dúvidas de fundos.",
        "Demora excessiva para atualizar o saldo na conta após o resgate de um investimento de renda fixa."
    ]
}

comentarios_duvidas = {
    "Pix": [
        "Como faço para agendar um Pix recorrente para o início do mês?",
        "Qual o limite máximo que posso transferir por Pix durante o período noturno?"
    ],
    "Conta Corrente": [
        "Quais são os documentos necessários para atualizar o cadastro de conta PJ?",
        "Como faço para exportar o extrato bancário no formato OFX para contabilidade?"
    ],
    "Cartão de Crédito": [
        "Como funciona o parcelamento da fatura do cartão e qual a taxa cobrada?",
        "Consigo alterar a data de vencimento da minha fatura diretamente pelo app?"
    ],
    "Empréstimo": [
        "Quais as garantias necessárias para contratar a linha de capital de giro PJ?",
        "Como funciona a portabilidade de crédito de outro banco para cá?"
    ],
    "Investimentos": [
        "Qual a diferença prática de rendimento entre o CDB e a LCI oferecidos no app?",
        "Qual é o prazo de carência para resgate do fundo de investimento de renda fixa?"
    ]
}

comentarios_elogios = {
    "Pix": [
        "A funcionalidade de Pix Copia e Cola é excelente e muito rápida.",
        "Gostei muito do design da tela de transferência Pix, ficou bem intuitivo."
    ],
    "Conta Corrente": [
        "Abertura de conta digital muito rápida, fiz tudo pelo celular em 5 minutos.",
        "O extrato unificado ajuda muito a controlar as contas da minha empresa."
    ],
    "Cartão de Crédito": [
        "Liberação de limite extra temporário me ajudou muito na última viagem.",
        "Melhor cartão de crédito digital que já usei, sem burocracia nenhuma."
    ],
    "Empréstimo": [
        "Crédito caiu na conta na mesma hora após a contratação rápida pelo aplicativo.",
        "Taxas justas e ótimo parcelamento para empréstimo de capital de giro."
    ],
    "Investimentos": [
        "Plataforma de investimentos muito simples e educativa para quem está começando.",
        "O resgate programado funciona perfeitamente."
    ]
}

def gerar_dados(quantidade=100):
    dados = []
    data_fim = datetime.now()
    data_inicio = data_fim - timedelta(days=90) # Últimos 3 meses
    
    for i in range(1, quantidade + 1):
        # 1. Gerar data aleatória nos últimos 3 meses
        tempo_decorrido = random.random() * (data_fim - data_inicio).total_seconds()
        data_registro = data_inicio + timedelta(seconds=tempo_decorrido)
        data_str = data_registro.strftime("%Y-%m-%d")
        
        # 2. Perfil, Produto e Canal aleatórios
        perfil = random.choice(perfis)
        produto = random.choice(produtos)
        canal = random.choice(canais)
        
        # 3. Categorização e Notas coerentes
        # Ponderação: 45% Reclamação, 30% Bug, 15% Dúvida, 10% Elogio (simulando aumento de reclamações)
        categoria = random.choices(
            ["Reclamação", "Bug", "Dúvida", "Elogio"],
            weights=[45, 30, 15, 10],
            k=1
        )[0]
        
        if categoria == "Bug":
            nota = random.choices([1, 2, 3], weights=[70, 25, 5], k=1)[0]
            comentario = random.choice(comentarios_bugs[produto])
        elif categoria == "Reclamação":
            # Reclamações de atendimento costumam vir via Chat ou Telefone
            nota = random.choices([1, 2, 3], weights=[60, 30, 10], k=1)[0]
            comentario = random.choice(comentarios_reclamacoes[produto])
        elif categoria == "Dúvida":
            # Dúvidas costumam ter notas intermediárias (3 ou 4)
            nota = random.choices([3, 4, 5], weights=[40, 50, 10], k=1)[0]
            comentario = random.choice(comentarios_duvidas[produto])
        else: # Elogio
            nota = random.choices([4, 5], weights=[20, 80], k=1)[0]
            comentario = random.choice(comentarios_elogios[produto])
            
        dados.append([i, data_str, perfil, produto, canal, nota, categoria, comentario])
        
    # Ordenar por data
    dados.sort(key=lambda x: x[1])
    
    # Ajustar IDs após ordenação
    for idx, registro in enumerate(dados):
        registro[0] = idx + 1
        
    return dados

def salvar_csv(dados, nome_arquivo):
    headers = ["ID", "Data", "Perfil", "Produto", "Canal", "Nota", "Categoria", "Comentario"]
    with open(nome_arquivo, mode="w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(headers)
        writer.writerows(dados)

if __name__ == "__main__":
    quantidade_linhas = 100
    dados_gerados = gerar_dados(quantidade_linhas)
    salvar_csv(dados_gerados, "feedbacks_clientes_grande.csv")
    print(f"Sucesso! Gerados {quantidade_linhas} registros em 'feedbacks_clientes_grande.csv'.")
