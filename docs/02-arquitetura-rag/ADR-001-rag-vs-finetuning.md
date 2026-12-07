# ADR-001: RAG como estratégia de especialização do LLM no Bytebank

- **Status:** aceito
- **Data:** 2026-12-07
- **Decisores:** Product Owner de IA, Engenheiro(a) de IA, DPO, Líder de IA

## Contexto

O chatbot precisa responder dúvidas sobre políticas de conta, cartão, segurança e suporte. As regras **mudam com frequência** (tarifas, limites, prazos regulatórios), existem **níveis de acesso** (`publico`, `interno`, `restrito`) e as respostas precisam ser **auditáveis**. O LLM base não conhece as regras internas do banco.

## Decisão

Adotar **RAG** (Retrieval-Augmented Generation) como mecanismo principal de especialização. **Fine-tuning** fica reservado a necessidades de **tom e formato**, e não de conhecimento factual.

## (a) Por que RAG e não fine-tuning

| Critério | RAG | Fine-tuning |
|---|---|---|
| **Custo inicial** | Baixo: indexar documentos e usar um LLM existente | Alto: curar dataset, treinar (GPU ou serviço pago), validar |
| **Custo recorrente** | Embeddings, armazenamento e tokens de contexto extras a cada consulta | Menor por consulta, mas **retreino a cada mudança relevante** |
| **Atualização de conhecimento** | **Imediata**: reindexar o trecho alterado | Lenta: precisa retreinar e revalidar o modelo |
| **Rastreabilidade** | Alta: cita os trechos usados | Baixa: conhecimento diluído nos pesos |
| **Controle de acesso** | Filtro por metadado na recuperação | Difícil: o modelo "sabe" tudo que viu no treino |
| **Alucinação factual** | Reduz (resposta ancorada em contexto), mas não elimina | Não elimina; pode até reforçar padrões errados |
| **Casos de uso ideais** | Consulta a políticas, FAQ, documentos que mudam | Estilo/tom de voz, formatos de saída rígidos, tarefas fixas |

**Trade-offs reais do RAG (não é "sempre melhor"):** latência maior (busca + re-ranking + geração); qualidade depende de chunking e recuperação; mais tokens por chamada; pode falhar em perguntas que exigem raciocínio sobre muitos documentos ao mesmo tempo. **Quando fine-tuning ganha:** domínio estável e restrito, necessidade de latência/custo mínimos por chamada, ou padrão de linguagem muito específico. Os dois podem ser combinados (modelo ajustado ao tom + RAG para os fatos).

**Para o Bytebank:** as tarifas e os limites mudam, a rastreabilidade é exigência e não há orçamento nem necessidade de retreino frequente, então o RAG é a escolha adequada.

## (b) Critérios para escolher o modelo de embeddings

| Critério | Por que importa | Como avaliamos |
|---|---|---|
| **Janela de contexto (tokens de entrada)** | Define o maior chunk que cabe sem truncar. Com chunks de ~500 caracteres (~150 tokens) qualquer modelo atende; para PDFs longos, precisa de janela maior (ex.: 8k). | Tamanho máximo do chunk × limite do modelo |
| **Dimensão do vetor** | Mais dimensões podem capturar mais nuance, mas aumentam armazenamento e latência da busca. | Teste de recall@k no gabarito com 2–3 dimensões candidatas |
| **Suporte multilíngue / português** | Perguntas e políticas estão em português (siglas, moeda, termos jurídicos). | Avaliação em pares pergunta-trecho em português |
| **Modelo proprietário × open source** | Dados bancários são sensíveis; residência dos dados importa. | Parecer do DPO; ver [diagrama](diagrama-rag.md) |
| **Custo e latência** | Impacta indexação e cada consulta. | Estimativa por milhão de tokens / throughput |
| **Estabilidade de versão** | Trocar o modelo exige **reindexar tudo** (vetores de modelos diferentes não são comparáveis). | Versão do modelo registrada nos metadados da coleção |

> Valores de janela e dimensão de cada modelo mudam entre versões: conferir a documentação vigente do fornecedor antes de fixar a escolha.

## (c) Estratégia de metadados dos chunks

Cada chunk carrega:

| Metadado | Origem | Uso na recuperação |
|---|---|---|
| `id` | CSV | Rastrear o trecho de política exato |
| `dominio` | CSV (`conta_corrente`, `cartao_credito`, `suporte`, `rh`, `seguranca`) | Filtrar por área; apoiar o roteador multiagente |
| `secao` | CSV | Ajudar na explicação ("conforme a seção *anuidade*…") |
| `nivel_acesso` | CSV (`publico` / `interno` / `restrito`) | **Controle de acesso**: o chatbot de clientes só enxerga `publico` |
| `categoria` | Calculada por palavras-chave (`tarifas`, `seguranca`, `abertura`, `cartao`, `rh`, `suporte`, `conta`) | Filtros temáticos e análises de lacunas de conhecimento |
| `chunk_id` | Gerado | Depuração e reindexação incremental |

**Como melhoram a filtragem:** a busca vetorial é aproximada; os metadados dão uma **restrição exata**. Exemplo: para o cliente perguntar "tarifa da conta", filtra-se `nivel_acesso = publico` e `dominio = conta_corrente` *antes* de ordenar por similaridade. Assim o chunk interno de "migração para Premium" (id 4) não vaza, e o retriever não perde espaço do `k` com trechos de RH.

## Consequências

**Positivas:** atualização rápida do conhecimento, respostas auditáveis, controle de acesso na recuperação, custo inicial baixo.
**Negativas / riscos:** latência maior, dependência da qualidade do chunking e do retriever (mitigada por avaliação contínua), trocar o modelo de embeddings exige reindexação.
**Revisão:** reavaliar se o volume ou a latência exigirem fine-tuning de um modelo pequeno para tom e formato.
