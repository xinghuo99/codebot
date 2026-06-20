"""网络聊天应用程序 - Network Chat Application.

使用 socket + tkinter 实现的局域网聊天应用。
支持多客户端连接、私聊、群聊、文件传输、在线用户列表等功能。
"""

import socket
import threading
import json
import time
import os
from typing import Any, Optional, Callable
from dataclasses import dataclass, field


# ─── 协议定义 ───────────────────────────────────────────────────

@dataclass
class Message:
    """聊天消息数据结构。"""

    msg_type: str  # "chat", "private", "system", "file", "join", "leave"
    sender: str = ""
    receiver: str = ""  # 私聊目标，空为群聊
    content: str = ""
    timestamp: float = field(default_factory=time.time)
    file_name: str = ""
    file_data: str = ""  # base64 编码的文件数据

    def to_json(self) -> str:
        """序列化为 JSON 字符串。"""
        return json.dumps(self.__dict__, ensure_ascii=False)

    @classmethod
    def from_json(cls, json_str: str) -> "Message":
        """从 JSON 字符串反序列化。

        Args:
            json_str: JSON 字符串。

        Returns:
            Message 实例。
        """
        data = json.loads(json_str)
        return cls(**data)


# ─── 服务器 ─────────────────────────────────────────────────────

class ChatServer:
    """聊天服务器，管理客户端连接和消息转发。"""

    def __init__(self, host: str = "0.0.0.0", port: int = 8888) -> None:
        """初始化聊天服务器。

        Args:
            host: 监听地址。
            port: 监听端口。
        """
        self.host: str = host
        self.port: int = port
        self.server_socket: Optional[socket.socket] = None
        self.clients: dict[socket.socket, str] = {}  # socket -> nickname
        self.running: bool = False
        self.lock: threading.Lock = threading.Lock()

    def start(self) -> None:
        """启动服务器。"""
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(50)
        self.running = True
        print(f"[Server] 聊天服务器已启动: {self.host}:{self.port}")

        # 接受连接的线程
        accept_thread = threading.Thread(target=self._accept_connections, daemon=True)
        accept_thread.start()

    def _accept_connections(self) -> None:
        """接受客户端连接。"""
        while self.running and self.server_socket:
            try:
                client_socket, addr = self.server_socket.accept()
                print(f"[Server] 新连接: {addr}")
                client_thread = threading.Thread(
                    target=self._handle_client,
                    args=(client_socket, addr),
                    daemon=True,
                )
                client_thread.start()
            except OSError:
                if self.running:
                    print("[Server] 接受连接出错")
                break

    def _handle_client(self, client_socket: socket.socket, addr: tuple) -> None:
        """处理客户端通信。

        Args:
            client_socket: 客户端 socket。
            addr: 客户端地址。
        """
        nickname = ""
        try:
            while self.running:
                data = client_socket.recv(65536)
                if not data:
                    break

                msg = Message.from_json(data.decode("utf-8"))

                if msg.msg_type == "join":
                    nickname = msg.sender
                    with self.lock:
                        self.clients[client_socket] = nickname
                    self._broadcast(Message(
                        msg_type="system",
                        content=f"{nickname} 加入了聊天室",
                    ))
                    self._send_user_list()
                    print(f"[Server] {nickname} 加入 ({addr})")

                elif msg.msg_type == "chat":
                    self._broadcast(msg)

                elif msg.msg_type == "private":
                    self._send_private(msg)

                elif msg.msg_type == "file":
                    self._broadcast(msg)

                elif msg.msg_type == "leave":
                    break

        except (ConnectionResetError, ConnectionAbortedError, OSError):
            pass
        finally:
            with self.lock:
                if client_socket in self.clients:
                    nickname = self.clients.pop(client_socket)
                    self._broadcast(Message(
                        msg_type="system",
                        content=f"{nickname} 离开了聊天室",
                    ))
                    self._send_user_list()
                    print(f"[Server] {nickname} 离开")
            client_socket.close()

    def _broadcast(self, msg: Message) -> None:
        """广播消息给所有客户端。

        Args:
            msg: 要广播的消息。
        """
        with self.lock:
            disconnected = []
            for client in self.clients:
                try:
                    client.send(msg.to_json().encode("utf-8"))
                except OSError:
                    disconnected.append(client)

            for client in disconnected:
                if client in self.clients:
                    del self.clients[client]
                client.close()

    def _send_private(self, msg: Message) -> None:
        """发送私聊消息。

        Args:
            msg: 私聊消息。
        """
        with self.lock:
            for client, nickname in self.clients.items():
                if nickname == msg.receiver:
                    try:
                        client.send(msg.to_json().encode("utf-8"))
                    except OSError:
                        pass
                    return

            # 如果目标用户不存在，通知发送者
            for client, nickname in self.clients.items():
                if nickname == msg.sender:
                    try:
                        error_msg = Message(
                            msg_type="system",
                            content=f"用户 {msg.receiver} 不在线",
                            receiver=msg.sender,
                        )
                        client.send(error_msg.to_json().encode("utf-8"))
                    except OSError:
                        pass
                    break

    def _send_user_list(self) -> None:
        """向所有客户端发送在线用户列表。"""
        with self.lock:
            user_list = list(self.clients.values())
            msg = Message(
                msg_type="system",
                content=json.dumps({"type": "user_list", "users": user_list}),
            )
            self._broadcast(msg)

    def stop(self) -> None:
        """停止服务器。"""
        self.running = False
        with self.lock:
            for client in list(self.clients.keys()):
                try:
                    client.close()
                except OSError:
                    pass
            self.clients.clear()

        if self.server_socket:
            try:
                self.server_socket.close()
            except OSError:
                pass

        print("[Server] 服务器已停止")


