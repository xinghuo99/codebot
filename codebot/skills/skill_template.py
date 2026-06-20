"""Skill template definitions and validation."""

from typing import Any

SKILL_SPEC_SCHEMA: dict[str, Any] = {
    "name": {"type": str, "required": True, "description": "Skill名称"},
    "version": {"type": str, "required": True, "description": "版本号"},
    "description": {"type": str, "required": True, "description": "Skill描述"},
    "author": {"type": str, "required": False, "default": "CodeBot"},
    "category": {"type": str, "required": False, "default": "general"},
    "tags": {"type": list, "required": False, "default": []},
    "dependencies": {"type": list, "required": False, "default": []},
    "capabilities": {
        "type": list,
        "required": True,
        "description": "核心能力列表",
        "item_schema": {
            "name": str,
            "description": str,
            "parameters": dict,
            "returns": dict,
        },
    },
    "prompts": {
        "type": dict,
        "required": True,
        "description": "提示词配置",
        "schema": {
            "system": str,
            "instructions": str,
            "examples": list,
        },
    },
    "tools": {"type": list, "required": False, "default": []},
    "workflows": {"type": list, "required": False, "default": []},
    "testing": {
        "type": dict,
        "required": False,
        "default": {},
        "schema": {
            "test_cases": list,
            "validation_rules": list,
            "coverage_target": float,
        },
    },
}


def validate_skill_spec(spec: dict[str, Any]) -> tuple[bool, list[str]]:
    """Validate a skill specification against the schema."""
    errors: list[str] = []

    for field, schema in SKILL_SPEC_SCHEMA.items():
        # Check required fields
        if schema.get("required") and field not in spec:
            errors.append(f"Missing required field: {field}")
            continue

        if field not in spec:
            continue

        value = spec[field]

        # Type check
        expected_type = schema["type"]
        if not isinstance(value, expected_type):
            errors.append(
                f"Field '{field}': expected {expected_type.__name__}, "
                f"got {type(value).__name__}"
            )

    return len(errors) == 0, errors


def create_skill_prompt(spec: dict[str, Any]) -> str:
    """Generate a system prompt from skill specification."""
    prompts = spec.get("prompts", {})
    system = prompts.get("system", "")
    instructions = prompts.get("instructions", "")

    parts = [f"# {spec.get('name', 'Skill')}", ""]

    if system:
        parts.append(system)
        parts.append("")

    parts.append("## 核心能力")
    for cap in spec.get("capabilities", []):
        parts.append(f"- **{cap.get('name', '')}**: {cap.get('description', '')}")

    parts.append("")
    parts.append("## 指令")
    parts.append(instructions)

    return "\n".join(parts)