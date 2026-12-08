# 🏦 Bytebank · Ecossistema de agentes de IA para atendimento digital

> Governança, RAG sobre políticas internas e arquitetura multiagente (A2A + MCP + Human-in-the-Loop) para um banco digital fictício. Projeto do **Checkpoint Especialista em IA · Nível 2** (Alura).

![Arquitetura multiagente](docs/img/arquitetura-multiagente.png)

## A história

Um chatbot que erra o prazo de contestação de uma fraude ou a anuidade de um cartão não é só um bug: é reclamação formal, risco regulatório e perda de confiança. A equipe de inovação do Bytebank queria atendimento por IA, mas com três exigências: **responder só com base nas políticas do banco**, **mostrar de onde veio cada resposta** e **deixar uma pessoa decidir o que é de alto risco**.

Este repositório documenta e prototipa esse caminho, em quatro etapas:

| Etapa | O que foi feito | Onde está |
|---|---|---|
| 1. Governança | Equipe de IA (9 papéis + carreira em Y), princípios éticos, alucinações e LLM Ops | [`docs/01-governanca/`](docs/01-governanca/) |
| 2. Arquitetura RAG | Diagrama completo, glossário (21 termos) e ADR (RAG × fine-tuning) | [`docs/02-arquitetura-rag/`](docs/02-arquitetura-rag/) |
| 3. Pipeline RAG | Ingestão, ChromaDB, re-ranking, avaliação com gabarito | [`src/rag/`](src/rag/) · [`docs/03-pipeline-rag/`](docs/03-pipeline-rag/) |
| 4. Multiagente | Diagrama A2A/MCP/HITL, protocolos e protótipo LangGraph + Gradio | [`docs/04-multiagente/`](docs/04-multiagente/) · [`src/agentes/`](src/agentes/) |

## Arquitetura RAG

![Pipeline RAG](docs/img/arquitetura-rag.png)

- **Dataset:** 50 políticas fictícias (`data/politicas_bytebank.csv`) em 5 domínios, com `nivel_acesso` (`publico` / `interno`).
- **Chunking:** `RecursiveCharacterTextSplitter` (`chunk_size=500`, `chunk_overlap=100`). Cada política é um parágrafo curto, então vira um chunk; o splitter fica pronto para documentos longos.
- **Metadados:** `id`, `dominio`, `secao`, `nivel_acesso` + `categoria` semântica por palavras-chave + `chunk_id`.
- **Recuperação:** ChromaDB persistente, similaridade, **8 candidatos → re-ranking pelo LLM (nota 0–10) → 4 melhores**.
- **Rastreabilidade:** cada resposta devolve os `source_documents`.
- **Controle de acesso:** filtro por `nivel_acesso` aplicado na recuperação (`criar_retriever(nivel_acesso=["publico"])`), antes de o LLM ver o texto.

## Arquitetura multiagente

Supervisor/roteador (LangGraph) classifica a intenção e delega, via **A2A**, a três agentes isolados (`conta_corrente`, `cartao_credito`, `suporte`) descobertos por **Agent Cards**. Os agentes usam um servidor **MCP** com separação rígida: **ferramentas = mutações**, **recursos = leituras**. Decisões de alto risco (ex.: cartão Platinum) pausam o grafo com `interrupt_before` até uma pessoa analista decidir. Detalhes em [`protocolos-e-decisoes.md`](docs/04-multiagente/protocolos-e-decisoes.md).

![Fluxo HITL](docs/img/fluxo-hitl-platinum.png)

## Como executar

```bash
git clone <este-repositorio> && cd bytebank-agentes-ia
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # escolha PROVEDOR e preencha a chave
```

