"""
Document loader supporting PDF, TXT, MD, and DOCX files.
"""
import os
from pathlib import Path
from typing import List, Dict, Optional
import PyPDF2
from docx import Document


class DocumentLoader:
    """Load and extract text from various document formats."""
    
    SUPPORTED_EXTENSIONS = {'.pdf', '.txt', '.md', '.docx'}
    
    def __init__(self, chunk_size: int = 512, chunk_overlap: int = 50):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
    
    def load_directory(self, directory: Path) -> List[Dict]:
        """
        Recursively load all supported documents from a directory.
        
        Returns list of dicts with: source, content, metadata
        """
        documents = []
        directory = Path(directory)
        
        if not directory.exists():
            print(f"Warning: Directory {directory} does not exist")
            return documents
        
        for file_path in directory.rglob('*'):
            if file_path.suffix.lower() in self.SUPPORTED_EXTENSIONS:
                try:
                    doc = self.load_file(file_path)
                    if doc:
                        documents.append(doc)
                except Exception as e:
                    print(f"Error loading {file_path}: {e}")
        
        return documents
    
    def load_file(self, file_path: Path) -> Optional[Dict]:
        """Load a single file and return document dict."""
        file_path = Path(file_path)
        
        if not file_path.exists():
            return None
        
        ext = file_path.suffix.lower()
        
        if ext == '.pdf':
            content = self._extract_pdf(file_path)
        elif ext in {'.txt', '.md'}:
            content = self._extract_text(file_path)
        elif ext == '.docx':
            content = self._extract_docx(file_path)
        else:
            return None
        
        if not content or not content.strip():
            return None
        
        return {
            'source': str(file_path),
            'content': content,
            'metadata': {
                'filename': file_path.name,
                'extension': ext,
                'size_bytes': file_path.stat().st_size,
            }
        }
    
    def _extract_pdf(self, file_path: Path) -> str:
        """Extract text from PDF file."""
        text = ""
        with open(file_path, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        return text.strip()
    
    def _extract_text(self, file_path: Path) -> str:
        """Extract text from TXT or MD file."""
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read().strip()
    
    def _extract_docx(self, file_path: Path) -> str:
        """Extract text from DOCX file."""
        doc = Document(file_path)
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        return "\n".join(paragraphs)
    
    def chunk_text(self, text: str, source: str = "") -> List[Dict]:
        """
        Split text into overlapping chunks.
        
        Returns list of dicts with: content, source, chunk_index
        """
        chunks = []
        
        # Simple sentence-aware chunking
        sentences = text.replace('\n', ' ').split('. ')
        current_chunk = ""
        chunk_index = 0
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            
            # Add period back if removed
            if not sentence.endswith('.'):
                sentence += '.'
            
            # Check if adding this sentence exceeds chunk size
            if len(current_chunk) + len(sentence) + 1 > self.chunk_size:
                if current_chunk:
                    chunks.append({
                        'content': current_chunk.strip(),
                        'source': source,
                        'chunk_index': chunk_index
                    })
                    chunk_index += 1
                    # Keep overlap
                    words = current_chunk.split()
                    overlap_words = words[-self.chunk_overlap:] if len(words) > self.chunk_overlap else words
                    current_chunk = ' '.join(overlap_words) + ' ' + sentence
                else:
                    current_chunk = sentence
            else:
                current_chunk += ' ' + sentence if current_chunk else sentence
        
        # Add remaining text
        if current_chunk.strip():
            chunks.append({
                'content': current_chunk.strip(),
                'source': source,
                'chunk_index': chunk_index
            })
        
        return chunks
