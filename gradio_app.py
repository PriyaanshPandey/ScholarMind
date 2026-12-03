import os, sys
os.environ["OLLAMA_HOST"] = "http://172.17.0.1:11434"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import gradio as gr
from rag.pdf_parser import read_pdf
from rag.chunking import make_chunks
from rag.retriever import ChromaRetriever
from rag.generator import summarize_question

retriever = ChromaRetriever(
    persist_dir="chroma_db",
    collection_name="papers",
    embed_model="nomic-embed-text"
)

def upload_paper(file):
    if file is None:
        return "No file selected"
    try:
        pages = read_pdf(file.name)
        fname = os.path.basename(file.name)
        docs = [{"source": fname, "text": p["text"], "page": p["page"]} for p in pages]
        chunks = make_chunks(docs)
        retriever.index_chunks(chunks)
        return f"Uploaded {fname} - {len(pages)} pages, {len(chunks)} chunks indexed!"
    except Exception as e:
        return f"Error: {e}"

def ask_question(question):
    if not question.strip():
        return "Please enter a question."
    try:
        hits = retriever.query(question, top_k=5)
        if not hits:
            return "No relevant content found. Upload a paper first."
        answer = summarize_question(question, hits, model="llama3.2:1b")
        return answer
    except Exception as e:
        return f"Error: {e}"

with gr.Blocks(title="Scholar Minds", theme=gr.themes.Soft()) as demo:
    gr.Markdown("# Scholar Minds\n### Offline Research Paper RAG Engine")
    with gr.Tab("Upload Paper"):
        file_input = gr.File(label="Upload PDF", file_types=[".pdf"])
        upload_btn = gr.Button("Upload and Index", variant="primary")
        upload_output = gr.Textbox(label="Status")
        upload_btn.click(upload_paper, inputs=file_input, outputs=upload_output)
    with gr.Tab("Ask Question"):
        question_input = gr.Textbox(label="Your Question")
        ask_btn = gr.Button("Ask", variant="primary")
        answer_output = gr.Textbox(label="Answer", lines=10)
        ask_btn.click(ask_question, inputs=question_input, outputs=answer_output)

demo.launch(server_name="0.0.0.0", server_port=7860, share=True)
