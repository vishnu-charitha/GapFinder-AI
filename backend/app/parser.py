import re
from typing import List, Dict, Any, Optional

try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None

def extract_text_from_pdf(pdf_path: str) -> List[Dict[str, Any]]:
    """
    Extracts text page-by-page from a PDF file.
    Returns a list of dicts: [{'page': 1, 'text': '...'}]
    """
    pages_data = []
    if fitz is None:
        raise RuntimeError("PyMuPDF (fitz) is not installed.")
        
    doc = fitz.open(pdf_path)
    for page_num in range(len(doc)):
        page = doc[page_num]
        text = page.get_text("text")
        pages_data.append({
            "page": page_num + 1,
            "text": text
        })
    doc.close()
    return pages_data

def extract_text_from_txt(txt_path: str) -> List[Dict[str, Any]]:
    """
    Extracts text from a plain TXT file.
    """
    with open(txt_path, "r", encoding="utf-8", errors="ignore") as f:
        content = f.read()
    return [{"page": 1, "text": content}]

def detect_section_heading(text_chunk: str) -> str:
    """
    Heuristic detection of headings in a chunk.
    Looks for Markdown headers (e.g. # Header, ## Subheader) or uppercase lines.
    """
    lines = [line.strip() for line in text_chunk.split("\n") if line.strip()]
    for line in lines[:3]:
        # Check markdown header
        if line.startswith("#"):
            return line.lstrip("#").strip()
        # Check uppercase or title-like short line
        if len(line) < 60 and (line.isupper() or line.istitle() or line.endswith(":")):
            return line.rstrip(":")
    return "General Section"

def chunk_text(
    pages_data: List[Dict[str, Any]], 
    chunk_size: int = 500, 
    chunk_overlap: int = 100
) -> List[Dict[str, Any]]:
    """
    Chunks text with overlap while preserving page metadata and detecting section headings.
    """
    chunks = []
    
    for item in pages_data:
        page_num = item["page"]
        text = item["text"]
        words = text.split()
        
        if not words:
            continue
            
        start = 0
        step = chunk_size - chunk_overlap
        if step <= 0:
            step = chunk_size // 2
            
        while start < len(words):
            chunk_words = words[start : start + chunk_size]
            chunk_text_str = " ".join(chunk_words)
            section = detect_section_heading(chunk_text_str)
            
            chunks.append({
                "page": page_num,
                "section": section,
                "text": chunk_text_str
            })
            
            if start + chunk_size >= len(words):
                break
            start += step
            
    return chunks

