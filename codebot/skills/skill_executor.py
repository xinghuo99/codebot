"""Skill executor - executes skills with the agent."""

import json
from pathlib import Path
from typing import Any

from codebot.core.agent import Agent
from codebot.core.config import AppConfig
from codebot.skills.skill_loader import SkillLoader
from codebot.skills.skill_template import create_skill_prompt
from codebot.utils.logger import get_logger

logger = get_logger()


class SkillExecutor:
    """Executes a loaded skill through the agent."""

    def __init__(self, config: AppConfig):
        self.config = config
        self.loader = SkillLoader(config.agent.skills_dir)

    def execute(
        self, skill_name: str, user_input: str, **kwargs
    ) -> dict[str, Any]:
        """Execute a skill with user input."""
        spec = self.loader.load(skill_name)
        if not spec:
            return {"success": False, "error": f"Skill not found: {skill_name}"}

        # Create agent with skill's system prompt
        agent = Agent(self.config)
        skill_prompt = create_skill_prompt(spec)
        agent.add_context(skill_prompt)

        # Add skill-specific tool definitions if any
        for tool_def in spec.get("tools", []):
            # Tools are registered in the agent's tool registry
            pass

        # Run the agent
        result = agent.run(user_input)

        return {
            "success": result["success"],
            "output": result["output"],
            "skill": skill_name,
            "usage": result["usage"],
        }

    def execute_workflow(
        self, skill_name: str, workflow_name: str, **kwargs
    ) -> dict[str, Any]:
        """Execute a specific workflow within a skill."""
        spec = self.loader.load(skill_name)
        if not spec:
            return {"success": False, "error": f"Skill not found: {skill_name}"}

        # Find the workflow
        workflow = None
        for wf in spec.get("workflows", []):
            if wf.get("name") == workflow_name:
                workflow = wf
                break

        if not workflow:
            return {
                "success": False,
                "error": f"Workflow '{workflow_name}' not found in skill '{skill_name}'",
            }

        agent = Agent(self.config)
        skill_prompt = create_skill_prompt(spec)
        agent.add_context(skill_prompt)
        agent.add_context(
            f"执行工作流: {workflow_name}\n"
            f"步骤: {json.dumps(workflow.get('steps', []), ensure_ascii=False)}"
        )

        result = agent.run(
            f"请按照以下工作流执行任务:\n{json.dumps(workflow, ensure_ascii=False, indent=2)}"
        )

        return {
            "success": result["success"],
            "output": result["output"],
            "skill": skill_name,
            "workflow": workflow_name,
            "usage": result["usage"],
        }