# Protocolos de comunicação e decisões: arquitetura multiagente

Diagrama: [`arquitetura-multiagente.md`](arquitetura-multiagente.md).

---

## (a) A2A × MCP: comparação e onde cada um entra

| Aspecto | **MCP** (Model Context Protocol) | **A2A** (Agent2Agent) |
|---|---|---|
| **Foco** | Conectar um agente/LLM a **ferramentas, dados e prompts** (agente ↔ sistema) | Conectar **agentes entre si** (agente ↔ agente), inclusive de equipes ou fornecedores diferentes |
| **Statefulness** | Em geral por chamada: a ferramenta executa e devolve o resultado | **Com estado de tarefa**: cada tarefa tem ciclo de vida (enviada, em execução, aguardando entrada, concluída, falha) e pode ser retomada |
| **Complexidade** | Menor: contrato simples de ferramentas/recursos/prompts | Maior: descoberta (Agent Cards), tarefas de longa duração, múltiplas formas de conectividade, autenticação entre serviços |
| **Unidade de troca** | Chamada de ferramenta, leitura de recurso, template de prompt | Mensagens e artefatos de uma tarefa delegada |
| **Casos de uso** | Consultar saldo, ler fatura, criar conta, solicitar cartão | Supervisor delega "explicar a fatura" ao agente de cartão; agente de cartão pede dado ao agente de conta |
| **Descoberta** | Servidor MCP lista suas ferramentas/recursos | Agent Card descreve o agente (nome, URL, skills, versão) |

**Regra prática:** *MCP é o "braço" do agente (o que ele usa); A2A é a "conversa" entre agentes (com quem ele colabora).* Os dois se complementam e não competem.

**No Bytebank:**
- **A2A** liga o **supervisor aos três agentes** especializados: cada agente é um serviço isolado, com deploy e escala independentes, descoberto pelo **catálogo de Agent Cards**.
- **MCP** liga **cada agente aos sistemas do banco** por um servidor MCP único, com separação rígida: **ferramentas = mutações** (`criar_conta`, `solicitar_cartao`), **recursos = leituras** (`consultar_saldo`, `consultar_fatura`) e **prompts** versionados. Segurança aprova a lista de ferramentas; o agente só vê o que o servidor MCP expõe.

---

## (b) Conectividade do A2A: polling × SSE × webhook

| Mecanismo | Como funciona | Quando usar | Custo / risco |
|---|---|---|---|
| **Polling** | O cliente consulta periodicamente o status da tarefa | Tarefas curtas e previsíveis; infraestrutura simples | Tráfego desperdiçado; latência até a próxima consulta |
| **SSE (streaming)** | Conexão aberta; o servidor envia atualizações em tempo real | Conversas interativas, resposta parcial para o usuário | Conexão longa por cliente; difícil em redes restritivas |
| **Webhook (push)** | O agente chama uma URL do cliente quando há novidade | Tarefas **longas ou assíncronas**, que dependem de pessoas | Cliente precisa expor endpoint seguro (assinatura, idempotência) |

**Escolha por agente:**

| Agente | Mecanismo | Justificativa |
|---|---|---|
| `conta_corrente` | **Polling** | Tarefas rápidas (simular empréstimo, consultar regra); a simplicidade vale mais que a latência de poucos segundos. |
| `cartao_credito` | **Webhook** | Solicitações podem passar por **HITL** e levar minutos ou horas; manter conexão aberta seria desperdício. O agente notifica quando a decisão chegar. |
| `suporte` | **SSE (streaming)** | Atendimento conversacional: a pessoa vê a resposta sendo construída e perguntas de esclarecimento fluem em tempo real. |

---

## (c) Os três tipos de memória aplicados ao chatbot bancário

