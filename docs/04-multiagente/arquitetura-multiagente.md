# Arquitetura multiagente do Bytebank

> **Pergunta-chave:** como projetar uma arquitetura multiagente com roteamento inteligente, protocolos padronizados (A2A e MCP) e pontos de intervenção humana, garantindo escalabilidade e governança?

As letras **(a)–(h)** dos nós correspondem aos itens do enunciado. Texto completo das decisões em [`protocolos-e-decisoes.md`](protocolos-e-decisoes.md).

```mermaid
flowchart TB
    U(["Pessoa cliente"])

    subgraph FE["(a) Front-end"]
        UI["Gradio / Streamlit<br/>chat + intenção detectada"]
    end

    subgraph BFA["(b) BFA · Backend for Agents"]
        SUP["Supervisor / Roteador<br/>LangGraph StateGraph<br/>classifica intenção e sintetiza a resposta"]
        SNAP[("(h) Snapshots<br/>checkpointer: estado após cada nó<br/>e antes de cada pausa HITL")]
    end

    CARD["(d) Catálogo de agentes<br/>Agent Cards: nome · descrição<br/>URL · skills · versão"]

    subgraph AG["(c) Agentes especializados · serviços isolados"]
        direction LR
        A1["conta_corrente<br/>v1.0.0"]
        A2["cartao_credito<br/>v1.0.0"]
        A3["suporte<br/>v1.0.0"]
    end

    HITL{{"(g) HUMAN-IN-THE-LOOP<br/>crédito acima do limite<br/>contestação de fraude"}}
    HUM(["Pessoa analista"])

    subgraph MCP["(f) Servidor MCP do Bytebank"]
        direction LR
        T["FERRAMENTAS<br/>(mutações)<br/>criar_conta<br/>solicitar_cartao"]
        R["RECURSOS<br/>(leitura)<br/>consultar_saldo<br/>consultar_fatura"]
        P["PROMPTS<br/>templates<br/>versionados"]
    end

    RAG[("RAG de políticas<br/>ChromaDB / pgvector")]

    U <--> UI
    UI <--> SUP
    SUP -.->|"descobre agentes"| CARD
    SUP -.->|"grava"| SNAP
    SUP <==>|"(e) A2A: delega tarefa e recebe resultado<br/>polling · SSE · webhook"| AG
    A2 -->|"interrupt_before"| HITL
    HITL <--> HUM
    HITL -.->|"snapshot"| SNAP
    AG -->|"MCP"| MCP
    AG -->|"consulta de política"| RAG
```

## Legenda

| Item | Elemento | Observação |
|---|---|---|
| (a) | **Front-end** (Gradio/Streamlit) | Mostra resposta e intenção detectada; não contém regra de negócio |
| (b) | **BFA** com supervisor/roteador | Único ponto de entrada: autentica, classifica a intenção, roteia e sintetiza |
| (c) | **Três agentes isolados** | `conta_corrente`, `cartao_credito`, `suporte`, cada um com deploy, escala e contexto próprios |
| (d) | **Catálogo com Agent Cards** | Descoberta dinâmica; adicionar agente = publicar um card |
| (e) | **A2A** | Supervisor → agentes; tarefas com ciclo de vida |
| (f) | **Servidor MCP** | Regra de ouro: **ferramentas fazem mutações; recursos fazem leituras** |
| (g) | **HITL** | Pausa o fluxo e aguarda decisão humana |
| (h) | **Snapshots** | Capturados após cada nó do supervisor e imediatamente **antes** de cada pausa HITL |

## Agent Cards (exemplo)

Publicado por cada agente e lido pelo catálogo (o caminho de descoberta segue a especificação A2A vigente; conferir a versão adotada).

```json
{
  "name": "agente-cartao-credito",
  "description": "Atende dúvidas e solicitações sobre cartões Silver, Gold e Platinum: anuidade, limite, fatura, bloqueio, Rewards.",
  "url": "https://agentes.bytebank.internal/cartao-credito/a2a",
  "version": "1.0.0",
  "capabilities": { "streaming": true, "pushNotifications": true },
  "skills": [
    { "id": "consultar_politica_cartao", "name": "Consultar política do cartão", "description": "Responde com base no RAG de políticas, citando as fontes." },
    { "id": "solicitar_cartao", "name": "Solicitar cartão", "description": "Abre solicitação; Platinum exige aprovação humana." },
    { "id": "consultar_fatura", "name": "Consultar fatura", "description": "Leitura da fatura via recurso MCP." }
  ]
}
```

| Agente | Skills | Protocolo de conectividade (ver doc) |
|---|---|---|
| `conta_corrente` | consultar_politica_conta, simular_emprestimo, criar_conta | Polling |
| `cartao_credito` | consultar_politica_cartao, solicitar_cartao, consultar_fatura | Webhook (por causa do HITL) |
| `suporte` | consultar_canais, abrir_chamado, registrar_reclamacao | SSE (streaming) |

## Separação MCP

| Tipo | Nome | Efeito | Exige HITL? |
|---|---|---|---|
| Ferramenta (mutação) | `criar_conta` | Cria conta | Não (KYC automatizado) |
| Ferramenta (mutação) | `solicitar_cartao` | Abre solicitação de cartão | **Sim**, para Platinum ou acima do limite |
| Recurso (leitura) | `consultar_saldo` | Lê saldo | Não |
| Recurso (leitura) | `consultar_fatura` | Lê fatura | Não |
| Prompt | `prompt_atendimento_cartao` etc. | Template versionado | Não |

## Protótipo correspondente no código

- Supervisor + agentes simulados + síntese: [`src/agentes/grafo.py`](../../src/agentes/grafo.py)
- Pausa e retomada HITL: [`src/agentes/grafo_hitl.py`](../../src/agentes/grafo_hitl.py)
- Interface: [`app.py`](../../app.py)

### Grafo do protótipo (gerado por `grafo.get_graph().draw_mermaid()`)

```mermaid
graph TD;
    __start__([__start__]) --> classificar_intencao;
    classificar_intencao -.-> agente_conta_corrente;
    classificar_intencao -.-> agente_cartao_credito;
    classificar_intencao -.-> agente_suporte;
    agente_conta_corrente --> sintese;
    agente_cartao_credito --> sintese;
    agente_suporte --> sintese;
    sintese --> __end__([__end__]);
```
