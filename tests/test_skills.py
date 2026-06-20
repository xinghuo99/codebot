"""Tests for the skills module (loader, executor, template)."""

import yaml
from pathlib import Path

from codebot.skills.skill_loader import SkillLoader
from codebot.skills.skill_template import validate_skill_spec, create_skill_prompt, SKILL_SPEC_SCHEMA
from codebot.core.config import AppConfig, AgentConfig


class TestSkillLoader:
    """Tests for SkillLoader."""

    def test_load_skill(self, temp_skills_dir):
        loader = SkillLoader(temp_skills_dir)

        # Create a skill file
        spec = {"name": "test_skill", "version": "1.0.0", "description": "Test"}
        spec_file = temp_skills_dir / "test_skill.yaml"
        spec_file.write_text(
            yaml.dump(spec, allow_unicode=True), encoding="utf-8"
        )

        loaded = loader.load("test_skill")
        assert loaded is not None
        assert loaded["name"] == "test_skill"

    def test_load_nonexistent(self, temp_skills_dir):
        loader = SkillLoader(temp_skills_dir)
        loaded = loader.load("nonexistent")
        assert loaded is None

    def test_load_all(self, temp_skills_dir):
        loader = SkillLoader(temp_skills_dir)

        (temp_skills_dir / "skill_a.yaml").write_text(
            yaml.dump({"name": "skill_a", "version": "1.0.0"}), encoding="utf-8"
        )
        (temp_skills_dir / "skill_b.yaml").write_text(
            yaml.dump({"name": "skill_b", "version": "2.0.0"}), encoding="utf-8"
        )

        skills = loader.load_all()
        assert len(skills) == 2
        assert "skill_a" in skills
        assert "skill_b" in skills

    def test_save(self, temp_skills_dir):
        loader = SkillLoader(temp_skills_dir)
        spec = {"name": "saved_skill", "version": "1.0.0", "description": "Saved"}
        path = loader.save("saved_skill", spec)

        assert path.exists()
        assert path.name == "saved_skill.yaml"

        loaded = loader.load("saved_skill")
        assert loaded["name"] == "saved_skill"

    def test_delete(self, temp_skills_dir):
        loader = SkillLoader(temp_skills_dir)
        loader.save("del_skill", {"name": "del_skill", "version": "1.0.0"})

        assert loader.delete("del_skill") is True
        assert loader.load("del_skill") is None

    def test_delete_nonexistent(self, temp_skills_dir):
        loader = SkillLoader(temp_skills_dir)
        assert loader.delete("nonexistent") is False

    def test_list_names(self, temp_skills_dir):
        loader = SkillLoader(temp_skills_dir)
        loader.save("skill_1", {"name": "skill_1", "version": "1.0.0"})
        loader.save("skill_2", {"name": "skill_2", "version": "1.0.0"})

        names = loader.list_names()
        assert "skill_1" in names
        assert "skill_2" in names

    def test_reload(self, temp_skills_dir):
        loader = SkillLoader(temp_skills_dir)
        loader.save("reload_skill", {"name": "reload_skill", "version": "1.0.0"})

        # Manually clear cache
        loader._cache = {}
        loader.reload()

        assert "reload_skill" in loader._cache

    def test_yml_extension(self, temp_skills_dir):
        loader = SkillLoader(temp_skills_dir)
        spec = {"name": "yml_skill", "version": "1.0.0"}
        (temp_skills_dir / "yml_skill.yml").write_text(
            yaml.dump(spec, allow_unicode=True), encoding="utf-8"
        )

        loaded = loader.load("yml_skill")
        assert loaded is not None
        assert loaded["name"] == "yml_skill"


class TestSkillTemplateValidation:
    """Tests for skill spec validation."""

    def test_valid_spec(self):
        spec = {
            "name": "valid_skill",
            "version": "1.0.0",
            "description": "A valid skill",
            "capabilities": [
                {"name": "cap1", "description": "Capability 1"},
            ],
            "prompts": {
                "system": "You are a helpful assistant.",
                "instructions": "Follow these instructions.",
                "examples": [],
            },
        }
        valid, errors = validate_skill_spec(spec)
        assert valid is True
        assert len(errors) == 0

    def test_missing_required(self):
        spec = {"name": "incomplete"}
        valid, errors = validate_skill_spec(spec)
        assert valid is False
        assert len(errors) > 0

    def test_wrong_type(self):
        spec = {
            "name": "wrong_type",
            "version": "1.0.0",
            "description": "test",
            "capabilities": "not_a_list",  # Should be list
            "prompts": {"system": "test", "instructions": "test", "examples": []},
        }
        valid, errors = validate_skill_spec(spec)
        assert valid is False
        assert any("capabilities" in e for e in errors)


class TestCreateSkillPrompt:
    """Tests for skill prompt generation."""

    def test_basic_prompt(self):
        spec = {
            "name": "Test Skill",
            "prompts": {
                "system": "You are a test skill.",
                "instructions": "Do the test.",
                "examples": [],
            },
            "capabilities": [
                {"name": "test", "description": "Run tests"},
            ],
        }

        prompt = create_skill_prompt(spec)
        assert "Test Skill" in prompt
        assert "You are a test skill" in prompt
        assert "Do the test" in prompt
        assert "Run tests" in prompt