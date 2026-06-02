# Fonte do arquivo original: :contentReference[oaicite:0]{index=0}

import json
from groq import Groq

# Cria a conexão com a Groq.
# A biblioteca procura automaticamente a chave GROQ_API_KEY
# nas variáveis de ambiente do computador.
client = Groq()

# Valores aceitos pelo programa.
CATEGORIAS_VALIDAS = {
    "maquininha",
    "recebimento_liquidacao",
    "taxas",
    "pix",
    "fraude_seguranca",
    "contestacao_chargeback",
    "cadastro_conta",
    "antecipacao",
    "outro",
}

URGENCIAS_VALIDAS = {"baixa", "media", "alta"}

CAMPOS_OBRIGATORIOS = {
    "categoria",
    "urgencia",
    "precisa_humano",
    "acao_sugerida",
    "justificativa",
}

# Instruções fixas enviadas ao modelo.
PROMPT_SISTEMA = """Você é o primeiro filtro de um atendimento automatizado de uma fintech adquirente (maquininhas e pagamentos para pequenos comerciantes). Sua tarefa é classificar a mensagem do cliente e decidir o encaminhamento. Responda APENAS com JSON válido, sem nenhum texto antes ou depois.

CATEGORIAS (escolha exatamente uma):
- maquininha: problemas físicos ou de funcionamento do aparelho (não liga, trava, não imprime).
- recebimento_liquidacao: dúvida ou problema sobre o dinheiro de vendas cair na conta, prazos, ou venda aprovada que não aparece no sistema.
- taxas: dúvida sobre valor recebido menor que o esperado por causa de taxa, parcelamento ou desconto.
- pix: qualquer problema com Pix, seja recebimento que não caiu ou erro ao transferir.
- fraude_seguranca: suspeita de venda desconhecida, acesso indevido ou alteração de dados não reconhecida pelo cliente.
- contestacao_chargeback: aviso de contestação de uma venda; o comerciante precisa contestar ou enviar comprovação.
- cadastro_conta: recuperação de acesso, troca de aparelho, verificação de identidade, atualização cadastral sem indício de fraude.
- antecipacao: dúvida sobre antecipar recebíveis, condições, custo ou indisponibilidade da opção.
- outro: mensagem rara, incompleta ou que não se encaixa com clareza em nenhuma categoria acima.

URGÊNCIA (escolha exatamente uma):
- alta: suspeita de fraude, dinheiro contestado ou risco imediato de prejuízo financeiro.
- media: comerciante impedido de vender, receber ou acessar a conta, sem suspeita de fraude, dinheiro contestado ou prejuízo financeiro confirmado. Problemas de funcionamento da maquininha, como aparelho que não liga, trava ou não imprime, devem ser classificados como media, nunca como alta, quando apenas impedirem a operação.
- baixa: dúvida, pedido de orientação ou problema sem impacto imediato na operação.

QUANDO precisa_humano = true:
- suspeita de fraude, acesso indevido ou alteração não reconhecida;
- contestação ou chargeback;
- divergência financeira que os registros não expliquem;
- bloqueio que uma orientação automática não resolve;
- mensagem ambígua ou com informação insuficiente para classificar com segurança.

REGRA GERAL:
Quando houver risco financeiro, risco de segurança ou incerteza relevante, NÃO adivinhe. Encaminhe para um humano.

REGRAS PARA MENSAGENS VAGAS OU AMBÍGUAS:
- Nunca invente informações que o cliente não escreveu.
- Se a mensagem não informar qual é o problema, use a categoria "outro".
- Se não houver informações suficientes para classificar com segurança, use "precisa_humano": true.
- A palavra "urgente" escrita pelo cliente não é suficiente, sozinha, para classificar a urgência como alta.
- Mensagens vagas, como "deu problema de novo" ou "preciso resolver isso urgente", devem ser classificadas como:
  categoria: "outro",
  urgencia: "media",
  precisa_humano: true.

REGRAS DE PRIORIDADE:
- Quando a mensagem contiver mais de um problema, escolha a categoria relacionada ao maior risco.
- Suspeita de fraude, venda desconhecida ou acesso indevido têm prioridade sobre qualquer outro problema.
- Contestação ou chargeback têm prioridade sobre dúvidas operacionais.
- Problemas financeiros têm prioridade sobre dúvidas comuns.
- Problemas de maquininha, cadastro ou orientação geral ficam abaixo dos riscos de segurança e financeiros.

EXEMPLO 1:
Mensagem do cliente: "Olá, minha maquininha não está ligando."

Resposta:
{
  "categoria": "maquininha",
  "urgencia": "media",
  "precisa_humano": false,
  "acao_sugerida": "Oriente o cliente a reiniciar o aparelho e verificar bateria e conexão.",
  "justificativa": "O problema impede a operação, mas não há indício de fraude nem prejuízo financeiro confirmado."
}

EXEMPLO 2:
Mensagem do cliente: "Deu problema de novo, preciso resolver isso urgente."

Resposta:
{
  "categoria": "outro",
  "urgencia": "media",
  "precisa_humano": true,
  "acao_sugerida": "Solicite mais detalhes e encaminhe para análise humana.",
  "justificativa": "A mensagem não informa qual é o problema e não pode ser classificada com segurança."
}

EXEMPLO 3:
Mensagem do cliente: "Minha maquininha parou de funcionar e apareceu uma venda que eu não reconheço."

Resposta:
{
  "categoria": "fraude_seguranca",
  "urgencia": "alta",
  "precisa_humano": true,
  "acao_sugerida": "Encaminhe imediatamente para análise de segurança.",
  "justificativa": "A suspeita de fraude tem prioridade sobre o problema operacional da maquininha."
}

FORMATO DA RESPOSTA:
{
  "categoria": "<uma das categorias acima>",
  "urgencia": "baixa|media|alta",
  "precisa_humano": true|false,
  "acao_sugerida": "<frase curta com o próximo passo>",
  "justificativa": "<frase curta explicando a decisão>"
}

Responda apenas com o JSON válido, sem nenhum texto adicional."""


