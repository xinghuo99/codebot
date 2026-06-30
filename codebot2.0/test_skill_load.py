"""Test skill loading and auto-evolution in agent."""
import sys
sys.path.insert(0, '.')

from codebot.core.config import AppConfig
from codebot.expert.skills_expert import SkillsExpert

config = AppConfig()
expert = SkillsExpert(config)

# Find all skill files
skill_files = expert._find_all_skill_code_files()
print(f"\n=== 发现 {len(skill_files)} 个Skill文件 ===")
for f in skill_files:
    print(f"  {f}")

# Load and validate each skill
print("\n=== 加载Skill到Agent并验证 ===")
results = {}
for skill_file in skill_files:
    print(f"\n--- 处理: {skill_file} ---")
    try:
        # Validate skill in agent
        validation = expert.validate_skill_in_agent(skill_file)
        results[skill_file] = validation
        status = "✓ 可用" if validation.get("valid") else "✗ 不可用"
        print(f"  结果: {status}")
        if not validation.get("valid"):
            print(f"  错误: {validation.get('error', 'Unknown')}")
            print(f"  建议: {validation.get('suggestion', 'None')}")
    except Exception as e:
        print(f"  异常: {e}")
        results[skill_file] = {"valid": False, "error": str(e)}

# Summary
print(f"\n=== 汇总 ===")
success = sum(1 for r in results.values() if r.get("valid"))
print(f"可用: {success}/{len(results)}")
for skill_file, result in results.items():
    status = "✓" if result.get("valid") else "✗"
    print(f"  {status} {skill_file}")