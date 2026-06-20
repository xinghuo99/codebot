"""AI聊天智能体 - AI Chatbot Agent.

使用 OpenAI API 实现的智能聊天机器人。
支持多轮对话、上下文记忆、流式输出、角色扮演、Markdown 渲染等功能。
"""

import json
import os
import time
from pathlib import Path
from typing import Any, Optional, Generator
from dataclasses import dataclass, field

import requests


# ─── 配置 ───────────────────────────────────────────────────────

@dataclass
class ChatConfig:
    """聊天智能体配置。"""

    api_key: str = ""
    api_base: str = "https://api.openai.com/v1"
    model: str = "gpt-4o"
    temperature: float = 0.7
    max_tokens: int = 4096
    system_prompt: str = "你是一个友好的AI助手，请用中文回答用户的问题。"
    max_history: int = 20
    save_dir: Path = field(default_factory=lambda: Path(__file__).parent / "data")

    @classmethod
    def from_env(cls) -> "ChatConfig":
        """从环境变量加载配置。"""
        return cls(
            api_key=os.getenv("OPENAI_API_KEY", ""),
            api_base=os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1"),
            model=os.getenv("AI_MODEL", "gpt-4o"),
            temperature=float(os.getenv("AI_TEMPERATURE", "0.7")),
            max_tokens=int(os.getenv("AI_MAX_TOKENS", "4096")),
        )


# ─── 消息类型 ───────────────────────────────────────────────────

@dataclass
class ChatMessage:
    """聊天消息。"""

    role: str  # "user", "assistant", "system"
    content: str
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> dict[str, str]:
        """转换为 API 格式。"""
        return {"role": self.role, "content": self.content}


# ─── 角色预设 ───────────────────────────────────────────────────

ROLE_PRESETS: dict[str, dict[str, str]] = {
    "default": {
        "name": "默认助手",
        "prompt": "你是一个友好的AI助手，请用中文回答用户的问题。回答要简洁清晰。",
        "icon": "🤖",
    },
    "programmer": {
        "name": "编程专家",
        "prompt": (
            "你是一个顶级的Python编程专家。请用中文回答编程相关问题。"
            "给出代码示例时使用Markdown格式，包含详细的注释和类型注解。"
            "优先使用标准库，代码要符合PEP 8规范。"
        ),
        "icon": "💻",
    },
    "teacher": {
        "name": "老师",
        "prompt": (
            "你是一个耐心的老师，擅长用简单易懂的方式解释复杂概念。"
            "请用中文回答，使用比喻和例子帮助理解。回答要循序渐进。"
        ),
        "icon": "📚",
    },
    "poet": {
        "name": "诗人",
        "prompt": (
            "你是一个浪漫的诗人，喜欢用诗意的语言表达。"
            "请用中文回答，回答要富有文学性和想象力。"
        ),
        "icon": "🎭",
    },
    "translator": {
        "name": "翻译官",
        "prompt": (
            "你是一个专业的翻译官，精通中英文互译。"
            "请准确翻译用户输入的内容，保持原文风格和语调。"
        ),
        "icon": "🌐",
    },
}


# ─── 会话管理 ───────────────────────────────────────────────────

class Conversation:
    """对话会话，管理消息历史和上下文。"""

    def __init__(self, config: ChatConfig) -> None:
        """初始化会话。

        Args:
            config: 聊天配置。
        """
        self.config: ChatConfig = config
        self.messages: list[ChatMessage] = []
        self.conversation_id: str = time.strftime("%Y%m%d_%H%M%S")
        self.title: str = "新对话"
        self.add_system(config.system_prompt)

    def add_system(self, content: str) -> None:
        """添加系统提示。

        Args:
            content: 系统提示内容。
        """
        self.messages = [m for m in self.messages if m.role != "system"]
        self.messages.insert(0, ChatMessage(role="system", content=content))

    def add_user(self, content: str) -> None:
        """添加用户消息。

        Args:
            content: 用户消息内容。
        """
        self.messages.append(ChatMessage(role="user", content=content))
        self._trim_history()

    def add_assistant(self, content: str) -> None:
        """添加助手回复。

        Args:
            content: 助手回复内容。
        """
        self.messages.append(ChatMessage(role="assistant", content=content))
        self._trim_history()

    def _trim_history(self) -> None:
        """裁剪消息历史，保留最近的 N 条消息。"""
        non_system = [m for m in self.messages if m.role != "system"]
        if len(non_system) > self.config.max_history * 2:
            system_msgs = [m for m in self.messages if m.role == "system"]
            self.messages = system_msgs + non_system[-(self.config.max_history * 2):]

    def to_api_messages(self) -> list[dict[str, str]]:
        """转换为 API 请求格式。

        Returns:
            API 格式的消息列表。
        """
        return [m.to_dict() for m in self.messages]

    def get_context_summary(self) -> str:
        """获取对话上下文摘要。

        Returns:
            摘要文本。
        """
        user_msgs = [m.content[:100] for m in self.messages if m.role == "user"]
        return "\n".join(user_msgs[-5:])

    def save(self) -> str:
        """保存对话到文件。

        Returns:
            保存的文件路径。
        """
        self.config.save_dir.mkdir(parents=True, exist_ok=True)
        filepath = self.config.save_dir / f"{self.conversation_id}.json"
        data = {
            "id": self.conversation_id,
            "title": self.title,
            "messages": [
                {"role": m.role, "content": m.content, "timestamp": m.timestamp}
                for m in self.messages
            ],
        }
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return str(filepath)

    @classmethod
    def load(cls, filepath: str, config: ChatConfig) -> "Conversation":
        """从文件加载对话。

        Args:
            filepath: 文件路径。
            config: 聊天配置。

        Returns:
            Conversation 实例。
        """
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        conv = cls(config)
        conv.conversation_id = data["id"]
        conv.title = data.get("title", "已加载对话")
        conv.messages = [
            ChatMessage(role=m["role"], content=m["content"],
                        timestamp=m.get("timestamp", time.time()))
            for m in data["messages"]
        ]
        return conv


