"""Etapa 3: testa o retriever (similarity, k=4) com 3 perguntas e confere os metadados."""

from src.provedores import PROVEDOR
from src.rag.ingestao import construir_vector_store

PERGUNTAS = [
    ("conta_corrente", "Quantas TEDs gratuitas tenho por mês na conta corrente?"),
    ("cartao_credito", "Qual é a anuidade do cartão Gold e como isentar?"),
    ("seguranca", "Em quanto tempo o Bytebank processa a exclusão de dados pessoais pela LGPD?"),
]

if __name__ == "__main__":
    print(f"Provedor: {PROVEDOR}\n")
    retriever = construir_vector_store().as_retriever(search_type="similarity", search_kwargs={"k": 4})
    for dominio_esperado, pergunta in PERGUNTAS:
        print("=" * 90)
        print(f"PERGUNTA: {pergunta}  (domínio esperado: {dominio_esperado})")
        docs = retriever.invoke(pergunta)
        for i, d in enumerate(docs, 1):
            m = d.metadata
            print(f"  [{i}] id={m['id']:>2} | dominio={m['dominio']:<14} | secao={m['secao']:<14} "
                  f"| acesso={m['nivel_acesso']:<8} | categoria={m['categoria']}")
            print(f"      {d.page_content[:110]}...")
        topo = docs[0].metadata["dominio"]
        print(f"  -> metadados presentes: "
              f"{all(k in docs[0].metadata for k in ('id', 'dominio', 'secao', 'nivel_acesso', 'categoria'))}"
              f" | domínio do 1º resultado = {topo} ({'OK' if topo == dominio_esperado else 'DIVERGENTE'})")
