"""Conversation memory management for the Agent."""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Message:
    """A single message in the conversation."""

    role: str  # "system", "user", "assistant", "tool"
    content: str
    tool_call_id: str | None = None
    tool_name: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, str]:
        msg: dict[str, str] = {"role": self.role, "content": self.content}
        if self.tool_call_id:
            msg["tool_call_id"] = self.tool_call_id
        if self.tool_name:
            msg["name"] = self.tool_name
        return msg


class ConversationMemory:
    """Manages the conversation history with a sliding window."""

    def __init__(self, max_messages: int = 100):
        self._messages: list[Message] = []
        self._max_messages = max_messages

    def add(self, role: str, content: str, **kwargs) -> Message:
        """Add a message to the conversation."""
        msg = Message(role=role, content=content, **kwargs)
        self._messages.append(msg)
        self._trim()
        return msg

    def add_system(self, content: str) -> Message:
        return self.add("system", content)

    def add_user(self, content: str) -> Message:
        return self.add("user", content)

    def add_assistant(self, content: str) -> Message:
        return self.add("assistant", content)

    def add_tool_result(self, tool_call_id: str, tool_name: str, content: str) -> Message:
        return self.add(
            "tool", content, tool_call_id=tool_call_id, tool_name=tool_name
        )

    def to_messages(self) -> list[dict[str, str]]:
        """Convert to the format expected by LLM API."""
        return [m.to_dict() for m in self._messages]

    def _trim(self) -> None:
        """Keep only the most recent messages, preserving system prompts."""
        if len(self._messages) <= self._max_messages:
            return
        system_msgs = [m for m in self._messages if m.role == "system"]
        other_msgs = [m for m in self._messages if m.role != "system"]
        keep = max(self._max_messages - len(system_msgs), 10)
        self._messages = system_msgs + other_msgs[-keep:]

    @property
    def last_message(self) -> Message | None:
        return self._messages[-1] if self._messages else None

    @property
    def message_count(self) -> int:
        return len(self._messages)

    def clear(self) -> None:
        self._messages.clear()

    def get_context_summary(self) -> str:
        """Get a summary of the conversation context."""
        user_msgs = [m for m in self._messages if m.role == "user"]
        assistant_msgs = [m for m in self._messages if m.role == "assistant"]
        return (
            f"Conversation: {len(user_msgs)} user messages, "
            f"{len(assistant_msgs)} assistant responses, "
            f"{self.message_count} total messages"
        )