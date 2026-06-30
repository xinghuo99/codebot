"""
Python Expert Module - 顶级Python软件架构专家。

Provides capabilities for:
- Code generation from natural language
- Automated packaging (PyInstaller, Nuitka)
- Automated debugging and error analysis
- Code optimization (performance, memory, structure)
- Automated testing (unit, integration, e2e)
- Environment setup and management
"""

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from codebot.core.agent import Agent
from codebot.core.config import AppConfig
from codebot.utils.output import output
from codebot.utils.helpers import extract_code_blocks, generate_id, generate_project_name, timestamp


class PythonExpert:
    """
    Python软件架构专家 - 处理Python代码生成、打包、调试、优化、测试的完整生命周期。

    这是一个高层次的封装，使用Agent核心来执行具体的任务。
    """

    PROMPT_CODE_GENERATE = """请根据以下需求生成高质量的Python程序：

需求描述：
{description}

要求：
1. 代码必须符合PEP 8规范，包含完整的类型注解和文档字符串
2. 使用面向对象设计，遵循SOLID原则
3. 包含完整的错误处理和日志记录
4. 使用标准库优先，必要时才引入第三方依赖
5. 代码结构清晰，模块化设计
6. 直接生成到workspace目录中，文件名合理命名

请先使用file_ops工具创建文件，然后使用cmd_exec工具运行验证。"""

    PROMPT_CODE_DEBUG = """请分析以下错误信息并修复代码：

错误信息：
{error_info}

源文件路径：{source_path}

要求：
1. 先读取源文件分析问题
2. 定位错误根因
3. 修复代码
4. 运行验证修复效果
5. 如果修复后仍有问题，继续迭代修复"""

    PROMPT_CODE_OPTIMIZE = """请优化以下代码的性能和结构：

源文件路径：{source_path}
优化目标：{optimization_target}

要求：
1. 先读取并分析代码
2. 识别性能瓶颈和结构问题
3. 进行针对性优化
4. 对比优化前后效果
5. 确保优化后功能不变"""

    PROMPT_CODE_TEST = """请为以下代码生成全面的自动化测试：

源文件路径：{source_path}
测试要求：{test_requirements}

要求：
1. 使用pytest框架
2. 覆盖所有公共接口
3. 包含正常场景、边界场景、异常场景
4. 使用fixture管理测试数据
5. 测试文件命名：test_{module_name}.py
6. 运行测试并确保全部通过"""

    PROMPT_CODE_PACKAGE = """请将以下Python程序打包成可执行文件：

源文件路径：{source_path}
打包要求：{package_requirements}

要求：
1. 使用pkg_mgr工具的build_exe操作
2. 确保所有依赖正确包含
3. 验证打包后的exe可以正常运行
4. 输出打包结果和文件位置"""

    PROMPT_ENV_SETUP = """请设置Python开发环境：

环境要求：{env_requirements}

要求：
1. 检查当前Python版本和pip状态
2. 创建虚拟环境（如需要）
3. 安装必要的依赖包
4. 验证环境配置正确"""

    def __init__(self, config: AppConfig):
        self.config = config
        self.agent = Agent(config)
        self.workspace = config.agent.workspace_dir
        self.code_dir = config.agent.code_dir
        self.workspace.mkdir(parents=True, exist_ok=True)
        self.code_dir.mkdir(parents=True, exist_ok=True)
        # Current project directory (set when generating code)
        self._current_project: Path | None = None
        self._project_code_dir: Path | None = None
        self._project_bin_dir: Path | None = None

    def ensure_environment(self) -> dict[str, Any]:
        """自动检测并安装Python开发、编译、调试、打包环境。

        检测项：
        - Python版本
        - pip可用性
        - PyInstaller（打包工具）
        - pytest（测试框架）
        - 常用开发工具（flake8, black, mypy等）

        如果缺失则自动安装。
        """
        output.print(f"\n[bold cyan]═══ 环境检测 ═══[/bold cyan]")
        env_info = {
            "python_version": sys.version,
            "python_executable": sys.executable,
            "checked": [],
            "installed": [],
            "missing": [],
            "failed": [],
        }

        # 1. Check Python version
        py_version = sys.version_info
        output.print(f"[dim]Python版本: {py_version.major}.{py_version.minor}.{py_version.micro}[/dim]")
        if py_version < (3, 9):
            output.print("[red]⚠ Python版本过低，建议升级到3.9+[/red]")

        # 2. Check pip
        pip_ok = self._check_package("pip")
        env_info["checked"].append("pip")

        # 3. Check essential build tools
        required_tools = {
            "pyinstaller": "PyInstaller",      # 打包工具
            "pytest": "pytest",                 # 测试框架
            "setuptools": "setuptools",         # 打包基础
            "wheel": "wheel",                   # wheel格式支持
        }

        # 4. Check optional dev tools
        optional_tools = {
            "flake8": "flake8",                 # 代码风格检查
            "black": "black",                   # 代码格式化
            "mypy": "mypy",                     # 类型检查
            "pipreqs": "pipreqs",               # 依赖分析
        }

        for import_name, pkg_name in {**required_tools, **optional_tools}.items():
            env_info["checked"].append(pkg_name)
            if self._check_package(import_name):
                output.print(f"  [green]✓[/green] {pkg_name}")
            else:
                env_info["missing"].append(pkg_name)
                output.print(f"  [yellow]✗[/yellow] {pkg_name} - 缺失，尝试安装...")
                if self._install_package(pkg_name):
                    env_info["installed"].append(pkg_name)
                    output.print(f"    [green]→ 安装成功[/green]")
                else:
                    env_info["failed"].append(pkg_name)
                    output.print(f"    [red]→ 安装失败[/red]")

        # 5. Check C compiler availability (needed for some packages)
        self._check_c_compiler(env_info)

        # Summary
        output.print(f"\n[bold]环境检测结果:[/bold]")
        output.print(f"  已检测: {len(env_info['checked'])}项")
        output.print(f"  已安装: {len(env_info['installed'])}项")
        output.print(f"  安装失败: {len(env_info['failed'])}项")

        if env_info["failed"]:
            output.print(f"[yellow]⚠ 部分工具安装失败，可能需要手动安装: {env_info['failed']}[/yellow]")
        else:
            output.print("[green]✓ 所有开发环境就绪[/green]")

        return env_info

    def _check_package(self, import_name: str) -> bool:
        """检查Python包是否已安装。"""
        try:
            __import__(import_name)
            return True
        except ImportError:
            pass
        # Also try pip list
        try:
            result = subprocess.run(
                [sys.executable, "-m", "pip", "show", import_name],
                capture_output=True, text=True, timeout=30,
            )
            return result.returncode == 0
        except Exception:
            return False

    def _install_package(self, package_name: str) -> bool:
        """安装Python包。"""
        try:
            result = subprocess.run(
                [sys.executable, "-m", "pip", "install", package_name],
                capture_output=True, text=True, timeout=120,
            )
            return result.returncode == 0
        except Exception:
            return False

    def _check_c_compiler(self, env_info: dict) -> None:
        """检查C编译器是否可用（某些包需要）。"""
        import platform
        if platform.system() == "Windows":
            # Check for Visual Studio Build Tools or MinGW
            try:
                result = subprocess.run(
                    ["where", "cl.exe"], capture_output=True, text=True, timeout=10,
                )
                if result.returncode == 0:
                    output.print("  [green]✓[/green] MSVC编译器")
                    env_info["checked"].append("MSVC")
                else:
                    result2 = subprocess.run(
                        ["where", "gcc"], capture_output=True, text=True, timeout=10,
                    )
                    if result2.returncode == 0:
                        output.print("  [green]✓[/green] GCC编译器")
                        env_info["checked"].append("GCC")
                    else:
                        output.print("  [yellow]![/yellow] 未检测到C编译器，某些包可能无法编译")
            except Exception:
                pass
        else:
            try:
                result = subprocess.run(
                    ["which", "gcc"], capture_output=True, text=True, timeout=10,
                )
                if result.returncode == 0:
                    output.print("  [green]✓[/green] GCC编译器")
                    env_info["checked"].append("GCC")
            except Exception:
                pass

    def _create_project_dir(self, description: str) -> tuple[Path, Path, Path]:
        """Create a project directory under xiaohua/codebot/codes/<project_name>/.

        Returns (project_dir, code_dir, bin_dir).
        """
        project_name = generate_project_name(description)
        project_dir = self.code_dir / project_name
        code_dir = project_dir / "code"
        bin_dir = project_dir / "bin"
        code_dir.mkdir(parents=True, exist_ok=True)
        bin_dir.mkdir(parents=True, exist_ok=True)
        output.info(f"Created project directory: {project_dir}")
        return project_dir, code_dir, bin_dir

    def generate_code(self, description: str) -> dict[str, Any]:
        """根据自然语言描述生成Python程序。"""
        output.print(f"\n[bold cyan]═══ Python代码生成 ═══[/bold cyan]")
        output.print(f"[dim]需求: {description[:200]}...[/dim]\n")

        # Create project directory structure
        project_dir, code_dir, bin_dir = self._create_project_dir(description)
        self._current_project = project_dir
        self._project_code_dir = code_dir
        self._project_bin_dir = bin_dir
        output.print(f"[dim]项目目录: {project_dir}[/dim]")

        prompt = self.PROMPT_CODE_GENERATE.format(description=description)
        self.agent.add_context(
            "当前工作目录: " + str(code_dir) + "\n"
            "请直接在code目录中创建文件，不要创建子目录（除非必要）。\n"
            "生成的可执行文件将存放到: " + str(bin_dir)
        )
        # Point the agent's tools to the project code directory
        self.agent.tools.set_workspace(code_dir)
        try:
            result = self.agent.run(prompt)
        finally:
            # Restore workspace
            self.agent.tools.set_workspace(self.workspace)

        # Find generated files
        generated_files = self._find_generated_files()

        # Auto-build exe
        exe_result = {}
        main_file = self._find_main_file(generated_files)
        if main_file:
            main_file_path = self._project_code_dir / Path(main_file).name
            if main_file_path.exists():
                # Install dependencies first
                req_file = self._project_code_dir / "requirements.txt"
                if req_file.exists():
                    output.print(f"[dim]安装依赖...[/dim]")
                    try:
                        subprocess.run(
                            [sys.executable, "-m", "pip", "install", "-r", str(req_file)],
                            capture_output=True, text=True, timeout=120,
                        )
                    except Exception as e:
                        output.print(f"[yellow]依赖安装失败: {e}[/yellow]")
                exe_result = self._build_exe_direct(main_file_path, bin_dir)

        return {
            "success": result["success"],
            "output": result["output"],
            "files": generated_files,
            "project_dir": str(project_dir),
            "exe": exe_result,
            "steps": result["steps"],
            "usage": result["usage"],
        }

    def debug_code(self, source_path: str, error_info: str = "") -> dict[str, Any]:
        """调试Python程序，分析并修复错误。"""
        output.print(f"\n[bold cyan]═══ 代码调试 ═══[/bold cyan]")
        output.print(f"[dim]文件: {source_path}[/dim]\n")

        prompt = self.PROMPT_CODE_DEBUG.format(
            error_info=error_info or "请运行程序并分析任何错误",
            source_path=source_path,
        )
        result = self.agent.run(prompt)
        return {
            "success": result["success"],
            "output": result["output"],
            "source": source_path,
            "steps": result["steps"],
            "usage": result["usage"],
        }

    def optimize_code(
        self, source_path: str, optimization_target: str = "性能优化"
    ) -> dict[str, Any]:
        """优化Python代码的性能和结构。"""
        output.print(f"\n[bold cyan]═══ 代码优化 ═══[/bold cyan]")
        output.print(f"[dim]文件: {source_path} | 目标: {optimization_target}[/dim]\n")

        prompt = self.PROMPT_CODE_OPTIMIZE.format(
            source_path=source_path, optimization_target=optimization_target
        )
        result = self.agent.run(prompt)
        return {
            "success": result["success"],
            "output": result["output"],
            "source": source_path,
            "steps": result["steps"],
            "usage": result["usage"],
        }

    def generate_tests(
        self, source_path: str, test_requirements: str = "全面的单元测试和集成测试"
    ) -> dict[str, Any]:
        """生成自动化测试用例。"""
        output.print(f"\n[bold cyan]═══ 测试用例生成 ═══[/bold cyan]")
        output.print(f"[dim]文件: {source_path}[/dim]\n")

        source = Path(source_path)
        if not source.is_absolute():
            search_dir = self._get_search_dir()
            source = search_dir / source_path

        prompt = self.PROMPT_CODE_TEST.format(
            source_path=str(source),
            test_requirements=test_requirements,
            module_name=source.stem,
        )
        result = self.agent.run(prompt)

        # Find test files
        test_files = self._find_test_files()

        return {
            "success": result["success"],
            "output": result["output"],
            "source": str(source),
            "test_files": test_files,
            "steps": result["steps"],
            "usage": result["usage"],
        }

    def package_code(
        self, source_path: str, package_requirements: str = "单文件exe"
    ) -> dict[str, Any]:
        """将Python程序打包成可执行文件。"""
        output.print(f"\n[bold cyan]═══ 程序打包 ═══[/bold cyan]")
        output.print(f"[dim]文件: {source_path}[/dim]\n")

        prompt = self.PROMPT_CODE_PACKAGE.format(
            source_path=source_path, package_requirements=package_requirements
        )
        result = self.agent.run(prompt)

        # Find exe files
        exe_files = self._find_exe_files()

        return {
            "success": result["success"],
            "output": result["output"],
            "source": source_path,
            "exe_files": exe_files,
            "steps": result["steps"],
            "usage": result["usage"],
        }

    def setup_environment(self, env_requirements: str = "Python开发环境") -> dict[str, Any]:
        """设置Python开发环境。"""
        output.print(f"\n[bold cyan]═══ 环境配置 ═══[/bold cyan]")
        output.print(f"[dim]需求: {env_requirements}[/dim]\n")

        prompt = self.PROMPT_ENV_SETUP.format(env_requirements=env_requirements)
        result = self.agent.run(prompt)
        return {
            "success": result["success"],
            "output": result["output"],
            "steps": result["steps"],
            "usage": result["usage"],
        }

    def run_full_pipeline(
        self, description: str
    ) -> dict[str, Any]:
        """运行完整的开发流水线：生成 → 调试 → 测试 → 优化 → 打包。"""
        output.print(f"\n[bold magenta]═══ 完整开发流水线 ═══[/bold magenta]")
        output.print(f"[dim]需求: {description[:200]}...[/dim]\n")

        pipeline_results = {}

        # Step 1: Generate code
        gen_result = self.generate_code(description)
        pipeline_results["generate"] = gen_result
        if not gen_result["success"] or not gen_result.get("files"):
            return {"success": False, "error": "Code generation failed", "pipeline": pipeline_results}

        main_file = self._find_main_file(gen_result["files"])

        # Step 2: Debug (run and fix)
        if main_file:
            debug_result = self.debug_code(main_file, "运行并检查错误")
            pipeline_results["debug"] = debug_result

        # Step 3: Generate tests
        if main_file:
            test_result = self.generate_tests(main_file)
            pipeline_results["test"] = test_result

        # Step 4: Optimize
        if main_file:
            opt_result = self.optimize_code(main_file, "性能和结构优化")
            pipeline_results["optimize"] = opt_result

        # Step 5: Package (if not already built by generate_code)
        if main_file:
            if gen_result.get("exe", {}).get("success"):
                pipeline_results["package"] = gen_result["exe"]
                output.print("[green]✓ EXE已在代码生成阶段自动构建完成[/green]")
            else:
                # Rebuild directly
                main_file_path = self._project_code_dir / Path(main_file).name
                if main_file_path.exists():
                    pkg_result = self._build_exe_direct(main_file_path, self._project_bin_dir)
                    pipeline_results["package"] = pkg_result

        return {
            "success": True,
            "pipeline": pipeline_results,
            "files": gen_result.get("files", []),
            "main_file": main_file,
        }

    def _build_exe_direct(self, source_path: Path, bin_dir: Path) -> dict[str, Any]:
        """直接使用PyInstaller构建exe，不依赖LLM。

        Args:
            source_path: 主Python文件路径
            bin_dir: 输出目录

        Returns:
            构建结果字典
        """
        output.print(f"\n[bold yellow]═══ 自动构建EXE ═══[/bold yellow]")
        output.print(f"[dim]源文件: {source_path}[/dim]")

        bin_dir.mkdir(parents=True, exist_ok=True)

        # Determine if the app is GUI or CLI
        is_gui = self._is_gui_app(source_path)
        output.print(f"[dim]应用类型: {'GUI' if is_gui else 'CLI'}[/dim]")

        # Build PyInstaller command
        cmd = [
            sys.executable, "-m", "PyInstaller",
            "--onefile",
            "--clean",
            "--noconfirm",
            "--distpath", str(bin_dir),
            "--workpath", str(source_path.parent / "build"),
            "--specpath", str(source_path.parent / "build"),
        ]

        if is_gui:
            cmd.append("--windowed")

        # Add data files if they exist
        for data_dir_name in ["templates", "static", "data", "assets"]:
            data_dir = source_path.parent / data_dir_name
            if data_dir.exists() and any(data_dir.iterdir()):
                cmd.extend(["--add-data", f"{data_dir_name};{data_dir_name}"])

        cmd.append(str(source_path))

        output.info(f"Building exe: {' '.join(cmd)}")
        output.print(f"[dim]命令: pyinstaller --onefile {'--windowed ' if is_gui else ''}{source_path.name}[/dim]")

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=600,
                cwd=str(source_path.parent),
            )

            exe_name = source_path.stem + (".exe" if sys.platform == "win32" else "")
            exe_path = bin_dir / exe_name

            if result.returncode == 0 and exe_path.exists():
                exe_size = exe_path.stat().st_size / (1024 * 1024)
                output.print(f"[green]✓ EXE构建成功: {exe_path} ({exe_size:.1f} MB)[/green]")
                return {
                    "success": True,
                    "exe_path": str(exe_path),
                    "exe_size_mb": round(exe_size, 2),
                    "is_gui": is_gui,
                }
            else:
                error_msg = result.stderr[-2000:] if result.stderr else "Unknown error"
                output.print(f"[red]✗ EXE构建失败[/red]")
                output.print(f"[dim]{error_msg[:500]}[/dim]")
                return {
                    "success": False,
                    "error": error_msg,
                    "stdout": result.stdout[-2000:],
                }
        except subprocess.TimeoutExpired:
            output.print("[red]✗ EXE构建超时[/red]")
            return {"success": False, "error": "Build timed out after 600 seconds"}
        except FileNotFoundError:
            output.print("[red]✗ PyInstaller未安装，正在安装...[/red]")
            try:
                subprocess.run(
                    [sys.executable, "-m", "pip", "install", "pyinstaller"],
                    capture_output=True, text=True, timeout=120,
                )
            except Exception as e:
                output.print(f"[yellow]PyInstaller安装失败: {e}[/yellow]")
            return {"success": False, "error": "PyInstaller was not installed. Installed now, please retry."}

    def _is_gui_app(self, source_path: Path) -> bool:
        """检测Python文件是否为GUI应用。"""
        try:
            code = source_path.read_text(encoding="utf-8")
            gui_keywords = [
                "tkinter", "Tk()", "Tkinter",
                "pygame", "PyGame",
                "PyQt", "PySide",
                "wxPython", "wx.",
                "customtkinter",
                "kivy",
            ]
            for keyword in gui_keywords:
                if keyword in code:
                    return True
            return False
        except Exception:
            return False

    def _get_search_dir(self) -> Path:
        """Get the directory to search for files (project code dir or workspace)."""
        return self._project_code_dir or self.workspace

    def _get_relative_base(self) -> Path:
        """Get the base path for relative path calculations."""
        return self._current_project or self.workspace

    def _find_generated_files(self) -> list[str]:
        """Find recently generated Python files in project code directory."""
        recent = []
        cutoff = time.time() - 300  # Files modified in last 5 minutes
        search_dir = self._get_search_dir()
        base = self._get_relative_base()
        for py_file in search_dir.glob("**/*.py"):
            if py_file.stat().st_mtime > cutoff:
                try:
                    recent.append(str(py_file.relative_to(base)))
                except ValueError:
                    recent.append(str(py_file))
        return recent

    def _find_test_files(self) -> list[str]:
        """Find test files in project directory."""
        test_files = []
        search_dir = self._get_search_dir()
        base = self._get_relative_base()
        for f in search_dir.glob("**/test_*.py"):
            try:
                test_files.append(str(f.relative_to(base)))
            except ValueError:
                test_files.append(str(f))
        return test_files

    def _find_exe_files(self) -> list[str]:
        """Find generated exe files in project bin directory."""
        exe_files = []
        bin_dir = self._project_bin_dir or self.workspace
        base = self._get_relative_base()
        for pattern in ["**/*.exe", "dist/**/*"]:
            for f in bin_dir.glob(pattern):
                if f.is_file():
                    try:
                        exe_files.append(str(f.relative_to(base)))
                    except ValueError:
                        exe_files.append(str(f))
        return exe_files

    def _find_main_file(self, files: list[str]) -> str | None:
        """Find the main Python file from a list of files."""
        for f in files:
            if f.endswith(".py") and ("main" in f.lower() or "app" in f.lower()):
                return f
        for f in files:
            if f.endswith(".py"):
                return f
        return None