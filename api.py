"""
Flask REST API for the TechFlow Customer Support Chat Agent.

Endpoints consumed by inference.py:
    GET  /health
    GET  /api/chats                          -> list all chats (metadata)
    GET  /api/chats/active?max_count=<n>    -> list active chat IDs (< 10 msgs)
    POST /api/chat/create                   -> create a new chat
    POST /api/chat/<chat_id>/message        -> send a message & get response
    POST /api/chats/cleanup                 -> delete oldest chats

Usage:
    python api.py                 # runs on port 5000 by default
    python api.py --port 8080
"""
import argparse
import logging
import time
from datetime import datetime

from flask import Flask, jsonify, request

from chat_agent import RAGChatAgent
from chat_store import ChatStore
from session_logger import SessionLogger
from vector_db import VectorDB

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s – %(message)s",
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Flask app + shared singletons
# ---------------------------------------------------------------------------
app = Flask(__name__)
chat_store = ChatStore()

# Share one VectorDB instance across all agent sessions to avoid repeated
# ChromaDB initialisation cost.
_shared_vector_db: VectorDB = VectorDB()

# In-memory map: chat_id -> RAGChatAgent
# Agents are re-created from the persisted message history on demand so
# that conversation context survives process restarts.
_agents: dict[str, RAGChatAgent] = {}


def _get_or_create_agent(chat_id: str) -> RAGChatAgent:
    """
    Return a live RAGChatAgent for *chat_id*, reconstructing conversation
    history from disk when the agent is first accessed in this process.
    """
    if chat_id in _agents:
        return _agents[chat_id]

    chat_data = chat_store.get_chat(chat_id)
    session_logger = SessionLogger(session_id=chat_id)
    agent = RAGChatAgent(
        vector_db=_shared_vector_db,
        session_logger=session_logger,
    )

    # Replay previous messages so the agent has full context.
    if chat_data:
        for msg in chat_data.get("messages", []):
            if msg["role"] == "user":
                agent._conversation_history.append(
                    {"user": msg["content"], "assistant": ""}
                )
            elif msg["role"] == "assistant" and agent._conversation_history:
                agent._conversation_history[-1]["assistant"] = msg["content"]

    _agents[chat_id] = agent
    return agent


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@app.route("/health", methods=["GET"])
def health():
    """Simple liveness probe."""
    return jsonify({"status": "ok", "timestamp": datetime.utcnow().isoformat()}), 200


# ------------------------------------------------------------------
# Chat management
# ------------------------------------------------------------------


@app.route("/api/chats", methods=["GET"])
def list_chats():
    """Return metadata for all persisted chats."""
    chats = chat_store.get_all_chats()
    return jsonify({"chats": chats, "total": len(chats)}), 200


@app.route("/api/chats/active", methods=["GET"])
def list_active_chats():
    """Return chat IDs that can still receive messages (< 10 messages)."""
    max_count = request.args.get("max_count", 6, type=int)
    active = chat_store.get_active_chats(max_count=max_count)
    return jsonify({"active_chats": active, "count": len(active)}), 200


@app.route("/api/chat/create", methods=["POST"])
def create_chat():
    """Create a new chat session and return its ID."""
    chat_data = chat_store.create_chat()
    chat_id = chat_data["chat_id"]
    logger.info("Created chat %s", chat_id)
    return jsonify({"chat_id": chat_id, "created_at": chat_data["created_at"]}), 201


@app.route("/api/chat/<chat_id>/message", methods=["POST"])
def send_message(chat_id: str):
    """
    Send a user message to a chat and return the agent's response.

    Request JSON:
        { "message": "<text>", "include_sources": true }

    Response JSON:
        {
            "chat_id": "...",
            "response": "...",
            "message_count": <int>,
            "latency_ms": <int>,
            "sources": [...],
            "trace_id": "..."
        }
    """
    if not chat_store.chat_exists(chat_id):
        return jsonify({"error": f"Chat {chat_id} not found"}), 404

    body = request.get_json(silent=True) or {}
    user_message: str = (body.get("message") or "").strip()
    include_sources: bool = body.get("include_sources", True)

    if not user_message:
        return jsonify({"error": "Field 'message' is required and must not be empty"}), 400

    # Enforce 10-message limit (count both user and assistant turns)
    chat_data = chat_store.get_chat(chat_id)
    if chat_data and chat_data["message_count"] >= ChatStore.MAX_MESSAGES_PER_CHAT:
        return jsonify(
            {
                "error": "Chat has reached the maximum message limit (10)",
                "message_count": chat_data["message_count"],
            }
        ), 400

    # Persist the user message immediately
    chat_store.add_message(chat_id, "user", user_message)

    # Run RAG pipeline
    agent = _get_or_create_agent(chat_id)
    try:
        result = agent.chat(user_message, include_sources=include_sources)
    except Exception as exc:
        logger.exception("RAG pipeline error for chat %s", chat_id)
        return jsonify({"error": f"Agent error: {exc}"}), 500

    # Persist the assistant response
    chat_store.add_message(
        chat_id,
        "assistant",
        result["response"],
        extra={
            "trace_id": result.get("trace_id"),
            "latency_ms": result.get("latency_ms"),
            "sources": result.get("sources", []),
        },
    )

    # Refresh message count from disk
    updated = chat_store.get_chat(chat_id)
    message_count = updated["message_count"] if updated else 0

    return jsonify(
        {
            "chat_id": chat_id,
            "response": result["response"],
            "message_count": message_count,
            "latency_ms": result.get("latency_ms"),
            "sources": result.get("sources", []),
            "trace_id": result.get("trace_id"),
        }
    ), 200


@app.route("/api/chats/cleanup", methods=["POST"])
def cleanup_chats():
    """Delete the oldest chats, keeping only the most recent *keep_count*."""
    body = request.get_json(silent=True) or {}
    keep_count: int = int(body.get("keep_count", ChatStore.MAX_CONCURRENT_CHATS))

    result = chat_store.cleanup_old_chats(keep_count=keep_count)

    # Also evict removed agents from memory
    surviving_ids = {c["chat_id"] for c in chat_store.get_all_chats()}
    for cid in list(_agents.keys()):
        if cid not in surviving_ids:
            del _agents[cid]

    return jsonify(result), 200


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def _parse_args():
    parser = argparse.ArgumentParser(description="TechFlow Chatbot REST API")
    parser.add_argument("--host", default="0.0.0.0", help="Bind host (default: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=5000, help="Port (default: 5000)")
    parser.add_argument("--debug", action="store_true", help="Enable Flask debug mode")
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    logger.info("Starting API on %s:%d", args.host, args.port)
    app.run(host=args.host, port=args.port, debug=args.debug)
