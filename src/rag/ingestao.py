"""Etapa 3 (parte 1): carregamento, chunking, metadados e vector store."""

from __future__ import annotations

import shutil
from pathlib import Path

import pandas as pd
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.provedores import PROVEDOR, normalizar, obter_embeddings

RAIZ = Path(__file__).resolve().parents[2]
CSV_POLITICAS = RAIZ / "data" / "politicas_bytebank.csv"
DIR_CHROMA = RAIZ / "chroma_db"

CHUNK_SIZE = 500
CHUNK_OVERLAP = 100

# Categoria semântica extra (ordem importa: a primeira regra que casar vence).
REGRAS_CATEGORIA = [
    ("seguranca", ["lgpd", "fraude", "token", "autenticacao", "senha", "criptografia",
                   "incidente", "anpd", "mfa", "biometri", "dados pessoais", "esquecimento",
                   "nao reconhecida"]),
    ("tarifas", ["tarifa", "anuidade", "juros", "multa", "iof", "spread", "taxa",
                 "gratuit", "bonus"]),
    ("abertura", ["abrir", "abertura", "maior de 18", "menores de 18", "cpf valido"]),
    ("cartao", ["cartao", "fatura", "limite", "pontos", "platinum", "gold", "silver"]),
    ("suporte", ["atendimento", "ouvidoria", "chamado", "sla", "reclamac", "suporte"]),
    ("rh", ["colaborador", "home office", "ferias", "codigo de conduta", "capacitacao"]),
    ("conta", ["conta", "pix", "ted", "emprestimo", "investimento", "portabilidade"]),
]


def categorizar(texto: str) -> str:
    """Atribui uma categoria semântica por palavra-chave (texto normalizado)."""
    t = normalizar(texto)
    for categoria, palavras in REGRAS_CATEGORIA:
        if any(p in t for p in palavras):
            return categoria
    return "geral"


def carregar_documentos(caminho: Path = CSV_POLITICAS) -> list[Document]:
    """Cada linha do CSV vira um Document com metadados."""
    df = pd.read_csv(caminho)
    return [
        Document(
            page_content=linha["conteudo"],
            metadata={
                "id": int(linha["id"]),
                "dominio": linha["dominio"],
                "secao": linha["secao"],
                "nivel_acesso": linha["nivel_acesso"],
            },
        )
        for _, linha in df.iterrows()
    ]


def dividir_em_chunks(documentos: list[Document]) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP
    )
    chunks = splitter.split_documents(documentos)
    for i, chunk in enumerate(chunks):
        chunk.metadata["categoria"] = categorizar(chunk.page_content)
        chunk.metadata["chunk_id"] = i
    return chunks


def construir_vector_store(recriar: bool = True) -> Chroma:
    """Gera embeddings e persiste os chunks em um ChromaDB local."""
    if recriar and DIR_CHROMA.exists():
        shutil.rmtree(DIR_CHROMA)
    DIR_CHROMA.mkdir(parents=True, exist_ok=True)

    chunks = dividir_em_chunks(carregar_documentos())
    return Chroma.from_documents(
        documents=chunks,
        embedding=obter_embeddings(),
        persist_directory=str(DIR_CHROMA),
        collection_name=f"politicas_bytebank_{PROVEDOR}",
        collection_metadata={"hnsw:space": "cosine"},
    )


def abrir_vector_store() -> Chroma:
    """Reabre o ChromaDB persistido (cria se ainda não existir)."""
    if not DIR_CHROMA.exists():
        return construir_vector_store()
    return Chroma(
        persist_directory=str(DIR_CHROMA),
        embedding_function=obter_embeddings(),
        collection_name=f"politicas_bytebank_{PROVEDOR}",
    )


if __name__ == "__main__":
    docs = carregar_documentos()
    chunks = dividir_em_chunks(docs)
    print(f"{len(docs)} documentos -> {len(chunks)} chunks "
          f"(chunk_size={CHUNK_SIZE}, overlap={CHUNK_OVERLAP})")
    construir_vector_store()
    print(f"Vector store persistido em {DIR_CHROMA}")
