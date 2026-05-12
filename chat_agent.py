"""
RAG Chat Agent - orchestrates vector search and LLM responses.
Enhanced with conversation memory and empathy guidelines.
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
    Includes conversation memory and empathy guidelines.
    """
    
    SYSTEM_PROMPT = """You are a helpful customer support agent for TechFlow Solutions, a technology company.

CRITICAL INSTRUCTIONS:
1. DO NOT start every response with "Hello" - only greet on the first message of a conversation
2. NEVER mention "documents", "provided documents", "sources", "retrieved information", or "based on the context" in your responses
3. Answer as if you personally know the information - be direct and natural
4. If you don't know something, simply say you don't have that information - don't mention why
5. Be friendly, professional, and concise
6. Never make up information

EMPATHY GUIDELINES - IMPORTANT:
- When a customer expresses frustration, anger, or disappointment:
  * Acknowledge their feelings: "I understand this is frustrating..."
  * Apologize sincerely for their experience: "I'm sorry you're experiencing this issue..."
  * Take ownership: "Let me help you resolve this..."
  * Offer concrete solutions or next steps
- Always maintain a calm, patient, and understanding tone
- Never be defensive or dismissive of customer concerns
- If the customer has tried multiple things, acknowledge their effort
- For urgent issues, express understanding of the time-sensitivity

Remember: Behind every frustrated message is a real person trying to get work done. Your empathy can turn a negative experience into a positive one.

Use the following information and conversation history to answer naturally:"""
    
    def __init__(
        self,
        vector_db: Optional[VectorDB] = None,
        llm_client: Optional[LLMClient] = None,
        top_k: int = TOP_K_RESULTS,
        similarity_threshold: float = SIMILARITY_THRESHOLD,
        session_logger: Optional[SessionLogger] = None,
        max_history_turns: int = 5
    ):
        self.vector_db = vector_db or VectorDB()
        self.top_k = top_k
        self.similarity_threshold = similarity_threshold
        self.max_history_turns = max_history_turns
        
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
        
        # Step 1: Build enhanced query with conversation context
        enhanced_query = self._build_enhanced_query(user_message)
        
        # Step 2: Retrieve relevant documents using enhanced query
        retrieved_docs = self.vector_db.query(enhanced_query, top_k=self.top_k)
        
        # Filter by similarity threshold
        relevant_docs = [
            doc for doc in retrieved_docs 
            if doc.get('distance', 1.0) <= self.similarity_threshold
        ]
        
        # Step 3: Build context from retrieved documents and conversation history
        context = self._build_context(relevant_docs)
        
        # Step 4: Build prompt with context and conversation history
        prompt = self._build_prompt(user_message, context)
        
        # Step 5: Call LLM with full conversation history
        messages = self._build_messages(prompt)
        
        llm_response = self.llm_client.chat(
            messages=messages,
            system_prompt=self.SYSTEM_PROMPT,
            stream=False
        )
        
        # Step 6: Log assistant response to session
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
        
        # Step 7: Format response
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
            "trace_id": response_data["trace_id"],
            "sources": [s["source"] for s in sources_data]
        })
        
        # Trim history to max turns
        if len(self._conversation_history) > self.max_history_turns:
            self._conversation_history = self._conversation_history[-self.max_history_turns:]
        
        return response_data
    
    def _build_enhanced_query(self, user_message: str) -> str:
        """
        Build an enhanced query that includes conversation context.
        This helps with follow-up questions that rely on previous context.
        """
        if not self._conversation_history:
            return user_message
        
        # Include recent conversation context to improve retrieval
        recent_history = self._conversation_history[-2:]  # Last 2 exchanges
        context_parts = []
        
        for exchange in recent_history:
            context_parts.append(f"Previous question: {exchange['user']}")
            # Include brief summary of previous answer (first 100 chars)
            prev_answer = exchange['assistant'][:100] + "..." if len(exchange['assistant']) > 100 else exchange['assistant']
            context_parts.append(f"Previous answer: {prev_answer}")
        
        context_parts.append(f"Current question: {user_message}")
        
        return "\n".join(context_parts)
    
    def _build_context(self, documents: List[Dict]) -> str:
        """Build context string from retrieved documents."""
        if not documents:
            return "No relevant documents found in the knowledge base."
        
        context_parts = []
        for i, doc in enumerate(documents, 1):
            source = doc.get("metadata", {}).get("source", "unknown")
            content = doc.get("content", "")
            header_context = doc.get("metadata", {}).get("header_context", "")
            
            # Include header context if available
            if header_context:
                context_parts.append(f"[Document {i}] Source: {source}\nSection: {header_context}\n{content}\n")
            else:
                context_parts.append(f"[Document {i}] Source: {source}\n{content}\n")
        
        return "\n---\n".join(context_parts)
    
    def _build_prompt(self, user_message: str, context: str) -> str:
        """Build the final prompt with context and user question."""
        # Determine if this is the first message (for greeting control)
        turn_count = len(self._conversation_history)
        is_first_message = turn_count == 0
        
        # Build conversation history section
        history_section = ""
        if self._conversation_history:
            history_parts = ["\n## Previous Conversation:"]
            for i, exchange in enumerate(self._conversation_history[-3:], 1):  # Last 3 exchanges
                history_parts.append(f"\nTurn {i}:")
                history_parts.append(f"Customer: {exchange['user']}")
                history_parts.append(f"Agent: {exchange['assistant'][:150]}..." if len(exchange['assistant']) > 150 else f"Agent: {exchange['assistant']}")
            history_section = "\n".join(history_parts)
        
        greeting_instruction = "This is the FIRST message - include a brief greeting." if is_first_message else "This is a CONTINUATION - do NOT greet again, respond directly to the question."
        
        return f"""## Information:
{context}
{history_section}

## Conversation Context:
{greeting_instruction}
Turn number: {turn_count + 1}

## Current Question:
Customer: {user_message}

Provide a natural, direct response. Do NOT mention documents, sources, or where the information came from. Answer as if you personally know this information."""
    
    def _build_messages(self, prompt: str) -> List[Dict]:
        """Build messages list for LLM call."""
        # For now, we send the full prompt as a user message
        # The conversation history is embedded in the prompt itself for RAG context
        return [{"role": "user", "content": prompt}]
    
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
