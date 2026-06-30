"""
CodeBot CLI - 双角色AI Agent命令行入口。

主模式：交互式聊天，用户输入自然语言，Agent自动理解并执行。
用法:
    codebot chat          # 进入交互式聊天模式（默认）
    codebot               # 直接启动聊天模式

    codebot python generate "创建一个Flask REST API"     # Python代码生成
    ...
"""

import logging
import sys
from pathlib import Path

import click

from codebot import __version__
from codebot.core.config import AppConfig
from codebot.core.agent import Agent
from codebot.expert.python_expert import PythonExpert
from codebot.expert.skills_expert import SkillsExpert
from codebot.utils.logger import setup_logger
from codebot.utils.output import output
from codebot.utils.helpers import ensure_dir


def _get_config() -> AppConfig:
    """Get application configuration with parameters, falling back to defaults and env."""
    config = AppConfig.from_params_or_env()
    config.ensure_dirs()

    # Setup logging with daily log file
    setup_logger(
        level=logging.DEBUG if config.agent.verbose else logging.INFO,
        log_dir=config.agent.log_dir,
    )

    return config


def _validate_config(config: AppConfig) -> bool:
    """Validate configuration and show helpful error messages."""
    if not config.llm.api_key:
        output.error("未配置 API Key！")
        output.info("请创建 .env 文件并设置 CODEBOT_API_KEY，详见 example.txt")
        return False
    return True


@click.group()
@click.version_option(version=__version__)
@click.option("--verbose", "-v", is_flag=True, help="详细输出")
@click.option("--workspace", "-w", type=str, help="工作目录")
@click.pass_context
def cli(ctx, verbose: bool, workspace: str | None):
    """CodeBot - AI Agent for Python Software Engineering and Skills Generation."""
    ctx.ensure_object(dict)
    config = _get_config()
    if verbose:
        config.agent.verbose = True
    if workspace:
        config.agent.workspace_dir = Path(workspace)
        config.agent.workspace_dir.mkdir(parents=True, exist_ok=True)
    ctx.obj["config"] = config


# ═══════════════════════════════════════════════════════════════
# Python Expert Commands
# ═══════════════════════════════════════════════════════════════


@cli.group()
def python():
    """Python专家命令 - 代码生成、调试、测试、优化、打包。"""
    pass


@python.command("generate")
@click.argument("description", type=str)
@click.pass_context
def python_generate(ctx, description: str):
    """根据自然语言描述生成Python程序。"""
    config = ctx.obj["config"]
    if not _validate_config(config):
        sys.exit(1)
    expert = PythonExpert(config)
    result = expert.generate_code(description)
    if result["success"]:
        output.print(f"\n[green]✓ 已生成 {len(result.get('files', []))} 个文件[/green]")
        for f in result.get("files", []):
            output.print(f"  • {f}")
    else:
        output.print(f"\n[red]✗ 生成失败[/red]")
        sys.exit(1)


@python.command("debug")
@click.argument("source", type=str)
@click.option("--error", "-e", type=str, default="", help="错误信息")
@click.pass_context
def python_debug(ctx, source: str, error: str):
    """调试Python程序，分析并修复错误。"""
    config = ctx.obj["config"]
    if not _validate_config(config):
        sys.exit(1)
    expert = PythonExpert(config)
    result = expert.debug_code(source, error)
    if not result["success"]:
        output.print(f"\n[red]✗ 调试失败[/red]")
        sys.exit(1)


@python.command("test")
@click.argument("source", type=str)
@click.option("--requirements", "-r", type=str, default="全面的单元测试和集成测试", help="测试要求")
@click.pass_context
def python_test(ctx, source: str, requirements: str):
    """为Python程序生成自动化测试用例。"""
    config = ctx.obj["config"]
    if not _validate_config(config):
        sys.exit(1)
    expert = PythonExpert(config)
    result = expert.generate_tests(source, requirements)
    if result["success"]:
        output.print(f"\n[green]✓ 已生成 {len(result.get('test_files', []))} 个测试文件[/green]")
        for f in result.get("test_files", []):
            output.print(f"  • {f}")
    else:
        output.print(f"\n[red]✗ 测试生成失败[/red]")
        sys.exit(1)


