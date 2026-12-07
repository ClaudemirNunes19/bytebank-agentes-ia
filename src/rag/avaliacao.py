"""Etapa 3 (parte 3): avaliação do pipeline com LLM como juiz.

Gera respostas COM e SEM RAG para um gabarito de 10 perguntas e grava uma tabela
Markdown em docs/03-pipeline-rag/resultados_avaliacao.md.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

from src.provedores import PROVEDOR, obter_llm, texto_da_resposta
from src.rag.cadeia import responder_com_rag, responder_sem_rag

SAIDA = Path(__file__).resolve().parents[2] / "docs" / "03-pipeline-rag" / "resultados_avaliacao.md"

# Gabarito construído a partir de data/politicas_bytebank.csv (id da política em parênteses).
GABARITO = [
    ("Quais requisitos para abrir uma conta corrente?",
     "Ser maior de 18 anos, CPF válido, comprovante de residência dos últimos 90 dias e documento de identidade com foto. (id 1)"),
    ("Quantas TEDs gratuitas por mês e quanto custa a adicional?",
     "5 TEDs gratuitas por mês e R$9,90 por TED adicional. (id 3)"),
    ("Qual a anuidade do cartão Gold e quando ela é isenta?",
     "R$29,90 mensais, isentável com gastos acima de R$2.000 no mês. (id 9)"),
    ("Qual o limite máximo do cartão Platinum?",
     "R$80.000. (id 11)"),
    ("Em quanto tempo devo contestar uma transação não reconhecida?",
     "Em até 48 horas pelo aplicativo. (id 30)"),
    ("Qual o prazo para processar a exclusão de dados pessoais?",
     "Até 15 dias úteis. (id 28)"),
    ("Qual o limite de Pix no período noturno?",
     "R$1.000 por transação, das 20h às 6h. (id 32)"),
    ("Qual o prazo de resposta da ouvidoria?",
     "Até 10 dias úteis. (id 15)"),
    ("Quantos pontos o cartão Platinum rende por real e quando expiram?",
     "2 pontos por real gasto; expiram em 24 meses. (id 13)"),
    ("Quais os juros se eu não pagar o mínimo da fatura?",
     "Juros de 14% ao mês mais multa de 2% sobre o saldo devedor. (id 46)"),
]

PROMPT_JUIZ = """[TAREFA:JUIZ]
Você é um avaliador rigoroso. Compare a resposta com o gabarito.
Responda SOMENTE com CORRETO (a resposta contém os fatos e números do gabarito, sem contradição)
ou INCORRETO.

Pergunta:{pergunta}
Gabarito:{gabarito}
Resposta:{resposta}"""


def julgar(llm, pergunta: str, gabarito: str, resposta: str) -> bool:
    veredito = texto_da_resposta(
        llm.invoke(PROMPT_JUIZ.format(pergunta=pergunta, gabarito=gabarito, resposta=resposta))
    )
    return str(veredito).strip().upper().startswith("CORRETO")


def avaliar() -> dict:
    llm = obter_llm()
    linhas, ok_rag, ok_sem = [], 0, 0
    for pergunta, gabarito in GABARITO:
        com = responder_com_rag(pergunta)
        sem = responder_sem_rag(pergunta)
        a, b = julgar(llm, pergunta, gabarito, com.resposta), julgar(llm, pergunta, gabarito, sem)
        ok_rag, ok_sem = ok_rag + a, ok_sem + b
        ids = ", ".join(str(d.metadata["id"]) for d in com.source_documents)
        linhas.append((pergunta, gabarito, com.resposta, a, sem, b, ids))
    n = len(GABARITO)
    return {"linhas": linhas, "n": n, "ok_rag": ok_rag, "ok_sem": ok_sem}


def escrever_relatorio(r: dict) -> str:
    n = r["n"]
    cab = (
        f"# Resultados da avaliação do pipeline RAG\n\n"
        f"- Provedor: `{PROVEDOR}` | Data: {date.today().isoformat()} | Perguntas: {n}\n"
        f"- Juiz: o próprio LLM do provedor (`[TAREFA:JUIZ]`), comparando resposta x gabarito.\n"
    )
    if PROVEDOR == "offline":
        cab += (
            "\n> **Atenção:** esta rodada usou o modo `offline` (embeddings por hashing + LLM "
            "simulado por regras). Ela valida o *encanamento* do pipeline, **não** a qualidade de "
            "um LLM real. Reexecute com `PROVEDOR=openai` ou `gemini` para obter os números que "
            "devem ir ao portfólio.\n"
        )
    resumo = (
        f"\n## Resumo\n\n| Abordagem | Acertos | Taxa |\n|---|---|---|\n"
        f"| Sem RAG (prompt direto) | {r['ok_sem']}/{n} | {100 * r['ok_sem'] / n:.0f}% |\n"
        f"| Com RAG (8 → rerank → 4) | {r['ok_rag']}/{n} | {100 * r['ok_rag'] / n:.0f}% |\n"
    )
    det = "\n## Detalhe por pergunta\n\n| # | Pergunta | Gabarito | Com RAG | ✔ | Sem RAG | ✔ | IDs recuperados |\n|---|---|---|---|---|---|---|---|\n"
    for i, (p, g, com, a, sem, b, ids) in enumerate(r["linhas"], 1):
        limpa = lambda s: s.replace("|", "/").replace("\n", " ")[:140]
        det += f"| {i} | {p} | {limpa(g)} | {limpa(com)} | {'✅' if a else '❌'} | {limpa(sem)} | {'✅' if b else '❌'} | {ids} |\n"
    texto = cab + resumo + det
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA.write_text(texto, encoding="utf-8")
    return texto


if __name__ == "__main__":
    resultado = avaliar()
    escrever_relatorio(resultado)
    n = resultado["n"]
    print(f"Provedor: {PROVEDOR}")
    print(f"Sem RAG: {resultado['ok_sem']}/{n} | Com RAG: {resultado['ok_rag']}/{n}")
    print(f"Relatório: {SAIDA}")