# ─── 客户端 ─────────────────────────────────────────────────────

class ChatClient:
    """聊天客户端，管理服务器连接和消息收发。"""

    def __init__(self) -> None:
        """初始化聊天客户端。"""
        self.socket: Optional[socket.socket] = None
        self.nickname: str = ""
        self.connected: bool = False
        self.running: bool = False
        self.on_message: Optional[Callable[[Message], None]] = None
        self.on_user_list: Optional[Callable[[list[str]], None]] = None
        self.on_status: Optional[Callable[[str], None]] = None

    def connect(self, host: str, port: int, nickname: str) -> bool:
        """连接到服务器。

        Args:
            host: 服务器地址。
            port: 服务器端口。
            nickname: 昵称。

        Returns:
            是否连接成功。
        """
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(5)
            self.socket.connect((host, port))
            self.socket.settimeout(None)
            self.nickname = nickname
            self.connected = True
            self.running = True

            # 发送加入消息
            self._send(Message(msg_type="join", sender=nickname))

            # 启动接收线程
            recv_thread = threading.Thread(target=self._receive_loop, daemon=True)
            recv_thread.start()

            self._notify_status(f"已连接到 {host}:{port}")
            return True

        except (socket.timeout, ConnectionRefusedError, OSError) as e:
            self._notify_status(f"连接失败: {e}")
            return False

    def _receive_loop(self) -> None:
        """接收消息循环。"""
        while self.running and self.socket:
            try:
                data = self.socket.recv(65536)
                if not data:
                    break

                msg = Message.from_json(data.decode("utf-8"))

                # 处理用户列表消息
                if msg.msg_type == "system":
                    try:
                        info = json.loads(msg.content)
                        if info.get("type") == "user_list" and self.on_user_list:
                            self.on_user_list(info["users"])
                            continue
                    except (json.JSONDecodeError, KeyError):
                        pass

                if self.on_message:
                    self.on_message(msg)

            except (ConnectionResetError, ConnectionAbortedError, OSError):
                break
            except json.JSONDecodeError:
                continue

        self.connected = False
        self._notify_status("与服务器断开连接")

    def send_message(self, content: str, receiver: str = "") -> None:
        """发送聊天消息。

        Args:
            content: 消息内容。
            receiver: 私聊目标（空为群聊）。
        """
        msg_type = "private" if receiver else "chat"
        msg = Message(
            msg_type=msg_type,
            sender=self.nickname,
            receiver=receiver,
            content=content,
        )
        self._send(msg)

    def send_file(self, file_path: str, receiver: str = "") -> None:
        """发送文件。

        Args:
            file_path: 文件路径。
            receiver: 私聊目标（空为群聊）。
        """
        import base64

        if not os.path.exists(file_path):
            self._notify_status(f"文件不存在: {file_path}")
            return

        try:
            with open(file_path, "rb") as f:
                file_data = base64.b64encode(f.read()).decode("utf-8")

            msg = Message(
                msg_type="file",
                sender=self.nickname,
                receiver=receiver,
                file_name=os.path.basename(file_path),
                file_data=file_data,
            )
            self._send(msg)
            self._notify_status(f"文件已发送: {os.path.basename(file_path)}")
        except OSError as e:
            self._notify_status(f"发送文件失败: {e}")

    def _send(self, msg: Message) -> None:
        """发送原始消息。

        Args:
            msg: 要发送的消息。
        """
        if self.socket and self.connected:
            try:
                self.socket.send(msg.to_json().encode("utf-8"))
            except OSError:
                self.connected = False

    def disconnect(self) -> None:
        """断开连接。"""
        if self.connected:
            self._send(Message(msg_type="leave", sender=self.nickname))
            self.running = False
            self.connected = False
            if self.socket:
                try:
                    self.socket.close()
                except OSError:
                    pass
            self._notify_status("已断开连接")

    def _notify_status(self, text: str) -> None:
        """通知状态变化。

        Args:
            text: 状态文本。
        """
        if self.on_status:
            self.on_status(text)


