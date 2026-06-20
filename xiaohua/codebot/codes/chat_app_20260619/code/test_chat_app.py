"""网络聊天应用测试用例。"""

import json
import time
import pytest
from unittest.mock import MagicMock, patch


class TestMessage:
    """消息协议测试。"""

    def test_message_creation(self) -> None:
        """测试消息创建。"""
        from chat_app import Message
        msg = Message(
            msg_type="chat",
            sender="user1",
            content="Hello",
        )
        assert msg.msg_type == "chat"
        assert msg.sender == "user1"
        assert msg.content == "Hello"

    def test_message_serialization(self) -> None:
        """测试消息序列化。"""
        from chat_app import Message
        msg = Message(
            msg_type="chat",
            sender="user1",
            content="Hello World",
        )
        json_str = msg.to_json()
        assert isinstance(json_str, str)
        data = json.loads(json_str)
        assert data["msg_type"] == "chat"
        assert data["sender"] == "user1"
        assert data["content"] == "Hello World"

    def test_message_deserialization(self) -> None:
        """测试消息反序列化。"""
        from chat_app import Message
        original = Message(
            msg_type="private",
            sender="alice",
            receiver="bob",
            content="Hi Bob",
        )
        json_str = original.to_json()
        restored = Message.from_json(json_str)
        assert restored.msg_type == "private"
        assert restored.sender == "alice"
        assert restored.receiver == "bob"
        assert restored.content == "Hi Bob"

    def test_message_file_transfer(self) -> None:
        """测试文件传输消息。"""
        from chat_app import Message
        msg = Message(
            msg_type="file",
            sender="user1",
            file_name="test.txt",
            file_data="SGVsbG8=",
        )
        assert msg.file_name == "test.txt"
        assert msg.file_data == "SGVsbG8="

    def test_message_system(self) -> None:
        """测试系统消息。"""
        from chat_app import Message
        msg = Message(
            msg_type="system",
            content="User joined",
        )
        assert msg.msg_type == "system"
        assert msg.sender == ""


class TestChatServer:
    """聊天服务器测试。"""

    def test_initialization(self) -> None:
        """测试服务器初始化。"""
        from chat_app import ChatServer
        server = ChatServer(host="127.0.0.1", port=9999)
        assert server.host == "127.0.0.1"
        assert server.port == 9999
        assert server.clients == {}
        assert not server.running


class TestChatClient:
    """聊天客户端测试。"""

    def test_initialization(self) -> None:
        """测试客户端初始化。"""
        from chat_app import ChatClient
        client = ChatClient()
        assert client.nickname == ""
        assert not client.connected
        assert not client.running

    def test_connect_failure(self) -> None:
        """测试连接失败。"""
        from chat_app import ChatClient
        client = ChatClient()
        result = client.connect("127.0.0.1", 19999, "test_user")
        assert not result
        assert not client.connected

    def test_send_message_when_disconnected(self) -> None:
        """测试未连接时发送消息。"""
        from chat_app import ChatClient
        client = ChatClient()
        # 不应抛出异常
        client.send_message("hello")

    def test_disconnect_when_not_connected(self) -> None:
        """测试未连接时断开。"""
        from chat_app import ChatClient
        client = ChatClient()
        # 不应抛出异常
        client.disconnect()