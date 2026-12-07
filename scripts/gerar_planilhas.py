"""Gera as planilhas das etapas 1 e 2 (.xlsx, importáveis no Google Sheets).

Uso: python -m scripts.gerar_planilhas
"""

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

RAIZ = Path(__file__).resolve().parents[1]

CABECALHO_FILL = PatternFill("solid", fgColor="1F3A5F")
CABECALHO_FONT = Font(bold=True, color="FFFFFF")


def escrever(ws, cabecalho, linhas, larguras):
    ws.append(cabecalho)
    for linha in linhas:
        ws.append(linha)
    for c in ws[1]:
        c.fill, c.font = CABECALHO_FILL, CABECALHO_FONT
        c.alignment = Alignment(vertical="center", wrap_text=True)
    for i, w in enumerate(larguras, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(vertical="top", wrap_text=True)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


# --------------------------------------------------------------------------- #
# Etapa 1: composição do time + carreira em Y
# --------------------------------------------------------------------------- #
EQUIPE = [
    ("Engenheiro(a) de Dados",
     "Constrói e mantém pipelines de ingestão, limpeza e versionamento dos documentos (políticas, FAQ, regras de cartão); garante qualidade, linhagem e atualização do corpus que alimenta o RAG.",
     "Pl", "Fornece o dado confiável: sem corpus atualizado e versionado, o RAG responde com política vencida.",
     "Cozinha: é quem recebe e prepara os ingredientes. Em banco, o corpus muda com circulares do Bacen e novas tarifas."),
    ("Analista de Dados",
     "Monta dashboards e análises de uso do chatbot (perguntas sem resposta, temas mais frequentes, taxa de escalonamento humano); apoia a definição de métricas de negócio.",
     "Jr", "Mede o valor entregue e aponta lacunas no conhecimento (perguntas recorrentes sem fonte).",
     "Mostra à diretoria se o chatbot reduz chamados e onde o corpus precisa crescer."),
    ("Cientista de Dados",
     "Modela e avalia comportamento: qualidade de recuperação, testes A/B de prompts e chunking, classificação de intenção, detecção de padrões de falha; define o gabarito de avaliação.",
     "Pl", "Desenha a avaliação (gabarito, LLM como juiz, métricas de recuperação) e analisa regressões.",
     "Transforma 'parece bom' em evidência mensurável, requisito para auditoria."),
    ("Engenheiro(a) de IA",
     "Implementa RAG, agentes, grafo multiagente (LangGraph), servidores MCP e contratos A2A; integra LLMs, vector store e ferramentas; mantém a observabilidade (snapshots, traces).",
     "Sr", "É o papel central: constrói e opera a arquitetura de agentes ponta a ponta.",
     "Sem esse papel não há integração segura entre LLM, ferramentas e sistemas do banco."),
    ("DPO (Encarregado de Dados)",
     "Garante conformidade com a LGPD: base legal, minimização, retenção, direitos do titular, relatório de impacto (RIPD), comunicação à ANPD em incidentes; revisa o que entra no corpus.",
     "Sr", "Valida que dados pessoais não vazem para prompts, logs ou provedores externos de LLM.",
     "Exigência legal (LGPD, Art. 41) e regulatória; também autoriza o uso de provedores em nuvem."),
    ("Engenheiro(a) de LLM Ops / MLOps",
     "Automatiza deploy, versionamento de prompts e modelos, monitoramento de custo, latência e deriva; gerencia chaves, limites e fallback entre provedores.",
     "Pl", "Aplica os quatro pilares de LLM Ops (gerenciamento, otimização, automação, qualidade) em produção.",
     "Mantém o serviço estável e barato quando o volume de atendimentos cresce."),
    ("Especialista em Segurança da Informação",
     "Modela ameaças específicas de LLM (prompt injection, vazamento de dados, abuso de ferramentas); controla acesso por nível, segredos e trilhas de auditoria; integra com o CSIRT.",
     "Sr", "Garante que o agente só use as ferramentas MCP autorizadas e que dados 'restritos' não sejam recuperados.",
     "Banco é alvo de fraude; agente com acesso a mutações (criar_conta, solicitar_cartao) amplia a superfície de ataque."),
    ("Product Owner de IA",
     "Prioriza o backlog, define casos de uso e critérios de aceite, conecta negócio, compliance e tecnologia; decide onde entra Human-in-the-Loop.",
     "Sr", "Define o que o agente pode e não pode decidir sozinho (ex.: limite de crédito acima de X exige aprovação humana).",
     "Evita construir tecnologia sem problema de negócio e dá accountability à decisão."),
    ("Gerente / Líder de IA",
     "Responde pela estratégia, orçamento, contratação e governança do time; patrocina o comitê de ética e a relação com Jurídico, Risco e Auditoria.",
     "Sr", "Ponto de escalonamento para riscos éticos e regulatórios; aprova a entrada em produção.",
     "Cargo de gestão: fecha o ciclo de responsabilidade perante diretoria e reguladores."),
]

CARREIRA_Y = [
    ("Engenheiro(a) de Dados", "Ambos", "Jr → Pl → Sr → Líder de Engenharia de Dados → Gerente",
     "Jr → Pl → Sr → Staff → Principal Engineer", "Tende ao especialista em plataformas de dados; vai à gestão quando prefere pessoas e orçamento."),
    ("Analista de Dados", "Especialista (com porta para gestão)", "Analista → Coordenador de BI → Gerente de Analytics",
     "Jr → Pl → Sr → Analytics Engineer / Especialista de Produto", "Muitos migram para ciência de dados ou produto antes de escolher o ramo."),
    ("Cientista de Dados", "Especialista", "Sr → Líder de Ciência de Dados → Head de Dados",
     "Jr → Pl → Sr → Staff/Principal Scientist", "Valor concentrado em profundidade técnica e experimentação."),
    ("Engenheiro(a) de IA", "Especialista", "Sr → Tech Lead → Head de IA",
     "Jr → Pl → Sr → Staff → Principal AI Engineer", "Área nova: o ramo de especialista cresce rápido; liderança técnica é caminho comum."),
    ("DPO (Encarregado de Dados)", "Especialista (jurídico/compliance)", "DPO → Head de Privacidade → Diretoria de Compliance",
     "Analista de Privacidade → DPO → Especialista Sênior em Privacidade", "Independência funcional exigida pela LGPD; ramo de gestão é Compliance/Jurídico."),
    ("Engenheiro(a) de LLM Ops / MLOps", "Ambos", "Pl → Sr → Líder de Plataforma de IA → Gerente",
     "Pl → Sr → Staff Platform Engineer", "Escolha depende de preferir arquitetura de plataforma ou gestão de times."),
    ("Especialista em Segurança da Informação", "Especialista", "Sr → Coordenador de Segurança → CISO",
     "Analista → Sr → Arquiteto de Segurança → Principal", "CISO é gestão; arquitetura e red team são especialistas."),
    ("Product Owner de IA", "Gestão", "PO → Gerente de Produto → Head/Diretor de Produto",
     "Product Specialist / Principal PM (raro)", "Caminho natural é gestão de produto; liderança por influência."),
    ("Gerente / Líder de IA", "Gestão", "Gerente → Head de IA → Diretor/CDO",
     "—", "Cargo do ramo de gestão do 'Y'; mantém conhecimento técnico para decidir bem."),
]

NOTA_Y = [
    ("Carreira em Y",
     "Após um tronco comum (Jr → Pl → Sr), a pessoa escolhe entre o ramo de GESTÃO (liderar pessoas, orçamento, estratégia) e o ramo de ESPECIALISTA (aprofundar tecnicamente, sem gerir pessoas). "
     "Os dois ramos têm o mesmo prestígio e remuneração equivalente; a escolha é por perfil e preferência."),
]


def planilha_equipe():
    wb = Workbook()
    ws = wb.active
    ws.title = "Equipe de IA"
    escrever(
        ws,
        ["Cargo", "Responsabilidades principais", "Nível esperado (Jr/Pl/Sr)",
         "Relação com o projeto de agentes IA", "Por que é necessário no Bytebank"],
        EQUIPE, [28, 60, 16, 52, 52],
    )
    ws2 = wb.create_sheet("Carreira em Y")
    escrever(
        ws2,
        ["Cargo", "Caminho predominante", "Ramo de GESTÃO (progressão)", "Ramo de ESPECIALISTA (progressão)", "Observação"],
        CARREIRA_Y, [28, 24, 46, 46, 56],
    )
    ws2.append([])
    ws2.append([NOTA_Y[0][0], NOTA_Y[0][1]])
    ws2.cell(row=ws2.max_row, column=1).font = Font(bold=True)
    ws2.merge_cells(start_row=ws2.max_row, start_column=2, end_row=ws2.max_row, end_column=5)
    ws2.cell(row=ws2.max_row, column=2).alignment = Alignment(wrap_text=True, vertical="top")
    ws2.row_dimensions[ws2.max_row].height = 60
    destino = RAIZ / "docs" / "01-governanca" / "equipe-ia-bytebank.xlsx"
    wb.save(destino)
    return destino


# --------------------------------------------------------------------------- #
# Etapa 2: glossário técnico
# --------------------------------------------------------------------------- #
GLOSSARIO = [
    ("Embedding", "Vetor numérico que representa o significado de um texto; textos parecidos ficam próximos no espaço vetorial.",
     "A frase 'bloquear cartão por roubo' e 'perdi meu cartão' geram vetores próximos, mesmo sem palavras em comum."),
    ("Chunk", "Pedaço de um documento, de tamanho controlado, que é indexado e recuperado individualmente.",
     "Cada política do CSV (ex.: id 9, anuidade dos cartões) vira um chunk de até 500 caracteres."),
    ("Overlap (sobreposição)", "Trecho repetido entre chunks consecutivos para não perder contexto nas fronteiras.",
     "Com overlap de 100 caracteres, a regra 'mínimo de 2 anos de conta' não é cortada entre dois chunks."),
    ("Vector store", "Banco otimizado para armazenar vetores e buscar os mais próximos de uma consulta.",
     "ChromaDB local guarda os embeddings das 50 políticas e responde 'quais chunks se parecem com esta pergunta?'."),
    ("Retriever", "Componente que recebe a pergunta e devolve os k chunks mais relevantes.",
     "Retriever com search_type='similarity' e k=8 traz oito trechos sobre 'limite do cartão Platinum'."),
    ("Similaridade de cosseno", "Mede o ângulo entre dois vetores (1 = mesma direção). Ignora o tamanho e foca na direção/significado.",
     "Pergunta 'qual a anuidade do Gold?' tem cosseno 0,82 com o chunk de anuidade e 0,31 com o de férias (valores ilustrativos)."),
    ("Distância euclidiana", "Distância 'em linha reta' entre dois vetores; quanto menor, mais parecidos. Sensível à magnitude.",
     "Usada pelo FAISS (L2) para ordenar quais chunks de Pix estão mais próximos da pergunta."),
    ("Re-ranking", "Segunda etapa que reordena os candidatos da busca com um critério mais fino (ex.: LLM atribui nota de relevância).",
     "Recupera 8 chunks, o LLM dá nota 0–10 a cada um e só os 4 melhores seguem para a resposta."),
    ("Metadados", "Informações descritivas anexadas ao chunk (origem, seção, categoria, nível de acesso) usadas para filtrar e rastrear.",
     "{'dominio':'cartao_credito','secao':'anuidade','nivel_acesso':'interno'} permite esconder políticas internas do cliente."),
    ("Token", "Unidade de texto que o modelo processa (palavra, parte de palavra ou símbolo); custo e limite de contexto são medidos em tokens.",
     "A pergunta 'Qual a anuidade do Platinum?' consome cerca de 10 tokens; cada chunk recuperado soma mais ~60."),
    ("Softmax", "Função que transforma pontuações em probabilidades que somam 1; usada pelo modelo para escolher o próximo token.",
     "Ao completar 'A anuidade do cartão Silver é ...', o softmax dá alta probabilidade a 'zero' se o contexto diz que não há anuidade."),
    ("ANN (Approximate Nearest Neighbors)", "Algoritmos que encontram vizinhos 'quase' mais próximos com muito menos cálculo que a busca exata.",
     "Com milhões de trechos de contratos, o índice HNSW do Chroma/FAISS responde em milissegundos sem comparar todos os vetores."),
    ("Busca semântica", "Busca por significado (via embeddings), em oposição à busca por palavra-chave exata.",
     "'Como parar de pagar a mensalidade do cartão?' encontra a regra de isenção de anuidade, que não contém a palavra 'mensalidade'."),
    ("Fine-tuning", "Reajuste dos pesos de um modelo com dados próprios para especializá-lo em estilo ou tarefa.",
     "Treinar o modelo no tom de voz do Bytebank; ruim para taxas que mudam todo mês, pois exigiria retreinar."),
    ("RAG (Retrieval-Augmented Generation)", "Técnica que recupera trechos de uma base externa e os injeta no prompt para o LLM responder com base neles.",
     "O chatbot busca a política do Pix noturno e responde 'R$1.000 por transação', citando o id da política."),
    ("Alucinação", "Resposta plausível e fluente, porém factualmente incorreta ou inventada.",
     "Sem RAG, o LLM afirma 'anuidade do Gold é R$12' — valor que não existe nas políticas."),
    ("Agent Card", "Documento JSON que descreve um agente (nome, descrição, URL, skills, versão) para descoberta via A2A.",
     "Card do agente 'cartao_credito' lista as skills 'consultar_anuidade' e 'bloquear_cartao' e a URL do serviço."),
    ("A2A (Agent2Agent)", "Protocolo aberto para agentes se descobrirem e delegarem tarefas entre si, inclusive de fornecedores diferentes.",
     "O supervisor delega a tarefa 'explicar fatura' ao agente de cartão via A2A e recebe o resultado em streaming."),
    ("MCP (Model Context Protocol)", "Protocolo que padroniza como um agente acessa ferramentas, recursos e prompts de sistemas externos.",
     "Servidor MCP do Bytebank expõe a ferramenta solicitar_cartao e o recurso consultar_fatura."),
    ("Human-in-the-Loop (HITL)", "Ponto do fluxo em que uma pessoa revisa/aprova antes de o agente prosseguir.",
     "Solicitação de cartão Platinum pausa o grafo até um analista aprovar ou negar."),
    ("ReAct", "Padrão de agente que alterna Pensamento, Ação, Pausa e Observação até chegar à resposta.",
     "Agente pensa 'preciso do saldo', chama consultar_saldo, observa o resultado e só então responde."),
]


def planilha_glossario():
    wb = Workbook()
    ws = wb.active
    ws.title = "Glossário"
    escrever(ws, ["Termo", "Definição", "Exemplo no contexto Bytebank"], GLOSSARIO, [34, 70, 70])
    destino = RAIZ / "docs" / "02-arquitetura-rag" / "glossario-tecnico.xlsx"
    wb.save(destino)
    return destino


if __name__ == "__main__":
    print(planilha_equipe())
    print(planilha_glossario())
    print(f"{len(EQUIPE)} papéis | {len(GLOSSARIO)} termos")
