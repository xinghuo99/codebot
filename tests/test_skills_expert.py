"""Tests for the Skills Expert module."""

import yaml
from pathlib import Path
from unittest.mock import MagicMock, patch

from codebot.expert.skills_expert import SkillsExpert, SKILL_TEMPLATE
from codebot.core.config import AppConfig, LLMConfig, AgentConfig


class TestSkillsExpert:
    """Tests for SkillsExpert."""

    def test_initialization(self, app_config):
        expert = SkillsExpert(app_config)
        assert expert.workspace == app_config.agent.workspace_dir
        assert expert.skills_dir == app_config.agent.skills_dir
        assert expert.agent is not None

    def test_create_skill_spec(self, app_config):
        expert = SkillsExpert(app_config)
        result = expert.create_skill_spec(
            name="test_skill",
            description="A test skill for unit testing",
            category="testing",
            tags=["test", "unit"],
        )

        assert result["success"] is True
        assert "spec_file" in result
        assert result["spec"]["name"] == "test_skill"
        assert result["spec"]["description"] == "A test skill for unit testing"

        # Verify file was created
        spec_file = Path(result["spec_file"])
        assert spec_file.exists()

        # Verify content
        content = yaml.safe_load(spec_file.read_text(encoding="utf-8"))
        assert content["name"] == "test_skill"

    def test_list_skills(self, app_config):
        expert = SkillsExpert(app_config)

        # Create a test skill
        expert.create_skill_spec("skill_a", "First skill", category="cat1")
        expert.create_skill_spec("skill_b", "Second skill", category="cat2")

        skills = expert.list_skills()
        assert len(skills) >= 2
        names = [s["name"] for s in skills]
        assert "skill_a" in names
        assert "skill_b" in names

    def test_get_skill_info(self, app_config):
        expert = SkillsExpert(app_config)
        expert.create_skill_spec("info_skill", "Info test skill")

        result = expert.get_skill_info("info_skill.yaml")
        assert result["success"] is True
        assert result["spec"]["name"] == "info_skill"

    def test_get_skill_info_missing(self, app_config):
        expert = SkillsExpert(app_config)
        result = expert.get_skill_info("nonexistent.yaml")
        assert result["success"] is False

    def test_record_evolution(self, app_config):
        expert = SkillsExpert(app_config)
        expert.create_skill_spec("evo_skill", "Evolution test skill")

        expert._record_evolution("evo_skill.yaml", "Improved error handling")

        spec_file = app_config.agent.skills_dir / "evo_skill.yaml"
        content = yaml.safe_load(spec_file.read_text(encoding="utf-8"))
        assert content["version"] == "1.0.1"  # Version incremented
        assert len(content["evolution"]["version_history"]) >= 1
        assert len(content["evolution"]["feedback_log"]) >= 1

    @patch("codebot.core.agent.LLMClient")
    def test_design_skill(self, mock_llm_class, app_config):
        """Test skill design with mocked LLM."""
        mock_client = MagicMock()
        mock_llm_class.return_value = mock_client

        mock_client.chat.side_effect = [
            {
                "role": "assistant",
                "content": None,
                "finish_reason": "tool_calls",
                "tool_calls": [
                    {
                        "id": "call_001",
                        "name": "file_ops",
                        "arguments": {
                            "operation": "write",
                            "path": "review_skill.yaml",
                            "content": "name: review_skill\ndescription: Code review skill",
                        },
                    }
                ],
                "usage": {"prompt_tokens": 50, "completion_tokens": 30, "total_tokens": 80},
            },
            {
                "role": "assistant",
                "content": "Skill规范已设计完成。",
                "finish_reason": "stop",
                "usage": {"prompt_tokens": 20, "completion_tokens": 10, "total_tokens": 30},
            },
        ]

        expert = SkillsExpert(app_config)
        result = expert.design_skill("创建一个代码审查Skill")

        assert result["success"] is True

    @patch("codebot.core.agent.LLMClient")
    def test_implement_skill(self, mock_llm_class, app_config):
        """Test skill implementation with mocked LLM."""
        mock_client = MagicMock()
        mock_llm_class.return_value = mock_client

        mock_client.chat.return_value = {
            "role": "assistant",
            "content": "Skill已实现。",
            "finish_reason": "stop",
            "usage": {"prompt_tokens": 30, "completion_tokens": 15, "total_tokens": 45},
        }

        expert = SkillsExpert(app_config)
        expert.create_skill_spec("impl_skill", "Implementation test")

        result = expert.implement_skill("impl_skill.yaml")
        assert result["success"] is True

    @patch("codebot.core.agent.LLMClient")
    def test_evolve_skill(self, mock_llm_class, app_config):
        """Test skill evolution with mocked LLM."""
        mock_client = MagicMock()
        mock_llm_class.return_value = mock_client

        mock_client.chat.return_value = {
            "role": "assistant",
            "content": "Skill已进化。",
            "finish_reason": "stop",
            "usage": {"prompt_tokens": 30, "completion_tokens": 15, "total_tokens": 45},
        }

        expert = SkillsExpert(app_config)
        expert.create_skill_spec("evo_skill2", "Evolution test")

        result = expert.evolve_skill(
            "evo_skill2.yaml",
            "skill_evo_skill2.py",
            "需要更好的错误处理",
        )
        assert result["success"] is True

    @patch("codebot.core.agent.LLMClient")
    def test_debug_skill(self, mock_llm_class, app_config):
        """Test skill debugging with mocked LLM."""
        mock_client = MagicMock()
        mock_llm_class.return_value = mock_client

        mock_client.chat.return_value = {
            "role": "assistant",
            "content": "Skill已修复。",
            "finish_reason": "stop",
            "usage": {"prompt_tokens": 30, "completion_tokens": 15, "total_tokens": 45},
        }

        expert = SkillsExpert(app_config)
        result = expert.debug_skill("skill.py", "ImportError")
        assert result["success"] is True

    @patch("codebot.core.agent.LLMClient")
    def test_test_skill(self, mock_llm_class, app_config):
        """Test skill testing with mocked LLM."""
        mock_client = MagicMock()
        mock_llm_class.return_value = mock_client

        mock_client.chat.return_value = {
            "role": "assistant",
            "content": "测试全部通过。",
            "finish_reason": "stop",
            "usage": {"prompt_tokens": 30, "completion_tokens": 15, "total_tokens": 45},
        }

        expert = SkillsExpert(app_config)
        expert.create_skill_spec("test_skill2", "Test skill")

        result = expert.test_skill("test_skill2.yaml", "skill_test_skill2.py")
        assert result["success"] is True

    def test_resolve_spec_path(self, app_config):
        expert = SkillsExpert(app_config)
        resolved = expert._resolve_spec_path("test.yaml")
        assert resolved.is_absolute()
        assert resolved == app_config.agent.skills_dir / "test.yaml"

        abs_path = str(app_config.agent.skills_dir / "skills" / "absolute.yaml")
        resolved = expert._resolve_spec_path(abs_path)
        assert resolved == Path(abs_path)


class TestSkillTemplate:
    """Tests for skill template."""

    def test_template_structure(self):
        assert "name" in SKILL_TEMPLATE
        assert "version" in SKILL_TEMPLATE
        assert "description" in SKILL_TEMPLATE
        assert "capabilities" in SKILL_TEMPLATE
        assert "prompts" in SKILL_TEMPLATE
        assert "tools" in SKILL_TEMPLATE
        assert "workflows" in SKILL_TEMPLATE
        assert "evolution" in SKILL_TEMPLATE
        assert "testing" in SKILL_TEMPLATE

    def test_template_defaults(self):
        assert SKILL_TEMPLATE["version"] == "1.0.0"
        assert SKILL_TEMPLATE["author"] == "CodeBot Skills Expert"
        assert SKILL_TEMPLATE["tags"] == []
        assert SKILL_TEMPLATE["dependencies"] == []