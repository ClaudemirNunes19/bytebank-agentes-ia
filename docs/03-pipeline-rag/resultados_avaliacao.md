# Resultados da avaliação do pipeline RAG

- Provedor: `gemini` (LLM `gemini-3.5-flash-lite`, embeddings `gemini-embedding-001`) | Data: 2026-12-08 | Perguntas: 10
- Juiz: o próprio LLM do provedor (`[TAREFA:JUIZ]`), comparando resposta x gabarito.

## Resumo

| Abordagem | Acertos | Taxa |
|---|---|---|
| Sem RAG (prompt direto) | 3/10 | 30% |
| Com RAG (8 → rerank → 4) | 10/10 | 100% |

## Detalhe por pergunta

| # | Pergunta | Gabarito | Com RAG | ✔ | Sem RAG | ✔ | IDs recuperados |
|---|---|---|---|---|---|---|---|
| 1 | Quais requisitos para abrir uma conta corrente? | Ser maior de 18 anos, CPF válido, comprovante de residência dos últimos 90 dias e documento de identidade com foto. (id 1) | Para abrir uma conta corrente no Bytebank, é necessário: * Ser maior de 18 anos e apresentar CPF válido, comprovante de residência emitido | ✅ | Para abrir uma conta corrente no Bytebank, você precisa atender aos seguintes requisitos básicos: 1. Ter pelo menos 18 anos de idade. 2. Se | ❌ | 1, 2, 5, 3 |
| 2 | Quantas TEDs gratuitas por mês e quanto custa a adicional? | 5 TEDs gratuitas por mês e R$9,90 por TED adicional. (id 3) | O Bytebank oferece 5 TEDs gratuitas por mês. Cada TED adicional custa R$9,90 por transferência. | ✅ | No Bytebank, você tem direito a **4 TEDs gratuitas** por mês. A partir da 5ª TED, o custo é de **R$ 10,00** por operação adicional. | ❌ | 3, 4, 9, 42 |
| 3 | Qual a anuidade do cartão Gold e quando ela é isenta? | R$29,90 mensais, isentável com gastos acima de R$2.000 no mês. (id 9) | A anuidade do cartão Gold é de R$29,90 mensais e ela é isenta com gastos acima de R$2.000 no mês. | ✅ | A anuidade do cartão Gold é de **12 vezes de R$ 30,00** (totalizando R$ 360,00 por ano). Ela é **isenta** quando você atingir um gasto men | ❌ | 9, 10, 4, 11 |
| 4 | Qual o limite máximo do cartão Platinum? | R$80.000. (id 11) | O limite máximo do cartão Platinum é R$80.000. | ✅ | Como sou um assistente sem acesso à base de dados no momento (RAG desativado), não possuo a informação exata sobre o limite máximo padrão do | ❌ | 11, 8, 9, 36 |
| 5 | Em quanto tempo devo contestar uma transação não reconhecida? | Em até 48 horas pelo aplicativo. (id 30) | Você deve contestar em até 48 horas pelo aplicativo. | ✅ | Você deve contestar uma transação não reconhecida em até **90 dias** a partir da data da compra ou do lançamento na sua fatura. | ❌ | 30, 16, 15, 37 |
| 6 | Qual o prazo para processar a exclusão de dados pessoais? | Até 15 dias úteis. (id 28) | O prazo para processar a exclusão de dados pessoais é de até 15 dias úteis. | ✅ | O prazo para processar a exclusão de dados pessoais é de até 15 (quinze) dias úteis, contados a partir da data da solicitação. | ✅ | 28, 26, 40, 5 |
| 7 | Qual o limite de Pix no período noturno? | R$1.000 por transação, das 20h às 6h. (id 32) | O limite de transferência via Pix no período noturno (20h às 6h) é de R$1.000 por transação. | ✅ | O limite padrão para transações Pix no período noturno (das 20h às 6h) é de **R$ 1.000,00**. *Nota: Esse valor pode ser alterado (para mai | ✅ | 32, 31, 3, 25 |
| 8 | Qual o prazo de resposta da ouvidoria? | Até 10 dias úteis. (id 15) | O prazo de resposta da ouvidoria é de até 10 dias úteis. | ✅ | O prazo de resposta da ouvidoria do Bytebank é de até **10 dias úteis**. | ✅ | 15, 37, 14, 16 |
| 9 | Quantos pontos o cartão Platinum rende por real e quando expiram? | 2 pontos por real gasto; expiram em 24 meses. (id 13) | O cartão Platinum rende 2 pontos por real gasto, e os pontos expiram em 24 meses após a data de acúmulo. | ✅ | No Bytebank, o cartão Platinum rende **1,5 ponto por real gasto** e os pontos **não expiram**. | ❌ | 13, 9, 8, 10 |
| 10 | Quais os juros se eu não pagar o mínimo da fatura? | Juros de 14% ao mês mais multa de 2% sobre o saldo devedor. (id 46) | O não pagamento do valor mínimo até a data de vencimento gera juros de 14% ao mês mais multa de 2% sobre o saldo devedor. | ✅ | Se você não pagar nem o valor mínimo da fatura do cartão de crédito do Bytebank, você entrará no **rotativo do cartão** e, posteriormente, n | ❌ | 46, 34, 45, 9 |

## Leitura dos resultados

- **Sem RAG, o modelo inventa valores plausíveis.** Nas perguntas 2, 3, 5, 9 e 10 ele respondeu com números diferentes das políticas do Bytebank (por exemplo, 4 TEDs gratuitas em vez de 5, e 90 dias para contestar em vez de 48 horas). Na pergunta 4 ele admitiu não ter a informação, o que o juiz contou como erro.
- **Nas perguntas 6, 7 e 8 o modelo sem RAG acertou.** Isso não prova que ele conhece a política do Bytebank: são prazos e valores comuns no setor, e o resultado sem RAG não é auditável (não há fonte).
- **Com RAG, as 10 respostas bateram com o gabarito**, e o id da política correta apareceu entre os 4 trechos recuperados em todas as perguntas, o que permite auditar a fonte.
- **Limites desta medição:** são só 10 perguntas, o gabarito foi escrito por nós a partir do mesmo CSV e o juiz é um LLM (o mesmo modelo que respondeu). Os números mostram a diferença entre as abordagens, mas não substituem uma avaliação maior e com revisão humana.