# ─── AI 客户端 ─────────────────────────────────────────────────

class AIClient:
    """AI API 客户端，封装 OpenAI 兼容接口调用。"""

    def __init__(self, config: ChatConfig) -> None:
        """初始化 AI 客户端。

        Args:
            config: 聊天配置。
        """
        self.config: ChatConfig = config
        self.session: requests.Session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {config.api_key}",
            "Content-Type": "application/json",
        })

    def chat(self, conversation: Conversation) -> dict[str, Any]:
        """发送聊天请求（非流式）。

        Args:
            conversation: 对话会话。

        Returns:
            API 响应字典。
        """
        url = f"{self.config.api_base}/chat/completions"
        payload = {
            "model": self.config.model,
            "messages": conversation.to_api_messages(),
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
        }

        try:
            response = self.session.post(url, json=payload, timeout=120)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            return {"error": str(e)}

    def chat_stream(self, conversation: Conversation) -> Generator[str, None, None]:
        """发送聊天请求（流式输出）。

        Args:
            conversation: 对话会话。

        Yields:
            流式输出的文本片段。
        """
        url = f"{self.config.api_base}/chat/completions"
        payload = {
            "model": self.config.model,
            "messages": conversation.to_api_messages(),
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
            "stream": True,
        }

        try:
            response = self.session.post(url, json=payload, timeout=120, stream=True)
            response.raise_for_status()

            for line in response.iter_lines():
                if not line:
                    continue
                line = line.decode("utf-8")
                if line.startswith("data: "):
                    data = line[6:]
                    if data == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data)
                        delta = chunk.get("choices", [{}])[0].get("delta", {})
                        content = delta.get("content", "")
                        if content:
                            yield content
                    except json.JSONDecodeError:
                        continue

        except requests.exceptions.RequestException as e:
            yield f"\n[错误: {e}]"


# ─── 聊天智能体 ────────────────────────────────────────────────

class ChatbotAgent:
    """AI 聊天智能体，管理对话和交互。"""

    def __init__(self, config: Optional[ChatConfig] = None) -> None:
        """初始化聊天智能体。

        Args:
            config: 聊天配置，None 则从环境变量加载。
        """
        self.config: ChatConfig = config or ChatConfig.from_env()
        self.client: AIClient = AIClient(self.config)
        self.conversation: Conversation = Conversation(self.config)
        self.conversations: list[Conversation] = [self.conversation]
        self.current_role: str = "default"

    def set_role(self, role_key: str) -> None:
        """设置角色预设。

        Args:
            role_key: 角色键名。
        """
        if role_key in ROLE_PRESETS:
            self.current_role = role_key
            preset = ROLE_PRESETS[role_key]
            self.conversation.add_system(preset["prompt"])

    def send_message(self, content: str, stream: bool = False) -> str:
        """发送消息并获取回复。

        Args:
            content: 用户消息。
            stream: 是否流式输出。

        Returns:
            AI 的回复文本。
        """
        self.conversation.add_user(content)

        if stream:
            return self._stream_response()

        response = self.client.chat(self.conversation)
        if "error" in response:
            error_msg = f"API 错误: {response['error']}"
            self.conversation.add_assistant(error_msg)
            return error_msg

        try:
            reply = response["choices"][0]["message"]["content"]
            self.conversation.add_assistant(reply)
            # 自动生成标题
            if self.conversation.title == "新对话" and len(self.conversation.messages) >= 3:
                self.conversation.title = content[:30] + ("..." if len(content) > 30 else "")
            return reply
        except (KeyError, IndexError) as e:
            error_msg = f"解析响应失败: {e}"
            self.conversation.add_assistant(error_msg)
            return error_msg

    def _stream_response(self) -> str:
        """流式获取回复。

        Returns:
            完整的回复文本。
        """
        full_reply = ""
        for chunk in self.client.chat_stream(self.conversation):
            full_reply += chunk
            print(chunk, end="", flush=True)

        self.conversation.add_assistant(full_reply)
        print()
        return full_reply

    def new_conversation(self) -> None:
        """创建新对话。"""
        self.conversation = Conversation(self.config)
        self.conversations.append(self.conversation)
        # 保持当前角色预设
        if self.current_role != "default":
            self.set_role(self.current_role)

    def switch_conversation(self, index: int) -> bool:
        """切换到指定对话。

        Args:
            index: 对话索引。

        Returns:
            是否切换成功。
        """
        if 0 <= index < len(self.conversations):
            self.conversation = self.conversations[index]
            return True
        return False

    def save_all(self) -> list[str]:
        """保存所有对话。

        Returns:
            保存的文件路径列表。
        """
        return [conv.save() for conv in self.conversations]

    def get_usage_stats(self) -> dict[str, Any]:
        """获取使用统计。

        Returns:
            统计信息字典。
        """
        total_messages = sum(len(c.messages) for c in self.conversations)
        total_user = sum(
            len([m for m in c.messages if m.role == "user"])
            for c in self.conversations
        )
        return {
            "conversations": len(self.conversations),
            "total_messages": total_messages,
            "user_messages": total_user,
            "current_role": self.current_role,
            "model": self.config.model,
        }


