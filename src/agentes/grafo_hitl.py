"""Etapa 4 (extra): Human-in-the-Loop para aprovação do cartão Platinum.

O grafo PAUSA antes do nó ``aprovacao_humana`` (``interrupt_before``). O estado fica
salvo no checkpointer (snapshot). Uma pessoa analista decide e o grafo é retomado
ou cancelado. Aqui o checkpointer é em memória; em produção use Postgres/Redis.
"""

from __future__ import annotations

from typing import Literal, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph


class EstadoHITL(TypedDict):
    cliente: str
    renda_mensal: float
    score: int
    decisao_humana: str   # "", "aprovar" ou "negar"
    resultado: str


def pre_analise(state: EstadoHITL) -> dict:
    return {"resultado": "pré-análise concluída; requer aprovação humana"}


def aprovacao_humana(state: EstadoHITL) -> dict:
    # Só executa depois da retomada, com state["decisao_humana"] preenchido.
    return {}


def finalizar(state: EstadoHITL) -> dict:
    if state["decisao_humana"] == "aprovar":
        return {"resultado": f"Cartão Platinum APROVADO para {state['cliente']}."}
    return {"resultado": f"Solicitação de {state['cliente']} NEGADA/cancelada pela análise humana."}


def construir_grafo_hitl():
    g = StateGraph(EstadoHITL)
    g.add_node("pre_analise", pre_analise)
    g.add_node("aprovacao_humana", aprovacao_humana)
    g.add_node("finalizar", finalizar)
    g.set_entry_point("pre_analise")
    g.add_edge("pre_analise", "aprovacao_humana")
    g.add_edge("aprovacao_humana", "finalizar")
    g.add_edge("finalizar", END)
    return g.compile(checkpointer=MemorySaver(), interrupt_before=["aprovacao_humana"])


if __name__ == "__main__":
    grafo = construir_grafo_hitl()
    cfg = {"configurable": {"thread_id": "pedido-platinum-001"}}
    grafo.invoke({"cliente": "Cliente Exemplo", "renda_mensal": 18000.0, "score": 720,
                  "decisao_humana": "", "resultado": ""}, cfg)
    snap = grafo.get_state(cfg)
    print("Pausado antes de:", snap.next, "| resultado parcial:", snap.values["resultado"])

    grafo.update_state(cfg, {"decisao_humana": "aprovar"})   # decisão da pessoa analista
    final = grafo.invoke(None, cfg)                          # retomada
    print("Após decisão humana:", final["resultado"])
