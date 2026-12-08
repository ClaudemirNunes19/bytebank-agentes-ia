"""Fábrica de provedores de LLM e embeddings.

O provedor é escolhido pela variável de ambiente ``PROVEDOR``:

* ``openai``  -> ChatOpenAI (gpt-4o-mini) + OpenAIEmbeddings
* ``gemini``  -> ChatGoogleGenerativeAI + GoogleGenerativeAIEmbeddings
* ``offline`` -> embeddings por hashing + LLM baseado em regras. Não precisa de
  chave de API nem de rede. Serve para testes, CI e para executar o projeto de
  ponta a ponta sem custo. NÃO mede a qualidade de um LLM real.

Chaves ficam no arquivo ``.env`` (veja ``.env.example``), nunca no código.
"""

from __future__ import annotations

import os
import re
import unicodedata
from typing import List

from dotenv import load_dotenv
from langchain_core.embeddings import Embeddings
from langchain_core.messages import AIMessage

load_dotenv()

PROVEDOR = os.getenv("PROVEDOR", "offline").lower()


# --------------------------------------------------------------------------- #
# Utilidades de texto
# --------------------------------------------------------------------------- #
def normalizar(texto: str) -> str:
    """Minúsculas e sem acentos, para comparação por palavra-chave."""
    sem_acento = unicodedata.normalize("NFKD", texto)
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    return sem_acento.lower()


STOPWORDS = {
    "a", "o", "as", "os", "de", "da", "do", "das", "dos", "e", "em", "no", "na",
    "nos", "nas", "um", "uma", "para", "por", "com", "que", "se", "ao", "aos",
    "ou", "qual", "quais", "como", "quanto", "quantos", "quantas", "e", "sao",
    "ser", "tem", "pode", "podem", "meu", "minha", "bytebank", "ate", "mais",
}


def tokens(texto: str) -> List[str]:
    return [t for t in re.findall(r"[a-z0-9]+", normalizar(texto)) if t not in STOPWORDS]


# --------------------------------------------------------------------------- #
# Modo offline
# --------------------------------------------------------------------------- #
class EmbeddingsHashing(Embeddings):
    """Embeddings determinísticos (hashing de palavras e n-gramas de caracteres).

    Sem treinamento, sem rede. Capturam sobreposição lexical, não semântica.
    """

    def __init__(self, dimensao: int = 1024):
        from sklearn.feature_extraction.text import HashingVectorizer

        self._palavras = HashingVectorizer(
            n_features=dimensao, analyzer="word", ngram_range=(1, 2),
            alternate_sign=False, norm="l2", preprocessor=normalizar,
        )
        self._chars = HashingVectorizer(
            n_features=dimensao, analyzer="char_wb", ngram_range=(3, 5),
            alternate_sign=False, norm="l2", preprocessor=normalizar,
        )

    def _vetorizar(self, textos: List[str]) -> List[List[float]]:
        m = self._palavras.transform(textos) + 0.5 * self._chars.transform(textos)
        m = m.toarray()
        normas = (m ** 2).sum(axis=1) ** 0.5
        normas[normas == 0] = 1.0
        return (m / normas[:, None]).tolist()

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return self._vetorizar(texts)

    def embed_query(self, text: str) -> List[float]:
        return self._vetorizar([text])[0]


