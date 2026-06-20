"""Skill loader - loads skill specifications from files."""

import yaml
from pathlib import Path
from typing import Any

from codebot.utils.logger import get_logger

logger = get_logger()


class SkillLoader:
    """Loads and manages skill specifications from YAML files."""

    def __init__(self, skills_dir: Path):
        self.skills_dir = Path(skills_dir)
        self.skills_dir.mkdir(parents=True, exist_ok=True)
        self._cache: dict[str, dict[str, Any]] = {}

    def load(self, name: str) -> dict[str, Any] | None:
        """Load a skill by name."""
        if name in self._cache:
            return self._cache[name]

        spec_file = self.skills_dir / f"{name}.yaml"
        if not spec_file.exists():
            spec_file = self.skills_dir / f"{name}.yml"

        if not spec_file.exists():
            logger.warning(f"Skill not found: {name}")
            return None

        try:
            spec = yaml.safe_load(spec_file.read_text(encoding="utf-8"))
            if spec:
                self._cache[name] = spec
            return spec
        except Exception as e:
            logger.error(f"Failed to load skill '{name}': {e}")
            return None

    def load_all(self) -> dict[str, dict[str, Any]]:
        """Load all skills from the skills directory."""
        skills = {}
        for f in self.skills_dir.glob("*.yaml"):
            try:
                spec = yaml.safe_load(f.read_text(encoding="utf-8"))
                if spec and "name" in spec:
                    skills[spec["name"]] = spec
                    self._cache[spec["name"]] = spec
            except Exception as e:
                logger.warning(f"Failed to parse {f.name}: {e}")

        for f in self.skills_dir.glob("*.yml"):
            try:
                spec = yaml.safe_load(f.read_text(encoding="utf-8"))
                if spec and "name" in spec:
                    skills[spec["name"]] = spec
                    self._cache[spec["name"]] = spec
            except Exception as e:
                logger.warning(f"Failed to parse {f.name}: {e}")

        return skills

    def save(self, name: str, spec: dict[str, Any]) -> Path:
        """Save a skill specification to file."""
        spec_file = self.skills_dir / f"{name}.yaml"
        spec_file.write_text(
            yaml.dump(spec, allow_unicode=True, default_flow_style=False),
            encoding="utf-8",
        )
        self._cache[name] = spec
        logger.info(f"Skill saved: {spec_file}")
        return spec_file

    def delete(self, name: str) -> bool:
        """Delete a skill specification."""
        spec_file = self.skills_dir / f"{name}.yaml"
        if not spec_file.exists():
            spec_file = self.skills_dir / f"{name}.yml"
        if spec_file.exists():
            spec_file.unlink()
            self._cache.pop(name, None)
            logger.info(f"Skill deleted: {name}")
            return True
        return False

    def list_names(self) -> list[str]:
        """List all skill names."""
        self.load_all()
        return list(self._cache.keys())

    def reload(self) -> None:
        """Clear cache and reload all skills."""
        self._cache.clear()
        self.load_all()