@python.command("optimize")
@click.argument("source", type=str)
@click.option("--target", "-t", type=str, default="性能优化", help="优化目标")
@click.pass_context
def python_optimize(ctx, source: str, target: str):
    """优化Python代码的性能和结构。"""
    config = ctx.obj["config"]
    if not _validate_config(config):
        sys.exit(1)
    expert = PythonExpert(config)
    result = expert.optimize_code(source, target)
    if not result["success"]:
        output.print(f"\n[red]✗ 优化失败[/red]")
        sys.exit(1)


@python.command("package")
@click.argument("source", type=str)
@click.option("--requirements", "-r", type=str, default="单文件exe", help="打包要求")
@click.pass_context
def python_package(ctx, source: str, requirements: str):
    """将Python程序打包成可执行文件。"""
    config = ctx.obj["config"]
    if not _validate_config(config):
        sys.exit(1)
    expert = PythonExpert(config)
    result = expert.package_code(source, requirements)
    if result["success"]:
        output.print(f"\n[green]✓ 打包完成[/green]")
        for f in result.get("exe_files", []):
            output.print(f"  • {f}")
    else:
        output.print(f"\n[red]✗ 打包失败[/red]")
        sys.exit(1)


@python.command("setup")
@click.argument("requirements", type=str, default="Python开发环境")
@click.pass_context
def python_setup(ctx, requirements: str):
    """设置Python开发环境。"""
    config = ctx.obj["config"]
    if not _validate_config(config):
        sys.exit(1)
    expert = PythonExpert(config)
    result = expert.setup_environment(requirements)
    if not result["success"]:
        output.print(f"\n[red]✗ 环境配置失败[/red]")
        sys.exit(1)


@python.command("pipeline")
@click.argument("description", type=str)
@click.pass_context
def python_pipeline(ctx, description: str):
    """运行完整开发流水线：生成→调试→测试→优化→打包。"""
    config = ctx.obj["config"]
    if not _validate_config(config):
        sys.exit(1)
    expert = PythonExpert(config)
    result = expert.run_full_pipeline(description)
    if result["success"]:
        output.print(f"\n[green]✓ 流水线完成[/green]")
        output.print(f"  主文件: {result.get('main_file', 'N/A')}")
        output.print(f"  生成文件: {len(result.get('files', []))} 个")
    else:
        output.print(f"\n[red]✗ 流水线失败: {result.get('error', '')}[/red]")
        sys.exit(1)


# ═══════════════════════════════════════════════════════════════
# Skills Expert Commands
# ═══════════════════════════════════════════════════════════════


@cli.group()
def skill():
    """Skills专家命令 - Skill设计、实现、测试、进化。"""
    pass


@skill.command("design")
@click.argument("description", type=str)
@click.pass_context
def skill_design(ctx, description: str):
    """根据自然语言描述设计Skill规范。"""
    config = ctx.obj["config"]
    if not _validate_config(config):
        sys.exit(1)
    expert = SkillsExpert(config)
    result = expert.design_skill(description)
    if result["success"]:
        output.print(f"\n[green]✓ Skill规范已设计[/green]")
        for f in result.get("spec_files", []):
            output.print(f"  • {f}")
    else:
        output.print(f"\n[red]✗ 设计失败[/red]")
        sys.exit(1)


@skill.command("implement")
@click.argument("spec_path", type=str)
@click.pass_context
def skill_implement(ctx, spec_path: str):
    """根据Skill规范实现完整代码。"""
    config = ctx.obj["config"]
    if not _validate_config(config):
        sys.exit(1)
    expert = SkillsExpert(config)
    result = expert.implement_skill(spec_path)
    if result["success"]:
        output.print(f"\n[green]✓ Skill已实现[/green]")
        for f in result.get("code_files", []):
            output.print(f"  • {f}")
    else:
        output.print(f"\n[red]✗ 实现失败[/red]")
        sys.exit(1)