| Memória | O que guarda | Aplicação no Bytebank | Onde vive |
|---|---|---|---|
| **Semântica** | **Fatos** e conhecimento geral estáveis | Políticas (anuidade, limites, prazos), glossário, perfil de produto. É o que o RAG consulta. | Vector store (ChromaDB/pgvector) + banco de dados |
| **Episódica** | **Experiências passadas**: o que aconteceu em interações anteriores | "Este cliente já contestou uma transação ontem", resumo da conversa anterior, resultado de pedidos de cartão. Evita repetir perguntas e permite continuidade. | Histórico de conversas / resumos, com retenção e minimização definidas pelo DPO |
| **Procedural** | **Como fazer**: regras, rotinas e instruções de comportamento | Prompts de sistema, regras de roteamento, passo a passo de bloqueio de cartão, política de quando escalar para humano. | Prompts versionados (MCP `prompts`) e configuração do grafo |

**Cuidado LGPD:** memória episódica contém dados pessoais, então precisa de base legal, prazo de retenção, mascaramento e exclusão a pedido do titular (política id 28).

---

## (d) Fluxo de Human-in-the-Loop: aprovação do cartão Platinum

**Regra (política id 8):** Platinum exige renda comprovada mínima de R$ 15.000 mensais ou investimentos acima de R$ 100.000. A decisão final é humana.

```mermaid
sequenceDiagram
    autonumber
    actor C as Pessoa cliente
    participant S as Supervisor (BFA)
    participant AC as Agente cartao_credito
    participant M as Servidor MCP
    participant K as Checkpointer (snapshots)
    actor H as Pessoa analista

    C->>S: "Quero o cartão Platinum"
    S->>AC: A2A: tarefa solicitar_cartao
    AC->>M: MCP (recurso): consultar renda/investimentos
    M-->>AC: dados de elegibilidade
    AC->>AC: pré-análise automática
    Note over AC,K: interrupt_before = "aprovacao_humana"
    AC->>K: SNAPSHOT do estado (thread_id)
    AC-->>S: tarefa "aguardando entrada" (webhook)
    S-->>C: "Seu pedido está em análise"
    K-->>H: tarefa de aprovação + contexto
    alt Aprova
        H->>K: update_state(decisao_humana="aprovar")
        K->>AC: retoma (invoke(None, thread_id))
        AC->>M: MCP (ferramenta): solicitar_cartao
        M-->>AC: protocolo gerado
        AC-->>S: tarefa concluída
        S-->>C: "Cartão aprovado"
    else Nega ou cancela
        H->>K: update_state(decisao_humana="negar")
        K->>AC: retoma e finaliza sem executar a mutação
        AC-->>S: tarefa concluída (negada)
        S-->>C: "Não foi possível aprovar"
    end
```

**Passo a passo:**
1. **`interrupt_before`**: o grafo é compilado com `interrupt_before=["aprovacao_humana"]`. A execução **para antes** de o nó rodar, ou seja, antes de qualquer mutação.
2. **Snapshot**: o estado completo (cliente, renda, score, resultado parcial) é gravado no checkpointer com um `thread_id`; sobrevive a reinícios (em produção: Postgres/Redis, não memória).
3. **Decisão humana**: a pessoa analista vê o contexto e decide. A decisão entra no estado via `update_state` e fica na trilha de auditoria (quem, quando, justificativa).
4. **Retomada ou cancelamento**: `invoke(None, config)` continua do ponto exato. Se negada, o grafo termina **sem executar** `solicitar_cartao`.

Implementação executável em [`src/agentes/grafo_hitl.py`](../../src/agentes/grafo_hitl.py).

**Outros pontos de HITL previstos:** contestação de fraude acima de valor-limite; aprovação de limite acima de R$ 20.000 (Gold) ou aumento fora da janela de 6 meses; qualquer resposta com confiança baixa no verificador.

---

## Riscos e mitigação

| Risco | Mitigação |
|---|---|
| Classificação de intenção errada | Saída fora do contrato cai em `suporte` (escala para humano); monitorar matriz de confusão |
| Agente chamar mutação indevida | Lista de ferramentas aprovada por Segurança; mutações sensíveis atrás de HITL |
| Prompt injection via texto do cliente | Entrada tratada como dado; ferramentas com escopo mínimo; validação de parâmetros (Pydantic) |
| Vazamento de dados pessoais em logs/prompts | Mascaramento antes do LLM; retenção mínima; revisão do DPO |
| Dependência de um provedor de LLM | Camada de provedores (`PROVEDOR`), com fallback |
