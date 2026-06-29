"""Test script to verify the full PDF upload pipeline works end-to-end."""
import sys
import os
import traceback

sys.path.insert(0, os.path.dirname(__file__))

print("Step 1: importing rag modules...", flush=True)
try:
    from rag.pdf_parser import read_pdf
    print("  read_pdf OK", flush=True)
    from rag.chunking import make_chunks
    print("  make_chunks OK", flush=True)
    from rag.retriever import ChromaRetriever
    print("  ChromaRetriever OK", flush=True)
except Exception as e:
    print(f"IMPORT FAILED: {e}", flush=True)
    traceback.print_exc()
    sys.exit(1)

pdf_path = "data/sample_papers/2005.14165v4.pdf"
if not os.path.exists(pdf_path):
    print(f"PDF not found at {pdf_path}", flush=True)
    sys.exit(1)

print("Step 2: parsing PDF...", flush=True)
try:
    pages = read_pdf(pdf_path)
    print(f"  Got {len(pages)} pages", flush=True)
except Exception as e:
    print(f"PDF PARSE FAILED: {e}", flush=True)
    traceback.print_exc()
    sys.exit(1)

print("Step 3: making chunks...", flush=True)
try:
    docs = [{"source": "test.pdf", "text": p["text"], "page": p["page"]} for p in pages]
    chunks = make_chunks(docs)
    print(f"  Got {len(chunks)} chunks", flush=True)
except Exception as e:
    print(f"CHUNKING FAILED: {e}", flush=True)
    traceback.print_exc()
    sys.exit(1)

print("Step 4: creating ChromaRetriever...", flush=True)
try:
    retriever = ChromaRetriever(
        persist_dir="chroma_db",
        collection_name="papers",
        embed_model="nomic-embed-text",
    )
    print("  Retriever created OK", flush=True)
except Exception as e:
    print(f"RETRIEVER INIT FAILED: {e}", flush=True)
    traceback.print_exc()
    sys.exit(1)

print("Step 5: indexing 2 chunks (calls Ollama)...", flush=True)
try:
    retriever.index_chunks(chunks[:2])
    print("  Indexing OK!", flush=True)
except Exception as e:
    print(f"INDEXING FAILED: {e}", flush=True)
    traceback.print_exc()
    sys.exit(1)

print("\n=== ALL STEPS PASSED ===", flush=True)
