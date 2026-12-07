# Arquitetura da pipeline RAG do Bytebank

> **Pergunta-chave:** como representar todas as etapas de uma pipeline RAG, da ingestão à geração de resposta, de forma que pessoas técnicas e não técnicas entendam o fluxo e possam auditá-lo?

A pipeline tem **duas fases**: a **indexação** (offline, roda quando a política muda) e a **consulta** (online, roda a cada pergunta). As letras **(a)–(j)** em cada nó correspondem aos itens do enunciado.

```mermaid
flowchart LR
    subgraph IDX["FASE 1 · INDEXAÇÃO (offline, a cada mudança de política)"]
        direction TB
        A["(a) Fonte de dados<br/>politicas_bytebank.csv<br/>50 trechos · 5 domínios"]
        B["(b) Carregamento<br/>1 linha = 1 Document<br/>metadata: id, dominio, secao, nivel_acesso"]
        C["(c) Chunking por parágrafos<br/>RecursiveCharacterTextSplitter<br/>500 caracteres"]
        D["(d) Overlap<br/>100 caracteres entre chunks"]
        M["Enriquecimento de metadados<br/>+ categoria semântica"]
        E["(e) Embeddings<br/>open source multilíngue (produção)<br/>text-embedding-3-small (protótipo)"]
        F[("(f) Vector store<br/>ChromaDB (protótipo)<br/>Supabase/pgvector (produção)")]
        A --> B --> C --> D --> M --> E --> F
    end

    subgraph QRY["FASE 2 · CONSULTA (online, a cada pergunta)"]
        direction TB
        Q["Pergunta da pessoa cliente"]
        QE["Embedding da pergunta<br/>(mesmo modelo da indexação)"]
        G["(g) Retriever<br/>similaridade · k = 8<br/>filtro nivel_acesso"]
        H["(h) Re-ranking<br/>LLM dá nota 0–10<br/>mantém os 4 melhores"]
        P["Prompt aumentado<br/>pergunta + contexto<br/>responda só com o contexto"]
        I["(i) Geração<br/>LLM · temperature = 0"]
        J["(j) Retorno<br/>resposta + source_documents<br/>id, domínio, seção"]
        AUD[("Trilha de auditoria<br/>chunks, scores, prompt,<br/>versão do modelo")]
        Q --> QE --> G --> H --> P --> I --> J --> AUD
    end

    IDX -. "índice consultado por busca vetorial (ANN)" .-> QRY
```

## Decisões de cada etapa (resumo; detalhes no [ADR](ADR-001-rag-vs-finetuning.md))

### (c) Estratégia de chunking: **por parágrafos** (`RecursiveCharacterTextSplitter`, 500 caracteres)

| Opção | Vantagem | Risco | Veredito |
|---|---|---|---|
| Tamanho fixo (ex.: 30 caracteres) | Simples, previsível | Corta frases ao meio (um chunk termina em "deve ter no míni" e o seguinte começa em "mo 2 anos"), gerando contexto incoerente | Rejeitada |
| Sentenças | Cada chunk é gramaticalmente completo | Perde critérios interligados em várias frases | Rejeitada para políticas densas |
| **Parágrafos (recursivo)** | Preserva coesão; o splitter tenta separar por `\n\n`, `\n`, espaço e só depois por caractere | Chunks de tamanho variável | **Escolhida** |

Cada linha do CSV já é um parágrafo curto (máx. ~230 caracteres), então com `chunk_size=500` **cada política vira um único chunk** e nenhuma regra é partida. O splitter fica configurado para quando o corpus incluir documentos longos (ex.: PDFs de contratos).

### (d) Overlap de 100 caracteres
Garante continuidade de contexto nas fronteiras quando um parágrafo longo precisa ser dividido (20% do chunk, valor usual de partida). Deve ser calibrado com o gabarito de avaliação.

### (e) Embeddings: proprietário × open source

| Critério | Proprietário (ex.: OpenAI `text-embedding-3-small`) | Open source (ex.: `BAAI/bge-m3`, `multilingual-e5`) |
|---|---|---|
| Sensibilidade dos dados | Texto sai do ambiente do banco para a nuvem do fornecedor | Roda dentro da infraestrutura do banco (VPC / servidores no Brasil) |
| Qualidade em português | Muito boa | Boa a muito boa (modelos multilíngues) |
| Custo | Por token, previsível em baixo volume | Custo de GPU/CPU e operação própria |
| Operação | Zero | Exige MLOps |
| Conformidade (LGPD / BCB) | Exige contrato, avaliação de transferência e DPA | Mais simples de demonstrar |

**Escolha:** o **protótipo** usa embeddings proprietários porque o dataset é **fictício**. Para **produção**, a recomendação é **open source multilíngue auto-hospedado**, porque dados bancários são sensíveis e a política interna exige armazenamento no Brasil (política id 27). O código troca de provedor por variável de ambiente (`PROVEDOR`).

### (f) Vector store: FAISS × ChromaDB × Supabase

| Critério | FAISS | ChromaDB | Supabase (pgvector) |
|---|---|---|---|
| Natureza | Biblioteca de índice (Meta) | Banco vetorial leve, com persistência | Postgres gerenciado + extensão vetorial |
| Metadados / filtros | Limitado (você implementa) | Nativo (`filter`) | SQL completo + Row Level Security |
| Persistência e backup | Manual (arquivos) | Local/servidor | Backup, réplicas, controle de acesso |
| Escala | Excelente (índices ANN, GPU) | Média | Boa; evolui junto com o Postgres |
| Esforço para prototipar | Médio | **Baixo** | Médio |

**Escolha:** **ChromaDB** no protótipo (instalação simples, persistência local, filtro por metadados nativo). Para produção, **Supabase/pgvector** (ou Postgres equivalente): auditoria, backups e controle de acesso por linha atendem à exigência de governança, e o `nivel_acesso` vira política de segurança no banco.

### (h) Re-ranking
A busca vetorial é rápida, mas imprecisa. Recupera-se um conjunto maior (8) e usa-se o LLM para dar nota de relevância; só os 4 melhores entram no prompt. Isso reduz ruído, custo de tokens e risco de alucinação.

### (j) Rastreabilidade
A resposta devolve `source_documents` com `id`, `dominio`, `secao`, `nivel_acesso` e `categoria`, o que permite à pessoa auditora ver em qual política cada afirmação se apoiou.

## Como ler este diagrama (versão não técnica)
1. **Indexação:** o banco "organiza a biblioteca": lê as políticas, divide em fichas, anota etiquetas (domínio, seção, quem pode ver) e guarda tudo num catálogo que busca por significado.
2. **Consulta:** quando alguém pergunta, o sistema acha as fichas mais parecidas, escolhe as 4 melhores e só então pede ao LLM que redija a resposta, **mostrando as fichas usadas**.
