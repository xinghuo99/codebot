"""Tests for conversation memory module."""

from codebot.core.memory import ConversationMemory, Message


class TestMessage:
    """Tests for Message dataclass."""

    def test_create_message(self):
        msg = Message(role="user", content="Hello")
        assert msg.role == "user"
        assert msg.content == "Hello"
        assert msg.tool_call_id is None
        assert msg.tool_name is None

    def test_to_dict(self):
        msg = Message(role="assistant", content="Hi there")
        d = msg.to_dict()
        assert d == {"role": "assistant", "content": "Hi there"}

    def test_to_dict_with_tool(self):
        msg = Message(
            role="tool",
            content='{"result": "ok"}',
            tool_call_id="call_123",
            tool_name="file_ops",
        )
        d = msg.to_dict()
        assert d["role"] == "tool"
        assert d["tool_call_id"] == "call_123"
        assert d["name"] == "file_ops"


class TestConversationMemory:
    """Tests for ConversationMemory."""

    def test_add_messages(self):
        memory = ConversationMemory()
        memory.add_system("You are a helpful assistant.")
        memory.add_user("Hello")
        memory.add_assistant("Hi! How can I help?")

        assert memory.message_count == 3
        assert memory.last_message.content == "Hi! How can I help?"

    def test_to_messages(self):
        memory = ConversationMemory()
        memory.add_system("System prompt")
        memory.add_user("Question")

        msgs = memory.to_messages()
        assert len(msgs) == 2
        assert msgs[0]["role"] == "system"
        assert msgs[1]["role"] == "user"

    def test_add_tool_result(self):
        memory = ConversationMemory()
        memory.add_tool_result("call_001", "file_ops", '{"success": true}')

        msg = memory.last_message
        assert msg.role == "tool"
        assert msg.tool_call_id == "call_001"
        assert msg.tool_name == "file_ops"

    def test_trim_preserves_system(self):
        memory = ConversationMemory(max_messages=5)
        memory.add_system("System prompt 1")
        memory.add_system("System prompt 2")

        for i in range(20):
            memory.add_user(f"Message {i}")

        msgs = memory.to_messages()
        system_count = sum(1 for m in msgs if m["role"] == "system")
        assert system_count == 2  # System prompts preserved

    def test_clear(self):
        memory = ConversationMemory()
        memory.add_system("System")
        memory.add_user("Hello")
        memory.clear()

        assert memory.message_count == 0

    def test_context_summary(self):
        memory = ConversationMemory()
        memory.add_user("Q1")
        memory.add_assistant("A1")
        memory.add_user("Q2")

        summary = memory.get_context_summary()
        assert "2 user messages" in summary
        assert "1 assistant" in summary