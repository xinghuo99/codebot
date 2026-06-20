"""AI聊天智能体测试用例。"""

import json
import time
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch


class TestChatConfig:
    """配置测试。"""

    def test_default_config(self) -> None:
        """测试默认配置。"""
        from chatbot import ChatConfig
        config = ChatConfig()
        assert config.model == "gpt-4o"
        assert config.temperature == 0.7
        assert config.max_tokens == 4096

    def test_custom_config(self) -> None:
        """测试自定义配置。"""
        from chatbot import ChatConfig
        config = ChatConfig(
            api_key="test-key",
            model="gpt-3.5-turbo",
            temperature=0.5,
            max_tokens=2048,
            max_history=10,
        )
        assert config.api_key == "test-key"
        assert config.model == "gpt-3.5-turbo"
        assert config.temperature == 0.5
        assert config.max_tokens == 2048
        assert config.max_history == 10


class TestChatMessage:
    """消息测试。"""

    def test_message_creation(self) -> None:
        """测试消息创建。"""
        from chatbot import ChatMessage
        msg = ChatMessage(role="user", content="Hello")
        assert msg.role == "user"
        assert msg.content == "Hello"
        assert msg.timestamp > 0

    def test_message_to_dict(self) -> None:
        """测试消息转字典。"""
        from chatbot import ChatMessage
        msg = ChatMessage(role="assistant", content="Hi there")
        d = msg.to_dict()
        assert d == {"role": "assistant", "content": "Hi there"}


class TestConversation:
    """对话会话测试。"""

    def test_initialization(self) -> None:
        """测试会话初始化。"""
        from chatbot import ChatConfig, Conversation
        config = ChatConfig()
        conv = Conversation(config)
        assert len(conv.messages) == 1  # system prompt
        assert conv.messages[0].role == "system"

    def test_add_user_message(self) -> None:
        """测试添加用户消息。"""
        from chatbot import ChatConfig, Conversation
        config = ChatConfig()
        conv = Conversation(config)
        conv.add_user("Hello")
        assert conv.messages[-1].role == "user"
        assert conv.messages[-1].content == "Hello"

    def test_add_assistant_message(self) -> None:
        """测试添加助手消息。"""
        from chatbot import ChatConfig, Conversation
        config = ChatConfig()
        conv = Conversation(config)
        conv.add_assistant("Hi there")
        assert conv.messages[-1].role == "assistant"
        assert conv.messages[-1].content == "Hi there"

    def test_add_system_message(self) -> None:
        """测试添加系统消息。"""
        from chatbot import ChatConfig, Conversation
        config = ChatConfig()
        conv = Conversation(config)
        conv.add_system("New system prompt")
        system_msgs = [m for m in conv.messages if m.role == "system"]
        assert len(system_msgs) == 1
        assert system_msgs[0].content == "New system prompt"

    def test_to_api_messages(self) -> None:
        """测试转换为 API 格式。"""
        from chatbot import ChatConfig, Conversation
        config = ChatConfig()
        conv = Conversation(config)
        conv.add_user("Hello")
        conv.add_assistant("Hi")
        messages = conv.to_api_messages()
        assert len(messages) == 3
        assert all(isinstance(m, dict) for m in messages)

    def test_trim_history(self) -> None:
        """测试消息裁剪。"""
        from chatbot import ChatConfig, Conversation
        config = ChatConfig(max_history=2)
        conv = Conversation(config)
        for i in range(20):
            conv.add_user(f"msg{i}")
            conv.add_assistant(f"reply{i}")
        # 应有大量消息被裁剪
        non_system = [m for m in conv.messages if m.role != "system"]
        assert len(non_system) <= config.max_history * 2

    def test_save_and_load(self, tmp_path: Path) -> None:
        """测试保存和加载对话。"""
        from chatbot import ChatConfig, Conversation
        config = ChatConfig(save_dir=tmp_path)
        conv = Conversation(config)
        conv.add_user("Hello")
        conv.add_assistant("Hi")
        filepath = conv.save()
        assert Path(filepath).exists()

        loaded = Conversation.load(filepath, config)
        assert len(loaded.messages) == len(conv.messages)
        assert loaded.messages[-1].content == "Hi"

    def test_context_summary(self) -> None:
        """测试上下文摘要。"""
        from chatbot import ChatConfig, Conversation
        config = ChatConfig()
        conv = Conversation(config)
        conv.add_user("What is Python?")
        conv.add_user("How to code?")
        summary = conv.get_context_summary()
        assert "What is Python?" in summary
        assert "How to code?" in summary


