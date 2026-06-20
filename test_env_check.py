"""Test environment check feature."""
import sys
sys.path.insert(0, '.')

from codebot.core.config import AppConfig
from codebot.expert.python_expert import PythonExpert

config = AppConfig()
expert = PythonExpert(config)
result = expert.ensure_environment()

print()
print('=== 环境检测结果 ===')
print(f'已检测: {result["checked"]}')
print(f'缺失: {result["missing"]}')
print(f'已安装: {result["installed"]}')
print(f'失败: {result["failed"]}')