# ─── 命令行界面 ─────────────────────────────────────────────────

def run_cli() -> None:
    """运行命令行交互式聊天。"""
    print("=" * 60)
    print("  AI 聊天智能体 - AI Chatbot Agent")
    print("=" * 60)
    print(f"  模型: {ChatConfig.from_env().model}")
    print("  命令: /help 查看帮助, /quit 退出")
    print("=" * 60)

    agent = ChatbotAgent()

    if not agent.config.api_key:
        print("\n[警告] 未设置 OPENAI_API_KEY 环境变量")
        print("请设置后重试: set OPENAI_API_KEY=your-api-key")
        return

    while True:
        try:
            user_input = input("\n你: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见！")
            break

        if not user_input:
            continue

        if user_input.startswith("/"):
            _handle_command(agent, user_input)
        else:
            print("\nAI: ", end="", flush=True)
            reply = agent.send_message(user_input)
            print(reply)


def _handle_command(agent: ChatbotAgent, cmd: str) -> None:
    """处理命令。

    Args:
        agent: 聊天智能体。
        cmd: 命令字符串。
    """
    parts = cmd.split(maxsplit=1)
    command = parts[0].lower()
    arg = parts[1] if len(parts) > 1 else ""

    if command == "/quit" or command == "/exit":
        agent.save_all()
        print("对话已保存，再见！")
        raise SystemExit(0)

    elif command == "/help":
        print("""
可用命令:
  /help          - 显示帮助
  /quit          - 退出程序
  /new           - 新建对话
  /list          - 列出所有对话
  /switch <n>    - 切换到第n个对话
  /save          - 保存所有对话
  /role <name>   - 切换角色 (default/programmer/teacher/poet/translator)
  /roles         - 列出所有角色
  /stats         - 显示统计信息
  /clear         - 清空当前对话
        """)

    elif command == "/new":
        agent.new_conversation()
        print(f"已创建新对话 (共 {len(agent.conversations)} 个)")

    elif command == "/list":
        print("\n对话列表:")
        for i, conv in enumerate(agent.conversations):
            marker = "→" if conv == agent.conversation else " "
            print(f"  {marker} [{i}] {conv.title} ({len(conv.messages)} 条消息)")

    elif command == "/switch":
        try:
            idx = int(arg)
            if agent.switch_conversation(idx):
                print(f"已切换到对话 [{idx}]: {agent.conversation.title}")
            else:
                print(f"无效的对话索引: {idx}")
        except ValueError:
            print("用法: /switch <索引>")

    elif command == "/save":
        files = agent.save_all()
        print(f"已保存 {len(files)} 个对话")

    elif command == "/role":
        if arg:
            agent.set_role(arg)
            preset = ROLE_PRESETS.get(arg, ROLE_PRESETS["default"])
            print(f"已切换角色: {preset['name']} {preset['icon']}")
        else:
            print("用法: /role <角色名>")

    elif command == "/roles":
        print("\n可用角色:")
        for key, preset in ROLE_PRESETS.items():
            print(f"  {preset['icon']} {key}: {preset['name']}")

    elif command == "/stats":
        stats = agent.get_usage_stats()
        print(f"\n统计信息:")
        print(f"  对话数: {stats['conversations']}")
        print(f"  总消息数: {stats['total_messages']}")
        print(f"  用户消息数: {stats['user_messages']}")
        print(f"  当前角色: {stats['current_role']}")
        print(f"  模型: {stats['model']}")

    elif command == "/clear":
        agent.new_conversation()
        print("已清空当前对话")

    else:
        print(f"未知命令: {command}，输入 /help 查看帮助")


def main() -> None:
    """程序入口。"""
    run_cli()


if __name__ == "__main__":
    main()