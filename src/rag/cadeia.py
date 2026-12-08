"""Etapa 3 (parte 2): retriever, re-ranking com LLM e cadeia RAG."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import re
from dataclasses import dataclass

from langchain_core.documents import Document

from src.provedores import obter_llm, texto_da_resposta
from src.rag.ingestao import abrir_vector_store

K_BUSCA = 8      # chunks trazidos pela busca por similaridade
K_FINAL = 4      # chunks mantidos após o re-ranking

PROMPT_RERANK = """[TAREFA:RERANK]
Você avalia a relevância de um trecho de política para responder a uma pergunta.
Responda SOMENTE com um número inteiro de 0 (irrelevante) a 10 (responde diretamente).

Pergunta:{pergunta}
Trecho:{trecho}"""

PROMPT_RAG = """[TAREFA:RESPOSTA_RAG]
Você é o assistente do Bytebank. Responda usando APENAS o contexto abaixo.
Se o contexto não trouxer a informação, diga que não encontrou nas políticas.
Seja objetivo e cite valores e prazos exatamente como aparecem no contexto.

Pergunta:{pergunta}
Contexto:
{contexto}"""

PROMPT_SEM_RAG = """[TAREFA:SEM_RAG]
Você é o assistente do Bytebank. Responda de forma objetiva à pergunta.

Pergunta: {pergunta}"""


@dataclass
class RespostaRAG:
    resposta: str
    source_documents: list[Document]
    scores: list[float]


def _filtro(nivel_acesso: list[str] | None):
    return {"nivel_acesso": {"$in": nivel_acesso}} if nivel_acesso else None


def criar_retriever(k: int = K_BUSCA, nivel_acesso: list[str] | None = None):
    """Retriever por similaridade. ``nivel_acesso`` filtra por metadado (ex.: ['publico'])."""
    kwargs = {"k": k}
    if nivel_acesso:
        kwargs["filter"] = _filtro(nivel_acesso)
    return abrir_vector_store().as_retriever(search_type="similarity", search_kwargs=kwargs)


def _score(llm, pergunta: str, chunk: Document) -> float:
    bruto = texto_da_resposta(llm.invoke(PROMPT_RERANK.format(pergunta=pergunta, trecho=chunk.page_content)))
    achado = re.search(r"\d+(?:[.,]\d+)?", str(bruto))
    return float(achado.group().replace(",", ".")) if achado else 0.0


def rerank(llm, pergunta: str, chunks: list[Document], k: int = K_FINAL):
    """Pede ao LLM uma nota de relevância por chunk e mantém os k melhores."""
    pontuados = sorted(zip(ThreadPoolExecutor(8).map(lambda c: _score(llm, pergunta, c), chunks), chunks), key=lambda x: -x[0])[:k]
    return [c for _, c in pontuados], [s for s, _ in pontuados]


def responder_com_rag(pergunta: str, nivel_acesso: list[str] | None = None) -> RespostaRAG:
    llm = obter_llm()
    candidatos = criar_retriever(K_BUSCA, nivel_acesso).invoke(pergunta)   # (a)
    melhores, scores = rerank(llm, pergunta, candidatos, K_FINAL)           # (b) + (c)
    contexto = "\n---\n".join(c.page_content for c in melhores)
    resposta = texto_da_resposta(llm.invoke(PROMPT_RAG.format(pergunta=pergunta, contexto=contexto)))  # (d)
    return RespostaRAG(resposta=resposta, source_documents=melhores, scores=scores)


def responder_sem_rag(pergunta: str) -> str:
    return texto_da_resposta(obter_llm().invoke(PROMPT_SEM_RAG.format(pergunta=pergunta)))