@skill.command("test")
@click.argument("spec_path", type=str)
@click.argument("code_path", type=str)
@click.pass_context
def skill_test(ctx, spec_path: str, code_path: str):
    """为Skill生成并运行测试。"""
    config = ctx.obj["config"]
    if not _validate_config(config):
        sys.exit(1)
    expert = SkillsExpert(config)
    result = expert.test_skill(spec_path, code_path)
    if result["success"]:
        output.print(f"\n[green]✓ Skill测试完成[/green]")
        for f in result.get("test_files", []):
            output.print(f"  • {f}")
    else:
        output.print(f"\n[red]✗ 测试失败[/red]")
        sys.exit(1)


@skill.command("evolve")
@click.argument("spec_path", type=str)
@click.argument("code_path", type=str)
@click.argument("feedback", type=str)
@click.pass_context
def skill_evolve(ctx, spec_path: str, code_path: str, feedback: str):
    """根据反馈进化Skill。"""
    config = ctx.obj["config"]
    if not _validate_config(config):
        sys.exit(1)
    expert = SkillsExpert(config)
    result = expert.evolve_skill(spec_path, code_path, feedback)
    if not result["success"]:
        output.print(f"\n[red]✗ 进化失败[/red]")
        sys.exit(1)


@skill.command("debug")
@click.argument("code_path", type=str)
@click.option("--error", "-e", type=str, default="", help="错误信息")
@click.pass_context
def skill_debug(ctx, code_path: str, error: str):
    """调试Skill并修复问题。"""
    config = ctx.obj["config"]
    if not _validate_config(config):
        sys.exit(1)
    expert = SkillsExpert(config)
    result = expert.debug_skill(code_path, error)
    if not result["success"]:
        output.print(f"\n[red]✗ 调试失败[/red]")
        sys.exit(1)


@skill.command("pipeline")
@click.argument("description", type=str)
@click.pass_context
def skill_pipeline(ctx, description: str):
    """运行完整Skill开发流水线：设计→实现→测试。"""
    config = ctx.obj["config"]
    if not _validate_config(config):
        sys.exit(1)
    expert = SkillsExpert(config)
    result = expert.run_full_skill_pipeline(description)
    if result["success"]:
        output.print(f"\n[green]✓ Skill流水线完成[/green]")
        output.print(f"  规范文件: {result.get('spec_file', 'N/A')}")
        output.print(f"  代码文件: {result.get('code_file', 'N/A')}")
    else:
        output.print(f"\n[red]✗ 流水线失败: {result.get('error', '')}[/red]")
        sys.exit(1)


@skill.command("list")
@click.pass_context
def skill_list(ctx):
    """列出所有已创建的Skills。"""
    config = ctx.obj["config"]
    expert = SkillsExpert(config)
    skills = expert.list_skills()
    if not skills:
        output.print("[dim]暂无Skill[/dim]")
        return
    output.print(f"\n[bold]Skills ({len(skills)}):[/bold]")
    for s in skills:
        output.print(f"  • [cyan]{s['name']}[/cyan] v{s['version']} - {s['description']}")


# ═══════════════════════════════════════════════════════════════
# Chat Mode - 交互式聊天（默认模式）
# ═══════════════════════════════════════════════════════════════

CHAT_HELP = """
[bold]可用命令:[/bold]
  [cyan]/help[/cyan]    - 显示此帮助信息
  [cyan]/clear[/cyan]   - 清空对话上下文，开始新对话
  [cyan]/info[/cyan]    - 显示系统信息
  [cyan]/exit[/cyan]    - 退出聊天模式
  [cyan]/quit[/cyan]    - 同上
  [cyan]/q[/cyan]       - 同上

[bold]提示:[/bold]
  直接输入自然语言描述需求，Agent 会自动理解并执行。
  例如：
  - "帮我写一个俄罗斯方块游戏"
  - "创建一个word文档批量添加页眉的skill"
  - "调试 xiaohua/codebot/codes/xxx/code/main.py"
  - "优化代码性能"
"""


