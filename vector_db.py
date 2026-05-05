"""
ChromaDB wrapper for vector storage and retrieval.
"""
import json
from pathlib import Path
from typing import List, Dict, Optional
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

from config import (
    CHROMA_DB_PATH,
    EMBEDDING_MODEL,
    CHUNK_SIZE,
    CHUNK_OVERLAP,
    TOP_K_RESULTS
)
from document_loader import DocumentLoader


class VectorDB:
    """ChromaDB wrapper for document storage and semantic search."""
    
    COLLECTION_NAME = "support_documents"
    
    def __init__(self, db_path: Path = CHROMA_DB_PATH):
        self.db_path = db_path
        self.client = chromadb.PersistentClient(
            path=str(db_path),
            settings=Settings(anonymized_telemetry=False)
        )
        self.embedding_model = SentenceTransformer(EMBEDDING_MODEL)
        self.document_loader = DocumentLoader(CHUNK_SIZE, CHUNK_OVERLAP)
        
        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}
        )
    
    def ingest_documents(self, directory: Path, show_progress: bool = True) -> int:
        """
        Ingest all documents from a directory into ChromaDB.
        
        Returns number of chunks ingested.
        """
        documents = self.document_loader.load_directory(directory)
        
        if not documents:
            print(f"No documents found in {directory}")
            return 0
        
        total_chunks = 0
        
        for doc in documents:
            chunks = self.document_loader.chunk_text(
                doc['content'], 
                source=doc['source']
            )
            
            if show_progress:
                print(f"Processing {doc['source']}: {len(chunks)} chunks")
            
            self._add_chunks_to_collection(chunks, doc['metadata'])
            total_chunks += len(chunks)
        
        return total_chunks
    
    def ingest_text(self, text: str, source: str = "manual", metadata: Optional[Dict] = None) -> int:
        """Ingest raw text directly into the vector database."""
        chunks = self.document_loader.chunk_text(text, source=source)
        self._add_chunks_to_collection(chunks, metadata or {})
        return len(chunks)
    
    def _add_chunks_to_collection(self, chunks: List[Dict], doc_metadata: Dict):
        """Add chunks to ChromaDB collection with embeddings."""
        if not chunks:
            return
        
        # Prepare data for batch insertion
        ids = []
        documents = []
        embeddings = []
        metadatas = []
        
        for i, chunk in enumerate(chunks):
            chunk_id = f"{chunk['source']}_{chunk['chunk_index']}_{i}"
            ids.append(chunk_id)
            documents.append(chunk['content'])
            
            # Generate embedding
            embedding = self.embedding_model.encode(chunk['content']).tolist()
            embeddings.append(embedding)
            
            # Metadata
            meta = {
                'source': chunk['source'],
                'chunk_index': chunk['chunk_index'],
                **doc_metadata
            }
            metadatas.append(meta)
        
        # Add to collection
        self.collection.add(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas
        )
    
    def query(self, query_text: str, top_k: int = TOP_K_RESULTS) -> List[Dict]:
        """
        Search for relevant documents based on query.
        
        Returns list of results with content, metadata, and distance.
        """
        # Generate query embedding
        query_embedding = self.embedding_model.encode(query_text).tolist()
        
        # Query collection
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "metadatas", "distances"]
        )
        
        # Format results
        formatted_results = []
        if results['ids'] and results['ids'][0]:
            for i in range(len(results['ids'][0])):
                formatted_results.append({
                    'content': results['documents'][0][i],
                    'metadata': results['metadatas'][0][i],
                    'distance': results['distances'][0][i]
                })
        
        return formatted_results
    
    def get_collection_stats(self) -> Dict:
        """Get statistics about the vector database."""
        count = self.collection.count()
        return {
            'total_documents': count,
            'collection_name': self.COLLECTION_NAME,
            'db_path': str(self.db_path)
        }
    
    def clear_collection(self):
        """Clear all documents from the collection."""
        self.client.delete_collection(self.COLLECTION_NAME)
        self.collection = self.client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}
        )
        print(f"Collection '{self.COLLECTION_NAME}' cleared.")
