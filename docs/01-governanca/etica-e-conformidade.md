# Princípios éticos e conformidade: IA no Bytebank

> **Pergunta-chave:** como estruturar a governança de um projeto de IA em um banco digital, definindo papéis, princípios éticos e estratégia de portfólio, de modo que o projeto seja sustentável e auditável?
>
> **Resposta em uma frase:** nomeando responsáveis por cada decisão (planilha da equipe), transformando princípios éticos em controles verificáveis (este documento) e deixando rastro de tudo que o agente lê, decide e responde.

Time e carreira: [`equipe-ia-bytebank.xlsx`](equipe-ia-bytebank.xlsx).

---

## 1. Princípios éticos aplicáveis

Cada princípio vira um **controle concreto**, para que possa ser auditado e não fique só no discurso.

| Princípio | O que significa no Bytebank | Controle concreto |
|---|---|---|
| **Privacidade / LGPD** | Tratar o mínimo de dados pessoais, com base legal e finalidade definidas (Lei 13.709/2018). | O corpus do RAG não contém dados de clientes. Mascaramento de CPF, conta e cartão antes de qualquer chamada a LLM externo. Retenção de logs definida pelo DPO. Direito de exclusão em até 15 dias úteis (política id 28). |
| **Imparcialidade** | O agente não pode tratar clientes de forma discriminatória (ex.: sugerir crédito com base em perfil demográfico). | O agente **não decide crédito**: ele informa regras. A decisão de crédito fica em motor de risco auditável, com Human-in-the-Loop acima de limite. Testes de regressão com perguntas equivalentes variando só o perfil do cliente. |
| **Transparência** | A pessoa sabe que fala com uma IA, e sabe de onde veio a informação. | Aviso explícito de atendimento por IA. Toda resposta do RAG retorna os `source_documents` (id, domínio, seção). |
| **Explicabilidade** | É possível explicar por que o agente respondeu aquilo. | Snapshots do grafo (estado de cada nó), score de re-ranking e prompt final armazenados por conversa. A pessoa auditora reconstrói o caminho: intenção → agente → chunks → resposta. |
| **Reprodutibilidade** | O mesmo experimento gera o mesmo resultado. | Dataset versionado, `chunk_size`/`overlap`/`k` em código, `temperature=0`, versões fixadas em `requirements.txt`, avaliação com gabarito fixo (`docs/03-pipeline-rag/`). |
| **Responsabilidade** | Há pessoas nomeadas respondendo pelo sistema. | RACI: Product Owner decide escopo; DPO valida privacidade; Segurança aprova ferramentas MCP; Líder de IA aprova a ida à produção. Comitê de ética revisa incidentes. |

**Níveis de acesso como controle de privacidade.** O CSV traz `nivel_acesso` (`publico`, `interno`, `restrito`). O chatbot de clientes consulta o vector store com filtro `nivel_acesso = publico`; um assistente interno de RH usaria `interno`. O filtro é aplicado **na recuperação**, antes de o LLM ver o texto. Não depende de o LLM "se comportar".

---

## 2. Como o Bytebank trata alucinações

**Alucinação** é uma resposta fluente e convincente, mas factualmente incorreta ou inventada. Não é um erro de processamento: o texto é bem formado e por isso é perigoso. Em um banco, informar prazo, taxa ou limite errado gera dano financeiro, reclamação formal e risco regulatório.

### 2.1 Os três fatores que contribuem

| Fator | Por que causa alucinação | Exemplo no Bytebank |
|---|---|---|
| **1. Dados de treinamento** (lacunas, desatualização, ruído, viés) | O modelo nunca viu as regras internas do Bytebank e pode ter aprendido padrões de outros bancos. | Sem contexto, o LLM "completa" a anuidade do Gold com um valor típico de mercado, não o real (R$ 29,90). |
| **2. Natureza probabilística do modelo** | O LLM prevê o próximo token mais provável, não consulta uma base de fatos nem verifica o que diz. Fluência não implica verdade. | A frase "O prazo de TED é de 24 horas" soa natural, mesmo que a política seja outra. |
| **3. Prompt, contexto e parâmetros de inferência** | Perguntas ambíguas, contexto ausente ou incompleto, `temperature` alta e instruções que não permitem "não sei" empurram o modelo a inventar. | Um prompt sem a instrução "responda só com o contexto" leva o modelo a preencher lacunas. |

### 2.2 Técnicas de mitigação adotadas

1. **RAG com fonte rastreável.** O LLM responde só com os trechos recuperados e cita os `source_documents`. Se o contexto não tiver a resposta, o prompt manda dizer que não encontrou. (Implementado em `src/rag/cadeia.py`.)
2. **Curadoria e normalização da base.** Documentos de política revisados, versionados e com nomes/termos normalizados; metadados (`dominio`, `secao`, `nivel_acesso`, `categoria`) para filtrar e evitar trechos fora de escopo.
3. **Verificador automático (guardrail).** Antes de enviar, cruza números e prazos da resposta com os trechos recuperados; se um valor da resposta não aparece no contexto, bloqueia ou escala para humano.
4. **Re-ranking.** Reduz o ruído no contexto: só os 4 trechos mais relevantes chegam ao LLM.
5. **Parâmetros conservadores.** `temperature=0` nas respostas factuais.
6. **Human-in-the-Loop** para decisões de alto impacto (aprovação de crédito, contestação de fraude).
7. **Fine-tuning** apenas para tom e formato, **nunca** como única defesa contra alucinação factual: ele não atualiza regras que mudam e não elimina a invenção.

> Nenhuma técnica isolada resolve. A estratégia é **combinar** as camadas: dados curados reduzem a fonte de erro, o RAG ancora a resposta, o verificador captura falhas em tempo real e a revisão humana cobre o risco residual.

---

## 3. Os quatro pilares de LLM Ops aplicados ao contexto bancário

| Pilar | Foco | Aplicação no Bytebank |
|---|---|---|
| **Gerenciamento** | Controlar versões, acessos, custos e ciclo de vida de modelos, prompts e dados. | Prompts e configurações do RAG versionados no Git; registro de qual modelo/versão respondeu cada conversa; gestão de chaves em cofre de segredos; inventário de modelos aprovados pelo Risco e pelo DPO; controle de acesso por papel. |
| **Otimização** | Equilibrar custo, latência e qualidade. | Modelo pequeno (ex.: `gpt-4o-mini`) para classificação e re-ranking; modelo maior só quando necessário; cache de perguntas frequentes (ex.: "limite do Pix noturno"); `k` e `chunk_size` ajustados por experimento; limite de tokens por conversa. |
| **Automação** | Pipelines repetíveis de ingestão, teste e deploy. | CI que, a cada mudança de política, reingere o CSV, reconstrói o índice e roda a avaliação; deploy automatizado dos agentes; reindexação agendada; *rollback* de prompt. |
| **Qualidade** | Medir e garantir que o sistema responde bem e com segurança. | Gabarito de avaliação (LLM como juiz + revisão humana amostral); métricas de recuperação, taxa de "não encontrei", taxa de escalonamento humano; testes de *prompt injection*; monitoramento de deriva e alertas quando a taxa de acerto cair abaixo da meta. |

---

## 4. Evidências de auditoria (o que fica registrado)

- Entrada mascarada, intenção classificada, agente acionado, chunks recuperados (ids) e scores.
- Prompt final e resposta, versão do modelo e dos prompts.
- Decisões humanas (quem, quando, o quê) nos pontos de HITL.
- Resultado da avaliação por versão do corpus.