class TestRolePresets:
    """角色预设测试。"""

    def test_presets_exist(self) -> None:
        """测试预设存在。"""
        from chatbot import ROLE_PRESETS
        assert "default" in ROLE_PRESETS
        assert "programmer" in ROLE_PRESETS
        assert "teacher" in ROLE_PRESETS
        assert "poet" in ROLE_PRESETS
        assert "translator" in ROLE_PRESETS

    def test_preset_structure(self) -> None:
        """测试预设结构。"""
        from chatbot import ROLE_PRESETS
        for key, preset in ROLE_PRESETS.items():
            assert "name" in preset
            assert "prompt" in preset
            assert "icon" in preset


class TestChatbotAgent:
    """聊天智能体测试。"""

    def test_initialization(self) -> None:
        """测试初始化。"""
        from chatbot import ChatConfig, ChatbotAgent
        config = ChatConfig(api_key="test")
        agent = ChatbotAgent(config)
        assert agent.current_role == "default"
        assert len(agent.conversations) == 1

    def test_set_role(self) -> None:
        """测试设置角色。"""
        from chatbot import ChatConfig, ChatbotAgent
        config = ChatConfig(api_key="test")
        agent = ChatbotAgent(config)
        agent.set_role("programmer")
        assert agent.current_role == "programmer"

    def test_new_conversation(self) -> None:
        """测试新建对话。"""
        from chatbot import ChatConfig, ChatbotAgent
        config = ChatConfig(api_key="test")
        agent = ChatbotAgent(config)
        agent.new_conversation()
        assert len(agent.conversations) == 2

    def test_switch_conversation(self) -> None:
        """测试切换对话。"""
        from chatbot import ChatConfig, ChatbotAgent
        config = ChatConfig(api_key="test")
        agent = ChatbotAgent(config)
        agent.new_conversation()
        assert agent.switch_conversation(0) is True
        assert agent.switch_conversation(99) is False

    def test_get_usage_stats(self) -> None:
        """测试使用统计。"""
        from chatbot import ChatConfig, ChatbotAgent
        config = ChatConfig(api_key="test")
        agent = ChatbotAgent(config)
        stats = agent.get_usage_stats()
        assert stats["conversations"] == 1
        assert stats["current_role"] == "default"
        assert stats["model"] == "gpt-4o"


class TestAIClient:
    """AI 客户端测试。"""

    def test_initialization(self) -> None:
        """测试客户端初始化。"""
        from chatbot import ChatConfig, AIClient
        config = ChatConfig(api_key="test")
        client = AIClient(config)
        assert client.config.api_key == "test"

    @patch("chatbot.requests.Session.post")
    def test_chat_success(self, mock_post: MagicMock) -> None:
        """测试聊天成功。"""
        from chatbot import ChatConfig, ChatMessage, AIClient, Conversation
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "Hello!"}}],
        }
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response

        config = ChatConfig(api_key="test")
        client = AIClient(config)
        conv = Conversation(config)
        conv.add_user("Hi")

        response = client.chat(conv)
        assert "choices" in response
        assert response["choices"][0]["message"]["content"] == "Hello!"

    @patch("chatbot.requests.Session.post")
    def test_chat_error(self, mock_post: MagicMock) -> None:
        """测试聊天错误。"""
        from chatbot import ChatConfig, AIClient, Conversation
        import requests as _requests
        mock_post.side_effect = _requests.exceptions.RequestException("Connection error")

        config = ChatConfig(api_key="test")
        client = AIClient(config)
        conv = Conversation(config)

        response = client.chat(conv)
        assert "error" in response