"""
Session-based trace logging for chat conversations.
Each session gets a dedicated JSON file with complete message history.
"""
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from config import LOGS_DIR


class SessionLogger:
    """
    Manages per-session trace logging.
    Each chat session gets a unique UUID and dedicated log file.
    """
    
    def __init__(self, session_id: Optional[str] = None):
        """
        Initialize a new session logger.
        
        Args:
            session_id: Optional session ID (generates UUID if not provided)
        """
        self.session_id = session_id or str(uuid.uuid4())
        self.session_start_time = datetime.utcnow().isoformat()
        self.messages: List[Dict] = []
        self.llm_calls: List[Dict] = []
        
        # Create session log file path
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        self.log_file = LOGS_DIR / f"session_{timestamp}_{self.session_id[:8]}.json"
        
        # Ensure logs directory exists
        LOGS_DIR.mkdir(parents=True, exist_ok=True)
        
        # Write initial session file
        self._write_session_file()
    
    def log_user_message(self, content: str, metadata: Optional[Dict] = None):
        """Log a user message to the session."""
        message = {
            "role": "user",
            "content": content,
            "timestamp": datetime.utcnow().isoformat(),
            "metadata": metadata or {}
        }
        self.messages.append(message)
        self._write_session_file()
        return len(self.messages) - 1  # Return message index
    
    def log_assistant_message(self, content: str, trace_id: Optional[str] = None, 
                              latency_ms: Optional[int] = None, 
                              sources: Optional[List[Dict]] = None,
                              metadata: Optional[Dict] = None):
        """Log an assistant message to the session."""
        message = {
            "role": "assistant",
            "content": content,
            "timestamp": datetime.utcnow().isoformat(),
            "trace_id": trace_id,
            "latency_ms": latency_ms,
            "sources": sources or [],
            "metadata": metadata or {}
        }
        self.messages.append(message)
        self._write_session_file()
        return len(self.messages) - 1
    
    def log_llm_call(self, request_messages: List[Dict], system_prompt: Optional[str],
                     response_content: str, model: str, 
                     usage: Dict, latency_ms: int,
                     error: Optional[str] = None):
        """
        Log a complete LLM call with full prompt and response.
        
        Args:
            request_messages: Complete list of messages sent to LLM
            system_prompt: System prompt used
            response_content: LLM response content
            model: Model name used
            usage: Token usage dict
            latency_ms: Request latency in milliseconds
            error: Error message if call failed
        """
        llm_call = {
            "call_id": f"call_{len(self.llm_calls) + 1}",
            "timestamp": datetime.utcnow().isoformat(),
            "model": model,
            "system_prompt": system_prompt,
            "messages": request_messages,  # Complete prompt messages
            "response": response_content,  # Complete response
            "usage": usage,
            "latency_ms": latency_ms,
            "status": "error" if error else "success"
        }
        
        if error:
            llm_call["error"] = error
        
        self.llm_calls.append(llm_call)
        self._write_session_file()
        return llm_call["call_id"]
    
    def _write_session_file(self):
        """Write current session state to JSON file."""
        session_data = {
            "session_id": self.session_id,
            "session_start_time": self.session_start_time,
            "last_updated": datetime.utcnow().isoformat(),
            "message_count": len(self.messages),
            "llm_call_count": len(self.llm_calls),
            "messages": self.messages,
            "llm_calls": self.llm_calls
        }
        
        with open(self.log_file, 'w', encoding='utf-8') as f:
            json.dump(session_data, f, indent=2, ensure_ascii=False)
    
    def get_session_summary(self) -> Dict:
        """Get a summary of the current session."""
        return {
            "session_id": self.session_id,
            "log_file": str(self.log_file),
            "start_time": self.session_start_time,
            "message_count": len(self.messages),
            "llm_call_count": len(self.llm_calls),
            "last_updated": datetime.utcnow().isoformat()
        }
    
    def get_messages(self) -> List[Dict]:
        """Get all messages in the session."""
        return self.messages.copy()
    
    def get_llm_calls(self) -> List[Dict]:
        """Get all LLM calls in the session."""
        return self.llm_calls.copy()
    
    @staticmethod
    def list_sessions(logs_dir: Optional[Path] = None) -> List[Dict]:
        """List all session log files."""
        logs_dir = logs_dir or LOGS_DIR
        sessions = []
        
        if not logs_dir.exists():
            return sessions
        
        for file_path in logs_dir.glob("session_*.json"):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    sessions.append({
                        "session_id": data.get("session_id"),
                        "start_time": data.get("session_start_time"),
                        "message_count": data.get("message_count", 0),
                        "llm_call_count": data.get("llm_call_count", 0),
                        "file": str(file_path)
                    })
            except Exception:
                continue
        
        # Sort by start time (newest first)
        sessions.sort(key=lambda x: x.get("start_time", ""), reverse=True)
        return sessions
    
    @staticmethod
    def load_session(session_id: str, logs_dir: Optional[Path] = None) -> Optional[Dict]:
        """Load a specific session by ID."""
        logs_dir = logs_dir or LOGS_DIR
        
        for file_path in logs_dir.glob("session_*.json"):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if data.get("session_id") == session_id:
                        return data
            except Exception:
                continue
        
        return None
