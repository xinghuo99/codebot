"""Test auto-evolution of all skills in agent."""
import sys
sys.path.insert(0, '.')

from codebot.core.config import AppConfig
from codebot.expert.skills_expert import SkillsExpert

config = AppConfig()
expert = SkillsExpert(config)

# Auto-evolve all skills
print("=== 开始自动进化所有Skill ===")
result = expert.auto_evolve_all_skills()

print(f"\n=== 最终结果 ===")
print(f"总数: {result['total']}")
print(f"成功: {result['success_count']}")
for name, r in result['results'].items():
    status = "✓" if r.get("success") else "✗"
    iterations = r.get("iterations", "N/A")
    print(f"  {status} {name} (迭代{iterations}轮)")