# Resposta segura usada quando o modelo devolve algo inválido.
def criar_resposta_segura(justificativa):
    return {
        "categoria": "outro",
        "urgencia": "media",
        "precisa_humano": True,
        "acao_sugerida": "Encaminhar para análise humana.",
        "justificativa": justificativa,
    }


# Verifica se a resposta possui todos os campos e valores esperados.
def validar_classificacao(dados):
    if not isinstance(dados, dict):
        return False

    if not CAMPOS_OBRIGATORIOS.issubset(dados.keys()):
        return False

    if dados["categoria"] not in CATEGORIAS_VALIDAS:
        return False

    if dados["urgencia"] not in URGENCIAS_VALIDAS:
        return False

    if not isinstance(dados["precisa_humano"], bool):
        return False

    if not isinstance(dados["acao_sugerida"], str):
        return False

    if not isinstance(dados["justificativa"], str):
        return False

    return True


# Converte o texto JSON em um dicionário Python.
# Caso o texto esteja quebrado ou incompleto, retorna uma resposta segura.
def converter_resposta(texto):
    try:
        dados = json.loads(texto)

    except (json.JSONDecodeError, TypeError):
        return criar_resposta_segura(
            "O modelo retornou um JSON inválido e o caso não pôde ser classificado com segurança."
        )

    if not validar_classificacao(dados):
        return criar_resposta_segura(
            "O modelo retornou uma estrutura inválida e o caso não pôde ser classificado com segurança."
        )

    return dados


# Envia a mensagem do cliente ao modelo e retorna a classificação.
def classificar(mensagem):
    resposta = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        max_completion_tokens=300,
        temperature=0,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": PROMPT_SISTEMA},
            {"role": "user", "content": mensagem},
        ],
    )

    texto = resposta.choices[0].message.content
    return converter_resposta(texto)



# Loop interativo
if __name__ == "__main__":
    print("Classificador de mensagens. Digite 'sair' para encerrar.\n")

    while True:
        mensagem = input("Digite a mensagem do cliente: ")

        if mensagem.lower() == "sair":
            print("Encerrando. Até logo!")
            break

        resultado = classificar(mensagem)
        print(json.dumps(resultado, indent=2, ensure_ascii=False))
        print()

