import os
import sys

# Disable ChromaDB telemetry to prevent network hanging on Jetson
os.environ.setdefault("ANONYMOUS_TELEMETRY", "False")
os.environ.setdefault("OLLAMA_HOST", "http://172.17.0.1:11434")

import json
from datetime import datetime
from pathlib import Path

from flask import Flask, request, jsonify, send_from_directory, abort

# Path Setup
UI_DIR = Path(__file__).resolve().parent
ROOT = UI_DIR.parent
sys.path.insert(0, str(ROOT))

from rag.pdf_parser import read_pdf
from rag.chunking import make_chunks
from rag.retriever import ChromaRetriever
from rag.generator import summarize_question

# Initialize Flask
app = Flask(__name__, static_folder=None)

# Add CORS headers for file:// and cross-origin fetch requests
@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "*"
    return response

CHROMA_DIR = str(ROOT / "chroma_db")
PAPERS_DIR = str(ROOT / "uploaded_papers")
CHATS_FILE = str(ROOT / "saved_chats.json")
PAPERS_META_FILE = str(ROOT / "indexed_papers.json")

os.makedirs(PAPERS_DIR, exist_ok=True)

# Helper to get Chroma Retriever
def get_retriever():
    try:
        return ChromaRetriever(
            persist_dir=CHROMA_DIR,
            collection_name="papers",
            embed_model="nomic-embed-text",
        )
    except Exception as exc:
        print(f"Could not initialise retriever: {exc}")
        return None

# Load / Save Indexed Papers metadata
def load_papers_meta() -> list:
    if os.path.exists(PAPERS_META_FILE):
        try:
            with open(PAPERS_META_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return []

def save_papers_meta(papers: list):
    try:
        with open(PAPERS_META_FILE, "w", encoding="utf-8") as f:
            json.dump(papers, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Error saving papers meta: {e}")

# Load / Save Chat transcripts
def load_chats() -> list:
    if os.path.exists(CHATS_FILE):
        try:
            with open(CHATS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return []

def save_chats(chats: list):
    try:
        with open(CHATS_FILE, "w", encoding="utf-8") as f:
            json.dump(chats, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Error saving chats: {e}")

# Endpoints for serving Static Frontend files
@app.route("/")
def serve_index():
    return send_from_directory(str(UI_DIR), "index.html")

@app.route("/style.css")
def serve_css():
    return send_from_directory(str(UI_DIR), "style.css")

@app.route("/app.js")
def serve_js():
    return send_from_directory(str(UI_DIR), "app.js")

# API: Papers management
@app.route("/api/papers", methods=["GET"])
def get_papers():
    return jsonify(load_papers_meta())

@app.route("/api/upload", methods=["POST"])
def upload_paper():
    if "file" not in request.files:
        return "No file part in the request", 400
    
    file = request.files["file"]
    if file.filename == "":
        return "No file selected", 400
        
    if not file.filename.lower().endswith(".pdf"):
        return "Only PDF files are supported", 400
        
    filename = file.filename
    dest = os.path.join(PAPERS_DIR, filename)
    
    # Save the file to disk
    try:
        file.save(dest)
    except Exception as e:
        return f"Failed to save file: {e}", 500
        
    try:
        pages = read_pdf(dest)
        docs = [{"source": filename, "text": p["text"], "page": p["page"]} for p in pages]
        chunks = make_chunks(docs)
        
        retriever = get_retriever()
        if retriever:
            retriever.index_chunks(chunks)
        else:
            raise Exception("Retriever not initialized")
            
        paper_meta = {
            "name": filename,
            "upload_time": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "num_chunks": len(chunks),
            "num_pages": len(pages),
            "path": dest,
        }
        
        papers = load_papers_meta()
        # Remove if exists already
        papers = [p for p in papers if p["name"] != filename]
        papers.append(paper_meta)
        save_papers_meta(papers)
        
        return jsonify(paper_meta)
    except Exception as e:
        # Cleanup file if processing failed
        if os.path.exists(dest):
            try:
                os.remove(dest)
            except Exception:
                pass
        return str(e), 500

@app.route("/api/papers/<name>", methods=["DELETE"])
def delete_paper(name):
    retriever = get_retriever()
    if retriever:
        try:
            retriever._collection.delete(where={"source": name})
        except Exception as e:
            print(f"Error deleting from ChromaDB: {e}")
            
    # Delete from meta
    papers = load_papers_meta()
    papers = [p for p in papers if p["name"] != name]
    save_papers_meta(papers)
    
    # Delete file from directory
    file_path = os.path.join(PAPERS_DIR, name)
    if os.path.exists(file_path):
        try:
            os.remove(file_path)
        except Exception as e:
            print(f"Error deleting file from disk: {e}")
            
    return jsonify({"status": "success"})

# API: Q&A queries
@app.route("/api/query", methods=["POST"])
def query_rag():
    data = request.get_json() or {}
    question = data.get("question")
    source_filter = data.get("source_filter")
    model = data.get("model", "llama3.2:1b")
    
    if not question:
        return "Question is required", 400
        
    retriever = get_retriever()
    if retriever is None:
        return "Retriever not available. Make sure Ollama is running.", 503
        
    chunks = retriever.query(question, top_k=5, source_filter=source_filter)
    if not chunks:
        return jsonify({"answer": "No relevant content found. Please upload research papers first."})
        
    try:
        answer = summarize_question(question, chunks, model=model)
        return jsonify({"answer": answer})
    except Exception as e:
        print(f"Error in query_rag: {e}")
        return jsonify({"answer": f"AI Error: {str(e)}. Please pull the model in Ollama."})

# API: Saved chats management
@app.route("/api/chats", methods=["GET"])
def get_chats_endpoint():
    return jsonify(load_chats())

@app.route("/api/chats", methods=["POST"])
def save_chat_endpoint():
    data = request.get_json() or {}
    messages = data.get("messages", [])
    
    chats = load_chats()
    chat_name = f"Chat {len(chats) + 1}"
    new_chat = {
        "name": chat_name,
        "messages": messages,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M")
    }
    chats.append(new_chat)
    save_chats(chats)
    return jsonify(new_chat)

@app.route("/api/chats/<int:index>", methods=["DELETE"])
def delete_chat_endpoint(index):
    chats = load_chats()
    if index < 0 or index >= len(chats):
        abort(404, description="Chat not found")
    chats.pop(index)
    save_chats(chats)
    return jsonify({"status": "success"})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=False)
