"""Etapa 4: protótipo do grafo multiagente (LangGraph).

Fluxo:  classificar_intencao --(aresta condicional)--> agente_* --> sintese --> END

Os agentes especializados são SIMULADOS (respostas fixas por domínio). Em produção
cada um seria um serviço isolado, publicado via Agent Card e chamado por A2A
(veja docs/04-multiagente/).
"""

from __future__ import annotations

from typing import Literal, TypedDict

from langgraph.graph import END, StateGraph

from src.provedores import obter_llm, texto_da_resposta

DOMINIOS = ("conta_corrente", "cartao_credito", "suporte")

PROMPT_CLASSIFICAR = """[TAREFA:CLASSIFICAR]
Classifique a intenção da mensagem do cliente do Bytebank em exatamente UM rótulo:
conta_corrente, cartao_credito ou suporte.
Responda somente com o rótulo.

Mensagem: {mensagem}"""


class AgentState(TypedDict):
    mensagem: str
    classificacao: str
    resposta_agente: str
    resposta_final: str


# --------------------------------------------------------------------------- #
# Nós
# --------------------------------------------------------------------------- #
def classificar_intencao(state: AgentState) -> dict:
    bruto = texto_da_resposta(obter_llm().invoke(PROMPT_CLASSIFICAR.format(mensagem=state["mensagem"])))
    rotulo = str(bruto).strip().lower()
    # Guarda de segurança: qualquer saída fora do contrato cai em "suporte" (escala para humano).
    rotulo = next((d for d in DOMINIOS if d in rotulo), "suporte")
    return {"classificacao": rotulo}


def agente_conta_corrente(state: AgentState) -> dict:
    return {"resposta_agente": "[Agente Conta Corrente] Posso ajudar com abertura, Pix, TED, "
            "empréstimo e portabilidade. A conta digital não tem tarifa de manutenção e o Pix é gratuito."}


def agente_cartao_credito(state: AgentState) -> dict:
    return {"resposta_agente": "[Agente Cartão de Crédito] Temos os cartões Silver, Gold e Platinum. "
            "Posso explicar anuidade, limite, fatura, bloqueio e o programa Rewards."}


def agente_suporte(state: AgentState) -> dict:
    return {"resposta_agente": "[Agente Suporte] Atendimento 24h no chat do app, 0800-123-4567 "
            "(seg a sex 8h-20h) e ouvidoria em ouvidoria@bytebank.com.br."}


def sintese(state: AgentState) -> dict:
    return {"resposta_final": f"{state['resposta_agente']}\n\n(Intenção detectada: {state['classificacao']})"}


# --------------------------------------------------------------------------- #
# Aresta condicional: precisa devolver EXATAMENTE o nome do nó de destino
# --------------------------------------------------------------------------- #
def rotear(state: AgentState) -> Literal["agente_conta_corrente", "agente_cartao_credito", "agente_suporte"]:
    return {
        "conta_corrente": "agente_conta_corrente",
        "cartao_credito": "agente_cartao_credito",
    }.get(state["classificacao"], "agente_suporte")


def construir_grafo():
    g = StateGraph(AgentState)
    g.add_node("classificar_intencao", classificar_intencao)
    g.add_node("agente_conta_corrente", agente_conta_corrente)
    g.add_node("agente_cartao_credito", agente_cartao_credito)
    g.add_node("agente_suporte", agente_suporte)
    g.add_node("sintese", sintese)

    g.set_entry_point("classificar_intencao")
    g.add_conditional_edges("classificar_intencao", rotear)
    for no in ("agente_conta_corrente", "agente_cartao_credito", "agente_suporte"):
        g.add_edge(no, "sintese")
    g.add_edge("sintese", END)
    return g.compile()


def perguntar(pergunta: str) -> AgentState:
    return construir_grafo().invoke(
        {"mensagem": pergunta, "classificacao": "", "resposta_agente": "", "resposta_final": ""}
    )


if __name__ == "__main__":
    grafo = construir_grafo()
    print(grafo.get_graph().draw_mermaid())
    for p in (
        "Quero abrir uma conta e fazer um Pix",
        "Qual a anuidade do cartão Gold?",
        "Como falo com a ouvidoria para fazer uma reclamação?",
    ):
        r = perguntar(p)
        print(f"\nPergunta: {p}\n -> classificação: {r['classificacao']}\n -> {r['resposta_final']}")
