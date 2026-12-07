# Resultados da avaliação do pipeline RAG

- Provedor: `offline` | Data: 2026-12-07 | Perguntas: 10
- Juiz: o próprio LLM do provedor (`[TAREFA:JUIZ]`), comparando resposta x gabarito.

> **Atenção:** esta rodada usou o modo `offline` (embeddings por hashing + LLM simulado por regras). Ela valida o *encanamento* do pipeline, **não** a qualidade de um LLM real. Reexecute com `PROVEDOR=openai` ou `gemini` para obter os números que devem ir ao portfólio.

## Resumo

| Abordagem | Acertos | Taxa |
|---|---|---|
| Sem RAG (prompt direto) | 0/10 | 0% |
| Com RAG (8 → rerank → 4) | 8/10 | 80% |

## Detalhe por pergunta

| # | Pergunta | Gabarito | Com RAG | ✔ | Sem RAG | ✔ | IDs recuperados |
|---|---|---|---|---|---|---|---|
| 1 | Quais requisitos para abrir uma conta corrente? | Ser maior de 18 anos, CPF válido, comprovante de residência dos últimos 90 dias e documento de identidade com foto. (id 1) | Para abrir uma conta corrente no Bytebank é necessário ser maior de 18 anos e apresentar CPF válido, comprovante de residência emitido nos ú | ✅ | Não tenho acesso às políticas internas do Bytebank. Em geral, esses valores e prazos variam entre bancos; consulte o atendimento oficial. | ❌ | 1, 5, 2, 3 |
| 2 | Quantas TEDs gratuitas por mês e quanto custa a adicional? | 5 TEDs gratuitas por mês e R$9,90 por TED adicional. (id 3) | A conta corrente digital Bytebank não possui tarifa de manutenção mensal. Transferências via Pix são ilimitadas e gratuitas. TEDs possuem li | ✅ | Não tenho acesso às políticas internas do Bytebank. Em geral, esses valores e prazos variam entre bancos; consulte o atendimento oficial. | ❌ | 3, 25, 31, 49 |
| 3 | Qual a anuidade do cartão Gold e quando ela é isenta? | R$29,90 mensais, isentável com gastos acima de R$2.000 no mês. (id 9) | Clientes que possuem conta há mais de 2 anos e nunca tiveram inadimplência recebem desconto de 50% na anuidade do cartão Gold e Platinum aut | ❌ | Não tenho acesso às políticas internas do Bytebank. Em geral, esses valores e prazos variam entre bancos; consulte o atendimento oficial. | ❌ | 10, 9, 11, 7 |
| 4 | Qual o limite máximo do cartão Platinum? | R$80.000. (id 11) | O limite inicial do cartão é definido pela análise de crédito. Aumentos de limite podem ser solicitados a cada 6 meses. O limite máximo do S | ❌ | Não tenho acesso às políticas internas do Bytebank. Em geral, esses valores e prazos variam entre bancos; consulte o atendimento oficial. | ❌ | 11, 36, 10, 8 |
| 5 | Em quanto tempo devo contestar uma transação não reconhecida? | Em até 48 horas pelo aplicativo. (id 30) | Clientes que identificarem transações não reconhecidas devem contestar em até 48 horas pelo aplicativo. O estorno provisório é realizado em  | ✅ | Não tenho acesso às políticas internas do Bytebank. Em geral, esses valores e prazos variam entre bancos; consulte o atendimento oficial. | ❌ | 30, 16, 21, 29 |
| 6 | Qual o prazo para processar a exclusão de dados pessoais? | Até 15 dias úteis. (id 28) | Solicitações de exclusão de dados pessoais (direito ao esquecimento) são processadas em até 15 dias úteis. Dados necessários para cumpriment | ✅ | Não tenho acesso às políticas internas do Bytebank. Em geral, esses valores e prazos variam entre bancos; consulte o atendimento oficial. | ❌ | 28, 40, 26, 32 |
| 7 | Qual o limite de Pix no período noturno? | R$1.000 por transação, das 20h às 6h. (id 32) | O limite de transferência via Pix no período noturno (20h às 6h) é de R$1.000 por transação. O cliente pode solicitar aumento do limite notu | ✅ | Não tenho acesso às políticas internas do Bytebank. Em geral, esses valores e prazos variam entre bancos; consulte o atendimento oficial. | ❌ | 32, 31, 3, 44 |
| 8 | Qual o prazo de resposta da ouvidoria? | Até 10 dias úteis. (id 15) | Reclamações formais devem ser registradas na ouvidoria pelo e-mail ouvidoria@bytebank.com.br ou pelo telefone 0800-765-4321. O prazo de resp | ✅ | Não tenho acesso às políticas internas do Bytebank. Em geral, esses valores e prazos variam entre bancos; consulte o atendimento oficial. | ❌ | 15, 32, 5, 22 |
| 9 | Quantos pontos o cartão Platinum rende por real e quando expiram? | 2 pontos por real gasto; expiram em 24 meses. (id 13) | O programa Bytebank Rewards concede 1 ponto por real gasto no cartão Silver, 1,5 pontos no Gold e 2 pontos no Platinum. Pontos expiram em 24 | ✅ | Não tenho acesso às políticas internas do Bytebank. Em geral, esses valores e prazos variam entre bancos; consulte o atendimento oficial. | ❌ | 13, 8, 9, 36 |
| 10 | Quais os juros se eu não pagar o mínimo da fatura? | Juros de 14% ao mês mais multa de 2% sobre o saldo devedor. (id 46) | O pagamento mínimo da fatura é de 15% do valor total. O não pagamento do valor mínimo até a data de vencimento gera juros de 14% ao mês mais | ✅ | Não tenho acesso às políticas internas do Bytebank. Em geral, esses valores e prazos variam entre bancos; consulte o atendimento oficial. | ❌ | 46, 30, 17, 35 |
