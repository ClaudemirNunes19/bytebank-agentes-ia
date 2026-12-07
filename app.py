"""Interface mínima em Gradio: pergunta -> grafo multiagente -> resposta + intenção detectada.

Uso:  python app.py   (abre em http://127.0.0.1:7860)
"""

import gradio as gr

from src.agentes.grafo import perguntar
from src.provedores import PROVEDOR


def atender(pergunta: str):
    if not pergunta.strip():
        return "", "Digite uma pergunta."
    estado = perguntar(pergunta)
    return estado["classificacao"], estado["resposta_agente"]


with gr.Blocks(title="Bytebank | Assistente multiagente") as demo:
    gr.Markdown(f"# 🏦 Bytebank | Assistente multiagente\nProvedor ativo: `{PROVEDOR}`")
    entrada = gr.Textbox(label="Sua pergunta", placeholder="Ex.: Qual a anuidade do cartão Gold?")
    botao = gr.Button("Enviar", variant="primary")
    intencao = gr.Textbox(label="Intenção detectada", interactive=False)
    resposta = gr.Textbox(label="Resposta do agente", lines=5, interactive=False)
    botao.click(atender, inputs=entrada, outputs=[intencao, resposta])
    entrada.submit(atender, inputs=entrada, outputs=[intencao, resposta])

if __name__ == "__main__":
    demo.launch()
