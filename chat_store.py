"""
Persistent local chat storage.

Each chat session is stored as a JSON file under data/chats/.
Provides CRUD helpers used by the Flask API.
"""
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from config import CHATS_DIR


class ChatStore:
    """
    Manages persistent chat sessions backed by local JSON files.

    File layout:
        data/chats/<chat_id>.json
    """

    MAX_MESSAGES_PER_CHAT: int = 10
    MAX_CONCURRENT_CHATS: int = 6

    def __init__(self, chats_dir: Optional[Path] = None):
        self.chats_dir = chats_dir or CHATS_DIR
        self.chats_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _chat_file(self, chat_id: str) -> Path:
        return self.chats_dir / f"{chat_id}.json"

    def _read_chat(self, chat_id: str) -> Optional[Dict]:
        path = self._chat_file(chat_id)
        if not path.exists():
            return None
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None

    def _write_chat(self, chat_data: Dict) -> None:
        path = self._chat_file(chat_data["chat_id"])
        with open(path, "w", encoding="utf-8") as f:
            json.dump(chat_data, f, indent=2, ensure_ascii=False)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def create_chat(self) -> Dict:
        """Create and persist a new chat.  Returns the full chat document."""
        chat_id = str(uuid.uuid4())
        now = datetime.utcnow().isoformat()
        chat_data: Dict = {
            "chat_id": chat_id,
            "created_at": now,
            "updated_at": now,
            "messages": [],
            "message_count": 0,
        }
        self._write_chat(chat_data)
        return chat_data

    def get_chat(self, chat_id: str) -> Optional[Dict]:
        """Load and return a full chat document, or None if not found."""
        return self._read_chat(chat_id)

    def add_message(
        self,
        chat_id: str,
        role: str,
        content: str,
        extra: Optional[Dict] = None,
    ) -> Optional[Dict]:
        """
        Append a message to a chat and persist it.

        Args:
            chat_id: Target chat ID.
            role:    ``"user"`` or ``"assistant"``.
            content: Message text.
            extra:   Optional extra fields merged into the message dict
                     (e.g. ``latency_ms``, ``sources``, ``trace_id``).

        Returns:
            Updated chat document, or ``None`` if the chat does not exist.
        """
        chat = self._read_chat(chat_id)
        if chat is None:
            return None

        message: Dict = {
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow().isoformat(),
        }
        if extra:
            message.update(extra)

        chat["messages"].append(message)
        chat["message_count"] = len(chat["messages"])
        chat["updated_at"] = datetime.utcnow().isoformat()
        self._write_chat(chat)
        return chat

    def get_all_chats(self) -> List[Dict]:
        """
        Return lightweight metadata for every chat, sorted newest-first.

        Each entry: ``{chat_id, created_at, updated_at, message_count}``
        """
        chats: List[Dict] = []
        for path in self.chats_dir.glob("*.json"):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                chats.append(
                    {
                        "chat_id": data["chat_id"],
                        "created_at": data["created_at"],
                        "updated_at": data.get("updated_at", data["created_at"]),
                        "message_count": data.get("message_count", 0),
                    }
                )
            except Exception:
                continue

        chats.sort(key=lambda x: x["created_at"], reverse=True)
        return chats

    def get_active_chats(self, max_count: int = MAX_CONCURRENT_CHATS) -> List[str]:
        """
        Return chat IDs that still have room for more messages
        (i.e. message_count < MAX_MESSAGES_PER_CHAT).

        Args:
            max_count: Upper bound on how many IDs to return.
        """
        all_chats = self.get_all_chats()
        active = [
            c["chat_id"]
            for c in all_chats
            if c["message_count"] < self.MAX_MESSAGES_PER_CHAT
        ]
        return active[:max_count]

    def chat_exists(self, chat_id: str) -> bool:
        return self._chat_file(chat_id).exists()

    def delete_chat(self, chat_id: str) -> bool:
        """Delete a chat file.  Returns True if file existed and was removed."""
        path = self._chat_file(chat_id)
        if path.exists():
            path.unlink()
            return True
        return False

    def cleanup_old_chats(self, keep_count: int = MAX_CONCURRENT_CHATS) -> Dict:
        """
        Delete the oldest chats beyond ``keep_count``.

        Returns:
            ``{deleted_count, remaining_chats}``
        """
        all_chats = self.get_all_chats()  # newest-first
        to_delete = all_chats[keep_count:]

        deleted_count = 0
        for chat in to_delete:
            if self.delete_chat(chat["chat_id"]):
                deleted_count += 1

        return {
            "deleted_count": deleted_count,
            "remaining_chats": len(all_chats) - deleted_count,
        }