@cli.command("chat")
@click.option("--stream", "-s", is_flag=True, default=True, help="流式输出（默认开启）")
@click.pass_context
def chat(ctx, stream: bool):
    """进入交互式聊天模式 - 用户输入自然语言，Agent自动理解并执行。"""
    config = ctx.obj["config"]
    if not _validate_config(config):
        sys.exit(1)

    agent = Agent(config)

    output.print()
    output.print("=" * 60)
    output.print("[bold cyan]  CodeBot AI Agent - 交互式聊天模式[/bold cyan]")
    output.print("=" * 60)
    output.print()
    output.print("[dim]我是Python软件架构专家和AI Skills专家。[/dim]")
    output.print("[dim]直接用自然语言告诉我你的需求，我来帮你完成。[/dim]")
    output.print("[dim]输入 /help 查看更多命令。[/dim]")
    output.print()

    turn = 0

    while True:
        try:
            # Get user input
            user_input = click.prompt(
                click.style("\n[bold green]你[/bold green]", fg="green"),
                prompt_suffix=" > ",
            ).strip()

            if not user_input:
                continue

            # Handle commands
            if user_input.lower() in ("/exit", "/quit", "/q"):
                output.print("\n[dim]再见！[/dim]\n")
                break

            if user_input.lower() == "/help":
                output.print(CHAT_HELP)
                continue

            if user_input.lower() == "/clear":
                agent.reset()
                turn = 0
                output.print("[dim]对话上下文已清空，开始新对话。[/dim]")
                continue

            if user_input.lower() == "/info":
                ctx.invoke(info)
                continue

            turn += 1
            output.info(f"[轮次 {turn}] 用户输入: {user_input}")

            # Run agent with streaming
            result = agent.chat(user_input)

            if result["success"]:
                usage = result.get("usage", {})
                output.info(
                    f"[轮次 {turn}] 完成 - "
                    f"steps: {result.get('steps', 0)}, "
                    f"tokens: {usage.get('total_tokens', 'N/A')}"
                )
            else:
                output.error(f"[轮次 {turn}] 失败: {result.get('output', '')}")

        except KeyboardInterrupt:
            output.print("\n\n[dim]再见！[/dim]\n")
            break
        except EOFError:
            output.print("\n[dim]再见！[/dim]\n")
            break


@cli.command("run")
@click.argument("prompt", type=str)
@click.option("--stream", "-s", is_flag=True, help="流式输出")
@click.pass_context
def run(ctx, prompt: str, stream: bool):
    """单次对话模式 - 执行一次请求后退出。"""
    config = ctx.obj["config"]
    if not _validate_config(config):
        sys.exit(1)
    agent = Agent(config)
    result = agent.chat(prompt)
    if not result["success"]:
        output.print(f"\n[red]✗ 执行失败[/red]")
        sys.exit(1)


@cli.command("info")
@click.pass_context
def info(ctx):
    """显示系统信息。"""
    config = ctx.obj["config"]
    output.print(f"[bold]CodeBot v{__version__}[/bold]")
    output.print(f"  LLM Provider: {config.llm.provider}")
    output.print(f"  Model: {config.llm.model}")
    output.print(f"  API Base: {config.llm.api_base}")
    output.print(f"  Base Dir: {config.agent.base_dir}")
    output.print(f"  Code Dir: {config.agent.code_dir}")
    output.print(f"  Workspace: {config.agent.workspace_dir}")
    output.print(f"  Skills Dir: {config.agent.skills_dir}")
    output.print(f"  Output Dir: {config.agent.output_dir}")
    output.print(f"  Log Dir: {config.agent.log_dir}")
    output.print(f"  Max Iterations: {config.agent.max_iterations}")
    output.print(f"  Auto Approve: {config.agent.auto_approve}")


def main():
    """Entry point for the CLI. 默认进入交互式聊天模式。"""
    if len(sys.argv) == 1:
        # No arguments: default to chat mode
        sys.argv.append("chat")
    cli(standalone_mode=False)


if __name__ == "__main__":
    main()