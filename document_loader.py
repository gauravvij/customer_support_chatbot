"""
Document loader supporting PDF, TXT, MD, and DOCX files.
Improved chunking that preserves markdown headers and document structure.
"""
import os
import re
from pathlib import Path
from typing import List, Dict, Optional
import PyPDF2
from docx import Document


class DocumentLoader:
    """Load and extract text from various document formats."""
    
    SUPPORTED_EXTENSIONS = {'.pdf', '.txt', '.md', '.docx'}
    
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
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
    
    def _extract_headers(self, text: str) -> List[tuple]:
        """
        Extract markdown headers and their positions.
        Returns list of (level, header_text, position) tuples.
        """
        headers = []
        # Match markdown headers: # Header, ## Header, ### Header, etc.
        pattern = r'^(#{1,6})\s+(.+)$'
        for match in re.finditer(pattern, text, re.MULTILINE):
            level = len(match.group(1))
            header_text = match.group(2).strip()
            position = match.start()
            headers.append((level, header_text, position))
        return headers
    
    def _split_by_headers(self, text: str) -> List[Dict]:
        """
        Split text into sections based on markdown headers.
        Preserves header hierarchy in each section.
        """
        headers = self._extract_headers(text)
        
        if not headers:
            # No headers found, return as single section
            return [{'content': text, 'header_context': ''}]
        
        sections = []
        for i, (level, header_text, position) in enumerate(headers):
            # Determine section boundaries
            start = position
            end = headers[i + 1][2] if i + 1 < len(headers) else len(text)
            
            # Extract section content
            section_content = text[start:end].strip()
            
            # Build header context (breadcrumb of parent headers)
            header_context = self._build_header_context(headers, i)
            
            sections.append({
                'content': section_content,
                'header_context': header_context,
                'header_level': level,
                'header_text': header_text
            })
        
        return sections
    
    def _build_header_context(self, headers: List[tuple], current_idx: int) -> str:
        """
        Build header context (breadcrumb) for a section.
        Includes parent headers based on hierarchy.
        """
        current_level, current_text, _ = headers[current_idx]
        context_parts = [current_text]
        
        # Look backwards for parent headers (lower level numbers = higher hierarchy)
        for i in range(current_idx - 1, -1, -1):
            level, text, _ = headers[i]
            if level < current_level:
                context_parts.insert(0, text)
                current_level = level
                if level == 1:  # Reached top level
                    break
        
        return ' > '.join(context_parts) if len(context_parts) > 1 else context_parts[0]
    
    def _chunk_section(self, section: Dict, source: str, chunk_index: int) -> tuple:
        """
        Chunk a single section while preserving header context.
        Returns (chunks, next_chunk_index).
        """
        chunks = []
        content = section['content']
        header_context = section.get('header_context', '')
        
        # If section fits in one chunk, use it as-is
        if len(content) <= self.chunk_size:
            chunks.append({
                'content': content,
                'source': source,
                'chunk_index': chunk_index,
                'header_context': header_context
            })
            return chunks, chunk_index + 1
        
        # Split section into smaller chunks
        paragraphs = content.split('\n\n')
        current_chunk = ""
        
        for paragraph in paragraphs:
            paragraph = paragraph.strip()
            if not paragraph:
                continue
            
            # Check if adding this paragraph exceeds chunk size
            if len(current_chunk) + len(paragraph) + 2 > self.chunk_size:
                if current_chunk:
                    # Save current chunk with header context prepended
                    chunk_content = current_chunk.strip()
                    if header_context and not chunk_content.startswith('#'):
                        chunk_content = f"Context: {header_context}\n\n{chunk_content}"
                    
                    chunks.append({
                        'content': chunk_content,
                        'source': source,
                        'chunk_index': chunk_index,
                        'header_context': header_context
                    })
                    chunk_index += 1
                    
                    # Keep overlap from previous chunk
                    overlap_text = self._get_overlap_text(current_chunk)
                    current_chunk = overlap_text + '\n\n' + paragraph if overlap_text else paragraph
                else:
                    current_chunk = paragraph
            else:
                current_chunk += '\n\n' + paragraph if current_chunk else paragraph
        
        # Add remaining content
        if current_chunk.strip():
            chunk_content = current_chunk.strip()
            if header_context and not chunk_content.startswith('#'):
                chunk_content = f"Context: {header_context}\n\n{chunk_content}"
            
            chunks.append({
                'content': chunk_content,
                'source': source,
                'chunk_index': chunk_index,
                'header_context': header_context
            })
            chunk_index += 1
        
        return chunks, chunk_index
    
    def _get_overlap_text(self, text: str) -> str:
        """Get overlap text from the end of a chunk."""
        words = text.split()
        if len(words) <= self.chunk_overlap:
            return text
        return ' '.join(words[-self.chunk_overlap:])
    
    def chunk_text(self, text: str, source: str = "") -> List[Dict]:
        """
        Split text into overlapping chunks while preserving markdown structure.
        
        Returns list of dicts with: content, source, chunk_index, header_context
        """
        chunks = []
        chunk_index = 0
        
        # First, split by headers to preserve structure
        sections = self._split_by_headers(text)
        
        for section in sections:
            section_chunks, chunk_index = self._chunk_section(section, source, chunk_index)
            chunks.extend(section_chunks)
        
        return chunks
