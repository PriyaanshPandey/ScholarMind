import os
import re

try:
    import fitz  # PyMuPDF
except Exception as exc:
    raise SystemExit("PyMuPDF missing. Install: pip install pymupdf") from exc


def read_pdf(path: str):
    pages = []
    
    # 1. Try PyMuPDF standard text extraction (Fast & Safe)
    try:
        doc = fitz.open(path)
        for page_idx, page in enumerate(doc):
            try:
                # Try simple page text extraction first (no segfault risk)
                page_text = page.get_text("text")
                if not page_text or not page_text.strip():
                    # Fallback to dict method if standard text is empty
                    blocks_text = []
                    page_dict = page.get_text("dict")
                    for block in page_dict.get("blocks", []):
                        if block.get("type") != 0:
                            continue
                        block_lines = []
                        for line in block.get("lines", []):
                            spans = line.get("spans", [])
                            if not spans:
                                continue
                            line_text = "".join([s.get("text", "") for s in spans])
                            block_lines.append(line_text)
                        blocks_text.append("\n".join(block_lines))
                    page_text = "\n\n".join(blocks_text)
            except Exception as e:
                print(f"Error parsing page {page_idx+1} with PyMuPDF: {e}")
                page_text = ""

            patterns = [
                r"\n\s*References\s*\n",
                r"\n\s*Bibliography\s*\n"
            ]
            has_refs = False
            for pattern in patterns:
                if page_text and re.search(pattern, page_text, flags=re.IGNORECASE):
                    page_text = re.split(pattern, page_text, flags=re.IGNORECASE)[0]
                    has_refs = True
            
            if page_text and page_text.strip():
                pages.append({"text": page_text.strip(), "page": page_idx + 1})
                
            if has_refs:
                break
                
        if pages:
            return pages
    except Exception as exc:
        print(f"PyMuPDF extraction failed: {exc}")

    # 2. Try pypdf fallback (100% pure python, zero C-segfault risk)
    try:
        from pypdf import PdfReader
        reader = PdfReader(path)
        for idx, page in enumerate(reader.pages):
            text = page.extract_text()
            if text and text.strip():
                pages.append({"text": text.strip(), "page": idx + 1})
    except Exception as exc2:
        print(f"pypdf extraction failed: {exc2}")

    return pages


def read_text(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()


def load_documents(papers_dir: str):
    docs = []
    for root, _, files in os.walk(papers_dir):
        for name in files:
            path = os.path.join(root, name)
            ext = os.path.splitext(name)[1].lower()
            if ext == ".pdf":
                pages = read_pdf(path)
                for p in pages:
                    docs.append({"source": name, "text": p["text"], "page": p["page"]})
            elif ext in [".txt", ".md"]:
                content = read_text(path)
                if content and content.strip():
                    docs.append({"source": name, "text": content, "page": 1})
    return docs