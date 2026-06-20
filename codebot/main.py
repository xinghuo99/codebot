"""
CodeBot CLI - 双角色AI Agent命令行入口。

用法:
    codebot python generate "创建一个Flask REST API"     # Python代码生成
    codebot python debug app.py                          # 调试程序
    codebot python test app.py                           # 生成测试
    codebot python optimize app.py                       # 优化代码
    codebot python package app.py                        # 打包exe
    codebot python pipeline "创建一个数据分析工具"       # 完整流水线

    codebot skill design "创建一个代码审查skill"         # Skill设计
    codebot skill implement my_skill.yaml                # Skill实现
    codebot skill test my_skill.yaml skill_my_skill.py   # Skill测试
    codebot skill evolve spec.yaml code.py "反馈信息"    # Skill进化
    codebot skill pipeline "创建一个测试生成skill"       # 完整流水线
    codebot skill list                                   # 列出所有Skills

    codebot run "直接对话"                               # 自由对话模式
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
from codebot.utils.logger import setup_logger, get_console
from codebot.utils.helpers import ensure_dir

console = get_console()


def _get_config() -> AppConfig:
    """Get application configuration from environment."""
    config = AppConfig.from_env()
    config.ensure_dirs()

    # Setup logging with daily log file
    setup_logger(
        level=logging.DEBUG if config.agent.verbose else logging.INFO,
        log_dir=config.agent.log_dir,
    )

    return config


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
    expert = PythonExpert(config)
    result = expert.generate_code(description)
    if result["success"]:
        console.print(f"\n[green]✓ 已生成 {len(result.get('files', []))} 个文件[/green]")
        for f in result.get("files", []):
            console.print(f"  • {f}")
    else:
        console.print(f"\n[red]✗ 生成失败[/red]")
        sys.exit(1)


@python.command("debug")
@click.argument("source", type=str)
@click.option("--error", "-e", type=str, default="", help="错误信息")
@click.pass_context
def python_debug(ctx, source: str, error: str):
    """调试Python程序，分析并修复错误。"""
    config = ctx.obj["config"]
    expert = PythonExpert(config)
    result = expert.debug_code(source, error)
    if not result["success"]:
        console.print(f"\n[red]✗ 调试失败[/red]")
        sys.exit(1)


@python.command("test")
@click.argument("source", type=str)
@click.option("--requirements", "-r", type=str, default="全面的单元测试和集成测试", help="测试要求")
@click.pass_context
def python_test(ctx, source: str, requirements: str):
    """为Python程序生成自动化测试用例。"""
    config = ctx.obj["config"]
    expert = PythonExpert(config)
    result = expert.generate_tests(source, requirements)
    if result["success"]:
        console.print(f"\n[green]✓ 已生成 {len(result.get('test_files', []))} 个测试文件[/green]")
        for f in result.get("test_files", []):
            console.print(f"  • {f}")
    else:
        console.print(f"\n[red]✗ 测试生成失败[/red]")
        sys.exit(1)


@python.command("optimize")
@click.argument("source", type=str)
@click.option("--target", "-t", type=str, default="性能优化", help="优化目标")
@click.pass_context
def python_optimize(ctx, source: str, target: str):
    """优化Python代码的性能和结构。"""
    config = ctx.obj["config"]
    expert = PythonExpert(config)
    result = expert.optimize_code(source, target)
    if not result["success"]:
        console.print(f"\n[red]✗ 优化失败[/red]")
        sys.exit(1)


@python.command("package")
@click.argument("source", type=str)
@click.option("--requirements", "-r", type=str, default="单文件exe", help="打包要求")
@click.pass_context
def python_package(ctx, source: str, requirements: str):
    """将Python程序打包成可执行文件。"""
    config = ctx.obj["config"]
    expert = PythonExpert(config)
    result = expert.package_code(source, requirements)
    if result["success"]:
        console.print(f"\n[green]✓ 打包完成[/green]")
        for f in result.get("exe_files", []):
            console.print(f"  • {f}")
    else:
        console.print(f"\n[red]✗ 打包失败[/red]")
        sys.exit(1)


@python.command("setup")
@click.argument("requirements", type=str, default="Python开发环境")
@click.pass_context
def python_setup(ctx, requirements: str):
    """设置Python开发环境。"""
    config = ctx.obj["config"]
    expert = PythonExpert(config)
    result = expert.setup_environment(requirements)
    if not result["success"]:
        console.print(f"\n[red]✗ 环境配置失败[/red]")
        sys.exit(1)


@python.command("pipeline")
@click.argument("description", type=str)
@click.pass_context
def python_pipeline(ctx, description: str):
    """运行完整开发流水线：生成→调试→测试→优化→打包。"""
    config = ctx.obj["config"]
    expert = PythonExpert(config)
    result = expert.run_full_pipeline(description)
    if result["success"]:
        console.print(f"\n[green]✓ 流水线完成[/green]")
        console.print(f"  主文件: {result.get('main_file', 'N/A')}")
        console.print(f"  生成文件: {len(result.get('files', []))} 个")
    else:
        console.print(f"\n[red]✗ 流水线失败: {result.get('error', '')}[/red]")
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
    expert = SkillsExpert(config)
    result = expert.design_skill(description)
    if result["success"]:
        console.print(f"\n[green]✓ Skill规范已设计[/green]")
        for f in result.get("spec_files", []):
            console.print(f"  • {f}")
    else:
        console.print(f"\n[red]✗ 设计失败[/red]")
        sys.exit(1)


@skill.command("implement")
@click.argument("spec_path", type=str)
@click.pass_context
def skill_implement(ctx, spec_path: str):
    """根据Skill规范实现完整代码。"""
    config = ctx.obj["config"]
    expert = SkillsExpert(config)
    result = expert.implement_skill(spec_path)
    if result["success"]:
        console.print(f"\n[green]✓ Skill已实现[/green]")
        for f in result.get("code_files", []):
            console.print(f"  • {f}")
    else:
        console.print(f"\n[red]✗ 实现失败[/red]")
        sys.exit(1)


@skill.command("test")
@click.argument("spec_path", type=str)
@click.argument("code_path", type=str)
@click.pass_context
def skill_test(ctx, spec_path: str, code_path: str):
    """为Skill生成并运行测试。"""
    config = ctx.obj["config"]
    expert = SkillsExpert(config)
    result = expert.test_skill(spec_path, code_path)
    if result["success"]:
        console.print(f"\n[green]✓ Skill测试完成[/green]")
        for f in result.get("test_files", []):
            console.print(f"  • {f}")
    else:
        console.print(f"\n[red]✗ 测试失败[/red]")
        sys.exit(1)


@skill.command("evolve")
@click.argument("spec_path", type=str)
@click.argument("code_path", type=str)
@click.argument("feedback", type=str)
@click.pass_context
def skill_evolve(ctx, spec_path: str, code_path: str, feedback: str):
    """根据反馈进化Skill。"""
    config = ctx.obj["config"]
    expert = SkillsExpert(config)
    result = expert.evolve_skill(spec_path, code_path, feedback)
    if not result["success"]:
        console.print(f"\n[red]✗ 进化失败[/red]")
        sys.exit(1)


@skill.command("debug")
@click.argument("code_path", type=str)
@click.option("--error", "-e", type=str, default="", help="错误信息")
@click.pass_context
def skill_debug(ctx, code_path: str, error: str):
    """调试Skill并修复问题。"""
    config = ctx.obj["config"]
    expert = SkillsExpert(config)
    result = expert.debug_skill(code_path, error)
    if not result["success"]:
        console.print(f"\n[red]✗ 调试失败[/red]")
        sys.exit(1)


@skill.command("pipeline")
@click.argument("description", type=str)
@click.pass_context
def skill_pipeline(ctx, description: str):
    """运行完整Skill开发流水线：设计→实现→测试。"""
    config = ctx.obj["config"]
    expert = SkillsExpert(config)
    result = expert.run_full_skill_pipeline(description)
    if result["success"]:
        console.print(f"\n[green]✓ Skill流水线完成[/green]")
        console.print(f"  规范文件: {result.get('spec_file', 'N/A')}")
        console.print(f"  代码文件: {result.get('code_file', 'N/A')}")
    else:
        console.print(f"\n[red]✗ 流水线失败: {result.get('error', '')}[/red]")
        sys.exit(1)


@skill.command("list")
@click.pass_context
def skill_list(ctx):
    """列出所有已创建的Skills。"""
    config = ctx.obj["config"]
    expert = SkillsExpert(config)
    skills = expert.list_skills()
    if not skills:
        console.print("[dim]暂无Skill[/dim]")
        return
    console.print(f"\n[bold]Skills ({len(skills)}):[/bold]")
    for s in skills:
        console.print(f"  • [cyan]{s['name']}[/cyan] v{s['version']} - {s['description']}")


# ═══════════════════════════════════════════════════════════════
# General Commands
# ═══════════════════════════════════════════════════════════════


@cli.command("run")
@click.argument("prompt", type=str)
@click.option("--stream", "-s", is_flag=True, help="流式输出")
@click.pass_context
def run(ctx, prompt: str, stream: bool):
    """直接与Agent对话。"""
    config = ctx.obj["config"]
    agent = Agent(config)
    result = agent.run(prompt, stream=stream)
    if not result["success"]:
        console.print(f"\n[red]✗ 执行失败[/red]")
        sys.exit(1)


@cli.command("info")
@click.pass_context
def info(ctx):
    """显示系统信息。"""
    config = ctx.obj["config"]
    console.print(f"[bold]CodeBot v{__version__}[/bold]")
    console.print(f"  LLM Provider: {config.llm.provider}")
    console.print(f"  Model: {config.llm.model}")
    console.print(f"  API Base: {config.llm.api_base}")
    console.print(f"  Base Dir: {config.agent.base_dir}")
    console.print(f"  Code Dir: {config.agent.code_dir}")
    console.print(f"  Workspace: {config.agent.workspace_dir}")
    console.print(f"  Skills Dir: {config.agent.skills_dir}")
    console.print(f"  Output Dir: {config.agent.output_dir}")
    console.print(f"  Log Dir: {config.agent.log_dir}")
    console.print(f"  Max Iterations: {config.agent.max_iterations}")
    console.print(f"  Auto Approve: {config.agent.auto_approve}")


def main():
    """Entry point for the CLI."""
    cli(standalone_mode=False)


if __name__ == "__main__":
    cli()