class LLMOffline:
    """LLM simulado, baseado em regras, para executar o projeto sem API.

    Os prompts do projeto carregam uma etiqueta ``[TAREFA:...]``. Um LLM real a
    ignora; este simulador a usa para escolher o comportamento.
    """

    ROTULOS = {
        "cartao_credito": ["cartao", "anuidade", "fatura", "limite", "platinum", "gold",
                           "silver", "rewards", "pontos", "credito", "bandeira"],
        "conta_corrente": ["conta", "pix", "ted", "emprestimo", "investimento", "cdb",
                           "portabilidade", "saldo", "encerrar", "encerramento", "abrir",
                           "transferencia"],
        "suporte": ["reclamacao", "ouvidoria", "atendimento", "suporte", "chamado",
                    "sla", "canal", "telefone", "chat", "falar"],
    }

    def invoke(self, prompt) -> AIMessage:
        texto = prompt if isinstance(prompt, str) else str(prompt)
        m = re.search(r"\[TAREFA:([A-Z_]+)\]", texto)
        tarefa = m.group(1) if m else "GERAL"
        return AIMessage(content=getattr(self, f"_t_{tarefa.lower()}", self._t_geral)(texto))

    # -- tarefas ---------------------------------------------------------- #
    def _t_geral(self, texto: str) -> str:
        return "Não tenho informações suficientes para responder."

    def _t_sem_rag(self, texto: str) -> str:
        # Sem contexto, um LLM não conhece as regras internas do Bytebank.
        return ("Não tenho acesso às políticas internas do Bytebank. Em geral, esses "
                "valores e prazos variam entre bancos; consulte o atendimento oficial.")

    def _t_classificar(self, texto: str) -> str:
        pergunta = normalizar(texto.split("Mensagem:")[-1])
        pontos = {k: sum(p in pergunta for p in v) for k, v in self.ROTULOS.items()}
        melhor = max(pontos, key=pontos.get)
        return melhor if pontos[melhor] > 0 else "suporte"

    def _t_rerank(self, texto: str) -> str:
        pergunta = re.search(r"Pergunta:(.*?)\nTrecho:", texto, re.S).group(1)
        trecho = texto.split("Trecho:")[-1]
        qt, tt = set(tokens(pergunta)), set(tokens(trecho))
        if not qt:
            return "0"
        return str(round(10 * len(qt & tt) / len(qt)))

    def _t_resposta_rag(self, texto: str) -> str:
        pergunta = re.search(r"Pergunta:(.*?)\nContexto:", texto, re.S).group(1)
        contexto = texto.split("Contexto:")[-1]
        trechos = [t.strip() for t in re.split(r"\n---\n", contexto) if t.strip()]
        qt = set(tokens(pergunta))
        melhor = max(trechos, key=lambda t: len(qt & set(tokens(t))), default="")
        return melhor or "Não encontrei essa informação nas políticas."

    def _t_juiz(self, texto: str) -> str:
        esperado = re.search(r"Gabarito:(.*?)\nResposta:", texto, re.S).group(1)
        resposta = texto.split("Resposta:")[-1]
        chaves = re.findall(r"\d+[\d.,]*|[a-z]{5,}", normalizar(esperado))
        chaves = [c for c in chaves if c not in STOPWORDS]
        if not chaves:
            return "INCORRETO"
        acertos = sum(c in normalizar(resposta) for c in chaves)
        return "CORRETO" if acertos / len(chaves) >= 0.6 else "INCORRETO"


# --------------------------------------------------------------------------- #
# Fábricas
# --------------------------------------------------------------------------- #
def obter_embeddings() -> Embeddings:
    if PROVEDOR == "openai":
        from langchain_openai import OpenAIEmbeddings
        return OpenAIEmbeddings(model="text-embedding-3-small")
    if PROVEDOR == "gemini":
        from langchain_google_genai import GoogleGenerativeAIEmbeddings
        return GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")
    return EmbeddingsHashing()


def obter_llm():
    if PROVEDOR == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(model="gpt-4o-mini", temperature=0)
    if PROVEDOR == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"))
    return LLMOffline()


def texto_da_resposta(resposta) -> str:
    """Extrai a string de um AIMessage (atributo ``.content``) ou devolve a própria str."""
    conteudo = resposta if isinstance(resposta, str) else getattr(resposta, "content", resposta)
    if isinstance(conteudo, list):  # modelos Gemini 3 devolvem uma lista de blocos {"type": "text", ...}
        conteudo = "".join(b if isinstance(b, str) else b.get("text", "") for b in conteudo)
    return conteudo