| Comando | O que faz |
|---|---|
| `python -m src.rag.ingestao` | Carrega o CSV, gera chunks e persiste o ChromaDB |
| `python -m scripts.demo_recuperacao` | 3 perguntas (conta, cartão, LGPD) com `source_documents` e metadados |
| `python -m src.rag.avaliacao` | Gabarito de 10 perguntas, com e sem RAG, LLM como juiz → `docs/03-pipeline-rag/resultados_avaliacao.md` |
| `python -m src.agentes.grafo` | Grafo multiagente + 3 testes de domínios diferentes |
| `python -m src.agentes.grafo_hitl` | Pausa e retomada na aprovação do Platinum |
| `python app.py` | Interface Gradio (pergunta → intenção + resposta) |
| `python -m scripts.gerar_planilhas` | Regera as planilhas `.xlsx` (importáveis no Google Sheets) |

**Provedores** (`PROVEDOR` no `.env`): `openai` (gpt-4o-mini + text-embedding-3-small), `gemini`, ou `offline` (sem API; embeddings por hashing e LLM simulado por regras, útil para testar o encanamento e rodar em CI).

## Resultados da avaliação

A tabela completa está em [`docs/03-pipeline-rag/resultados_avaliacao.md`](docs/03-pipeline-rag/resultados_avaliacao.md).

Rodada real com `PROVEDOR=gemini` (LLM `gemini-3.5-flash-lite`), 10 perguntas, Gemini como juiz, em 2026-12-08:

| Abordagem | Acertos |
|---|---|
| Sem RAG (prompt direto) | 3/10 (30%) |
| Com RAG (8 → rerank → 4) | 10/10 (100%) |

Sem RAG, o modelo respondeu com valores inventados (por exemplo, 4 TEDs gratuitas em vez de 5, e 90 dias para contestar em vez de 48 horas). São poucas perguntas e o juiz é um LLM, então o resultado mostra a diferença entre as abordagens, não uma garantia de qualidade. O modo `offline` continua útil só para testar o encanamento sem API.

## Desafios e aprendizados

- **Chunking importa mais do que parece:** fatias de 30 caracteres cortam regras no meio ("…no míni | mo 2 anos…") e o LLM responde de forma incoerente. Parágrafos + overlap preservam o sentido.
- **Recuperar não é responder:** a busca vetorial traz candidatos plausíveis (nos testes offline, chunks internos de desconto ficaram acima da regra pública de anuidade; com o Gemini, o re-ranking trouxe a regra certa nos 4 primeiros em todas as perguntas). O re-ranking e a avaliação com gabarito expõem isso.
- **Segurança na recuperação, não no prompt:** `nivel_acesso` filtra antes do LLM; pedir ao modelo para "não revelar" não é controle.
- **Ferramentas ≠ recursos:** separar mutações de leituras no MCP simplifica auditoria e aprovação.
- **Humano no ponto certo:** o `interrupt_before` impede a mutação até a decisão, com snapshot do estado para auditoria.
- **Honestidade na avaliação:** um modo de teste sem API é útil, mas só mede o encanamento.

## Limitações conhecidas

- Os agentes especializados do protótipo são **simulados** (respostas fixas); não há serviços A2A nem servidor MCP reais.
- O checkpointer do HITL é em memória; em produção use Postgres/Redis.
- Dataset fictício (50 trechos); sem dados de clientes.
- Os caminhos `openai` e `gemini` estão implementados, mas **não foram executados** com chaves reais no desenvolvimento deste repositório.

## Estrutura

```
├── app.py                      # interface Gradio
├── data/politicas_bytebank.csv
├── docs/                       # entregáveis das etapas 1 a 4 (+ img/ com os diagramas)
├── scripts/                    # demo de recuperação e geração de planilhas
└── src/
    ├── provedores.py           # openai | gemini | offline
    ├── rag/                    # ingestão, cadeia RAG, avaliação
    └── agentes/                # grafo multiagente e HITL
```

## Tecnologias

Python · LangChain · ChromaDB · LangGraph · Gradio · Pydantic · OpenAI / Gemini · Mermaid · openpyxl