# ─── 命令行入口 ─────────────────────────────────────────────────

def run_server(host: str = "0.0.0.0", port: int = 8888) -> None:
    """启动聊天服务器。

    Args:
        host: 监听地址。
        port: 监听端口。
    """
    server = ChatServer(host, port)
    server.start()
    try:
        while True:
            cmd = input()
            if cmd.lower() == "stop":
                server.stop()
                break
            elif cmd.lower() == "users":
                print(f"在线用户: {list(server.clients.values())}")
    except KeyboardInterrupt:
        server.stop()


def run_client_gui(host: str = "127.0.0.1", port: int = 8888) -> None:
    """启动聊天客户端 GUI。

    Args:
        host: 服务器地址。
        port: 服务器端口。
    """
    import tkinter as tk
    from tkinter import ttk, scrolledtext, messagebox, simpledialog, filedialog
    import base64

    client = ChatClient()

    # ─── GUI 布局 ───────────────────────────────────────────
    root = tk.Tk()
    root.title("网络聊天室 - Network Chat")
    root.geometry("900x600")
    root.configure(bg="#1e1e2e")

    # 样式
    style = ttk.Style()
    style.theme_use("clam")

    # 顶部工具栏
    toolbar = tk.Frame(root, bg="#313244", height=40)
    toolbar.pack(fill="x")
    toolbar.pack_propagate(False)

    tk.Label(toolbar, text="昵称:", bg="#313244", fg="#cdd6f4",
             font=("微软雅黑", 10)).pack(side="left", padx=(10, 5))
    nickname_entry = tk.Entry(toolbar, bg="#45475a", fg="#cdd6f4",
                              insertbackground="#cdd6f4", font=("微软雅黑", 10), width=15)
    nickname_entry.pack(side="left", padx=5)

    tk.Label(toolbar, text="服务器:", bg="#313244", fg="#cdd6f4",
             font=("微软雅黑", 10)).pack(side="left", padx=(10, 5))
    host_entry = tk.Entry(toolbar, bg="#45475a", fg="#cdd6f4",
                          insertbackground="#cdd6f4", font=("微软雅黑", 10), width=15)
    host_entry.insert(0, host)
    host_entry.pack(side="left", padx=5)

    status_label = tk.Label(toolbar, text="未连接", bg="#313244", fg="#f38ba8",
                            font=("微软雅黑", 9))
    status_label.pack(side="right", padx=10)

    # 主内容区域
    main_frame = tk.Frame(root, bg="#1e1e2e")
    main_frame.pack(fill="both", expand=True)

    # 聊天显示区
    chat_frame = tk.Frame(main_frame, bg="#1e1e2e")
    chat_frame.pack(side="left", fill="both", expand=True)

    chat_display = scrolledtext.ScrolledText(
        chat_frame, bg="#11111b", fg="#cdd6f4",
        font=("微软雅黑", 10), wrap="word", state="disabled",
        insertbackground="#cdd6f4",
    )
    chat_display.pack(fill="both", expand=True, padx=5, pady=5)

    # 输入区域
    input_frame = tk.Frame(root, bg="#313244", height=80)
    input_frame.pack(fill="x")
    input_frame.pack_propagate(False)

    msg_entry = tk.Text(input_frame, bg="#45475a", fg="#cdd6f4",
                        font=("微软雅黑", 10), height=3, wrap="word",
                        insertbackground="#cdd6f4")
    msg_entry.pack(fill="both", expand=True, side="left", padx=(5, 2), pady=5)

    btn_frame = tk.Frame(input_frame, bg="#313244")
    btn_frame.pack(side="right", padx=5, pady=5)

    # 在线用户列表
    user_frame = tk.Frame(main_frame, bg="#313244", width=180)
    user_frame.pack(side="right", fill="y")
    user_frame.pack_propagate(False)

    tk.Label(user_frame, text="在线用户", bg="#313244", fg="#cdd6f4",
             font=("微软雅黑", 10, "bold")).pack(pady=5)

    user_listbox = tk.Listbox(user_frame, bg="#1e1e2e", fg="#cdd6f4",
                              font=("微软雅黑", 9), selectbackground="#89b4fa",
                              selectforeground="#1e1e2e")
    user_listbox.pack(fill="both", expand=True, padx=5, pady=5)

    # ─── 回调函数 ───────────────────────────────────────────

    def append_message(msg_type: str, sender: str, content: str) -> None:
        """向聊天显示区添加消息。"""
        chat_display.config(state="normal")
        timestamp = time.strftime("%H:%M:%S")

        if msg_type == "system":
            tag = "system"
            prefix = f"[{timestamp}] "
            text = f"{content}\n"
        elif msg_type == "private":
            tag = "private"
            prefix = f"[{timestamp}] "
            text = f"{sender} (私聊): {content}\n"
        else:
            tag = "chat"
            prefix = f"[{timestamp}] "
            text = f"{sender}: {content}\n"

        chat_display.insert("end", prefix, "time")
        chat_display.insert("end", text, tag)
        chat_display.see("end")
        chat_display.config(state="disabled")

        # 配置标签颜色
        chat_display.tag_config("time", foreground="#6c7086")
        chat_display.tag_config("system", foreground="#f9e2af")
        chat_display.tag_config("chat", foreground="#cdd6f4")
        chat_display.tag_config("private", foreground="#cba6f7")

    def on_message(msg: Message) -> None:
        """处理接收到的消息。"""
        root.after(0, lambda: append_message(
            msg.msg_type, msg.sender, msg.content
        ))

    def on_user_list(users: list[str]) -> None:
        """更新在线用户列表。"""
        root.after(0, lambda: _update_user_list(users))

    def _update_user_list(users: list[str]) -> None:
        user_listbox.delete(0, "end")
        for user in users:
            user_listbox.insert("end", user)

    def on_status(text: str) -> None:
        """更新状态显示。"""
        root.after(0, lambda: status_label.config(text=text))

    client.on_message = on_message
    client.on_user_list = on_user_list
    client.on_status = on_status

    # ─── 按钮事件 ───────────────────────────────────────────

    def connect_server() -> None:
        nickname = nickname_entry.get().strip()
        host = host_entry.get().strip()
        if not nickname:
            messagebox.showwarning("提示", "请输入昵称")
            return
        if client.connect(host, port, nickname):
            status_label.config(fg="#a6e3a1", text="已连接")

    def send_msg() -> None:
        content = msg_entry.get("1.0", "end-1c").strip()
        if not content:
            return
        if not client.connected:
            messagebox.showwarning("提示", "请先连接到服务器")
            return

        # 检查是否是私聊
        selection = user_listbox.curselection()
        receiver = ""
        if selection:
            receiver = user_listbox.get(selection[0])
            if receiver == client.nickname:
                receiver = ""

        client.send_message(content, receiver)
        append_message("chat" if not receiver else "private",
                       client.nickname, content)
        msg_entry.delete("1.0", "end")

    def send_file() -> None:
        if not client.connected:
            messagebox.showwarning("提示", "请先连接到服务器")
            return
        file_path = filedialog.askopenfilename()
        if file_path:
            client.send_file(file_path)

    def disconnect_server() -> None:
        client.disconnect()
        status_label.config(fg="#f38ba8", text="未连接")
        user_listbox.delete(0, "end")

    def on_closing() -> None:
        client.disconnect()
        root.destroy()

    # 连接/断开按钮
    tk.Button(btn_frame, text="连接", command=connect_server,
              bg="#a6e3a1", fg="#1e1e2e", font=("微软雅黑", 9),
              bd=0, cursor="hand2", width=6).pack(side="top", pady=2)
    tk.Button(btn_frame, text="断开", command=disconnect_server,
              bg="#f38ba8", fg="#1e1e2e", font=("微软雅黑", 9),
              bd=0, cursor="hand2", width=6).pack(side="top", pady=2)
    tk.Button(btn_frame, text="发送", command=send_msg,
              bg="#89b4fa", fg="#1e1e2e", font=("微软雅黑", 9, "bold"),
              bd=0, cursor="hand2", width=6).pack(side="top", pady=2)
    tk.Button(btn_frame, text="文件", command=send_file,
              bg="#f5c2e7", fg="#1e1e2e", font=("微软雅黑", 9),
              bd=0, cursor="hand2", width=6).pack(side="top", pady=2)

    # 键盘绑定
    msg_entry.bind("<Control-Return>", lambda e: send_msg())

    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()


def main() -> None:
    """程序入口。"""
    import argparse

    parser = argparse.ArgumentParser(description="网络聊天应用程序")
    parser.add_argument("mode", choices=["server", "client"],
                        default="client", nargs="?", help="运行模式")
    parser.add_argument("--host", default="127.0.0.1", help="服务器地址")
    parser.add_argument("--port", type=int, default=8888, help="端口号")

    args = parser.parse_args()

    if args.mode == "server":
        print("启动聊天服务器...")
        run_server(args.host, args.port)
    else:
        print("启动聊天客户端...")
        run_client_gui(args.host, args.port)


if __name__ == "__main__":
    main()