"""
RAG Chat Agent - orchestrates vector search and LLM responses.
"""
from typing import List, Dict, Optional
from pathlib import Path

from config import TOP_K_RESULTS, SIMILARITY_THRESHOLD
from vector_db import VectorDB
from llm_client import LLMClient
from session_logger import SessionLogger


class RAGChatAgent:
    """
    Retrieval-Augmented Generation Chat Agent.
    
    Combines vector database retrieval with LLM generation for
    context-aware customer support responses.
    Each session gets a unique ID with dedicated trace logging.
    """
    
    SYSTEM_PROMPT = """You are a helpful customer support agent for TechFlow Solutions, a fictional technology company.

Your role is to:
1. Answer customer questions based on the provided context documents
2. Be friendly, professional, and concise
3. If the context doesn't contain the answer, say so honestly
4. Cite relevant document sources when appropriate
5. Never make up information not present in the context

Use the following retrieved documents to answer the customer's question:"""
    
    def __init__(
        self,
        vector_db: Optional[VectorDB] = None,
        llm_client: Optional[LLMClient] = None,
        top_k: int = TOP_K_RESULTS,
        similarity_threshold: float = SIMILARITY_THRESHOLD,
        session_logger: Optional[SessionLogger] = None
    ):
        self.vector_db = vector_db or VectorDB()
        self.top_k = top_k
        self.similarity_threshold = similarity_threshold
        
        # Initialize session logger for this chat session
        self.session_logger = session_logger or SessionLogger()
        
        # Initialize LLM client with session logger
        self.llm_client = llm_client or LLMClient(session_logger=self.session_logger)
        
        # Conversation history (kept in memory, also logged to session)
        self._conversation_history: List[Dict] = []
    
    @property
    def session_id(self) -> str:
        """Get the current session ID."""
        return self.session_logger.session_id
    
    def chat(self, user_message: str, include_sources: bool = True) -> Dict:
        """
        Process user message through RAG pipeline.
        
        Returns dict with: response, sources, trace_id, latency_ms, session_id
        """
        # Log user message to session
        self.session_logger.log_user_message(user_message)
        
        # Step 1: Retrieve relevant documents
        retrieved_docs = self.vector_db.query(user_message, top_k=self.top_k)
        
        # Filter by similarity threshold
        relevant_docs = [
            doc for doc in retrieved_docs 
            if doc.get('distance', 1.0) <= self.similarity_threshold
        ]
        
        # Step 2: Build context from retrieved documents
        context = self._build_context(relevant_docs)
        
        # Step 3: Build prompt with context
        prompt = self._build_prompt(user_message, context)
        
        # Step 4: Call LLM
        messages = [{"role": "user", "content": prompt}]
        
        llm_response = self.llm_client.chat(
            messages=messages,
            system_prompt=self.SYSTEM_PROMPT,
            stream=False
        )
        
        # Step 5: Log assistant response to session
        sources_data = [
            {
                "source": doc.get("metadata", {}).get("source", "unknown"),
                "content_preview": doc.get("content", "")[:200] + "..." if len(doc.get("content", "")) > 200 else doc.get("content", ""),
                "similarity_score": 1.0 - doc.get("distance", 0.0)
            }
            for doc in relevant_docs
        ] if include_sources else []
        
        self.session_logger.log_assistant_message(
            content=llm_response["content"],
            trace_id=llm_response.get("trace_id"),
            latency_ms=llm_response.get("latency_ms"),
            sources=sources_data
        )
        
        # Step 6: Format response
        response_data = {
            "response": llm_response["content"],
            "sources": sources_data if include_sources else [],
            "trace_id": llm_response.get("trace_id"),
            "latency_ms": llm_response.get("latency_ms"),
            "tokens_used": llm_response.get("usage", {}),
            "session_id": self.session_id
        }
        
        # Store in conversation history
        self._conversation_history.append({
            "user": user_message,
            "assistant": response_data["response"],
            "trace_id": response_data["trace_id"]
        })
        
        return response_data
    
    def _build_context(self, documents: List[Dict]) -> str:
        """Build context string from retrieved documents."""
        if not documents:
            return "No relevant documents found in the knowledge base."
        
        context_parts = []
        for i, doc in enumerate(documents, 1):
            source = doc.get("metadata", {}).get("source", "unknown")
            content = doc.get("content", "")
            context_parts.append(f"[Document {i}] Source: {source}\n{content}\n")
        
        return "\n---\n".join(context_parts)
    
    def _build_prompt(self, user_message: str, context: str) -> str:
        """Build the final prompt with context and user question."""
        return f"""Context:
{context}

---

Customer Question: {user_message}

Please provide a helpful response based on the context above. If the context doesn't contain enough information to answer fully, please say so."""
    
    def get_conversation_history(self) -> List[Dict]:
        """Get conversation history."""
        return self._conversation_history.copy()
    
    def clear_history(self):
        """Clear conversation history."""
        self._conversation_history = []
    
    def get_stats(self) -> Dict:
        """Get agent statistics including session info."""
        db_stats = self.vector_db.get_collection_stats()
        session_summary = self.session_logger.get_session_summary()
        
        return {
            "vector_db": db_stats,
            "session": session_summary,
            "conversation_turns": len(self._conversation_history)
        }
    
    def get_session_log_path(self) -> str:
        """Get the path to the current session log file."""
        return str(self.session_logger.log_file)
