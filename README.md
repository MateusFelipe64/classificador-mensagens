# Classificador de Mensagens de Atendimento

Primeiro filtro de um fluxo de atendimento automatizado para uma fintech adquirente (maquininhas e pagamentos para pequenos comerciantes). O programa recebe a mensagem de um cliente, classifica o problema, avalia a urgência e decide se um agente automático resolve ou se o caso precisa de um humano.

## O problema que resolve

Uma empresa de pagamentos recebe um volume enorme de mensagens de suporte. A maioria são dúvidas repetidas que um fluxo automático resolve; uma minoria é sensível (fraude, contestação, divergência financeira) e precisa de atenção humana.

Este projeto é a etapa de triagem que separa os dois casos. Ele lê a mensagem e devolve uma decisão estruturada, encaminhando para um humano sempre que houver risco financeiro, risco de segurança ou incerteza relevante. É a lógica de "o agente cuida do volume, o humano cuida do que é difícil ou sensível".

## Como funciona

O programa envia a mensagem do cliente para um modelo de linguagem (LLM) através de uma API, junto com instruções fixas que definem as categorias, os critérios de urgência e as regras de encaminhamento. O modelo devolve uma classificação em JSON, que o programa valida antes de usar.

## Exemplo de entrada e saída

Entrada (mensagem do cliente):

```
minha maquininha não está ligando
```

Saída (classificação):

```json
{
  "categoria": "maquininha",
  "urgencia": "media",
  "precisa_humano": false,
  "acao_sugerida": "Oriente o cliente a reiniciar o aparelho e verificar bateria e conexão.",
  "justificativa": "O problema impede a operação, mas não há indício de fraude nem prejuízo financeiro confirmado."
}
```

## As categorias e por quê

As nove categorias foram definidas pela **ação que o atendimento precisa tomar**, não pelo assunto aparente da mensagem. O critério é: duas mensagens só ficam na mesma categoria se levarem ao mesmo encaminhamento.

- `maquininha` — problemas físicos ou de funcionamento do aparelho (não liga, trava, não imprime).
- `recebimento_liquidacao` — dinheiro de vendas que não caiu na conta, prazos, ou venda aprovada que não aparece no sistema.
- `taxas` — valor recebido menor que o esperado por causa de taxa, parcelamento ou desconto.
- `pix` — qualquer problema com Pix, seja recebimento que não caiu ou erro ao transferir.
- `fraude_seguranca` — venda desconhecida, acesso indevido ou alteração de dados não reconhecida.
- `contestacao_chargeback` — contestação de uma venda; o comerciante precisa enviar comprovação.
- `cadastro_conta` — recuperação de acesso, troca de aparelho, verificação de identidade (sem indício de fraude).
- `antecipacao` — dúvidas sobre antecipar recebíveis: condições, custo ou indisponibilidade.
- `outro` — mensagem rara, incompleta ou que não se encaixa com clareza nas demais.

A categoria `fraude_seguranca` foi criada separada de propósito. Ela não existe por causa do assunto, e sim por causa do risco: mensagens de fraude exigem urgência alta e encaminhamento humano imediato, então escondê-las em `outro` ou em `cadastro_conta` seria um erro de produto, não só de organização.

## Decisão central: human-in-the-loop

O campo `precisa_humano` é o coração do projeto. Ele é `true` sempre que houver suspeita de fraude, contestação ou chargeback, divergência financeira que os registros não expliquem, bloqueio que a orientação automática não resolve, ou mensagem ambígua demais para classificar com segurança. A regra geral é: na presença de risco financeiro, risco de segurança ou incerteza relevante, o agente não adivinha — encaminha para um humano.

Essa proteção existe em **duas camadas**. A primeira é o próprio modelo, instruído a escalar quando estiver incerto. A segunda é o código: se o modelo devolver um JSON inválido ou uma estrutura fora das regras definidas, o programa devolve uma resposta segura que marca `precisa_humano: true` e encaminha para análise humana. O sistema falha para o lado seguro.

## Como rodar

Pré-requisitos: Python 3 instalado e uma conta gratuita na [Groq](https://console.groq.com) para obter uma chave de API.

1. Instale a biblioteca:

```
pip install groq
```

2. Guarde sua chave numa variável de ambiente (a chave nunca fica escrita no código):

```
# Windows (feche e reabra o terminal depois de rodar):
setx GROQ_API_KEY "sua-chave-aqui"

# Mac / Linux:
export GROQ_API_KEY="sua-chave-aqui"
```

3. Rode o programa:

```
python classificador.py
```

Digite uma mensagem de cliente quando solicitado. Digite `sair` para encerrar.

## Segurança

A chave da API nunca é escrita no código. Ela é lida de uma variável de ambiente em tempo de execução, o que permite publicar o código em um repositório público sem expor a credencial.

## Tecnologias

Python e a API da Groq, usando o modelo `llama-3.1-8b-instant` — escolhido por ser rápido e econômico, adequado a uma tarefa de classificação que não exige raciocínio pesado. A escolha do modelo menor é deliberada: uma decisão de custo e latência.
