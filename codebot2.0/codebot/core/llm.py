"""LLM integration layer with OpenAI-compatible API."""

import json
from typing import Any, Optional

from openai import OpenAI

from codebot.core.config import LLMConfig
from codebot.utils.output import output


class LLMClient:
    """Unified LLM client supporting OpenAI-compatible APIs."""

    def __init__(self, config: LLMConfig):
        self.config = config
        self._client = OpenAI(
            api_key=config.api_key,
            base_url=config.api_base,
            timeout=config.timeout,
        )
        output.info(f"LLM client initialized: provider={config.provider}, model={config.model}")

    def chat(
        self,
        messages: list[dict[str, str]],
        tools: Optional[list[dict]] = None,
        tool_choice: Optional[str] = "auto",
        response_format: Optional[dict] = None,
    ) -> dict[str, Any]:
        """Send a chat completion request."""
        kwargs: dict[str, Any] = {
            "model": self.config.model,
            "messages": messages,
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
        }

        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = tool_choice

        if response_format:
            kwargs["response_format"] = response_format

        try:
            response = self._client.chat.completions.create(**kwargs)
            return self._parse_response(response)
        except Exception as e:
            output.error(f"LLM API call failed: {e}")
            raise

    def _parse_response(self, response: Any) -> dict[str, Any]:
        """Parse the API response into a standardized format."""
        if not response.choices:
            output.error("LLM returned empty choices")
            return {
                "role": "assistant",
                "content": "",
                "finish_reason": "stop",
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
                    "completion_tokens": response.usage.completion_tokens if response.usage else 0,
                    "total_tokens": response.usage.total_tokens if response.usage else 0,
                },
            }

        choice = response.choices[0]
        message = choice.message

        result: dict[str, Any] = {
            "role": message.role,
            "content": message.content or "",
            "finish_reason": choice.finish_reason,
            "usage": {
                "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
                "completion_tokens": response.usage.completion_tokens if response.usage else 0,
                "total_tokens": response.usage.total_tokens if response.usage else 0,
            },
        }

        # Handle tool calls
        if message.tool_calls:
            tool_calls = []
            for tc in message.tool_calls:
                try:
                    arguments = json.loads(tc.function.arguments) if tc.function.arguments else {}
                except json.JSONDecodeError as e:
                    output.error(f"Failed to parse tool call arguments: {e}")
                    output.debug(f"Raw arguments: {tc.function.arguments}")
                    arguments = {}
                tool_calls.append({
                    "id": tc.id,
                    "name": tc.function.name,
                    "arguments": arguments,
                })
            result["tool_calls"] = tool_calls

        return result

    def chat_stream(
        self,
        messages: list[dict[str, str]],
        tools: Optional[list[dict]] = None,
    ):
        """Stream chat completion response."""
        kwargs: dict[str, Any] = {
            "model": self.config.model,
            "messages": messages,
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
            "stream": True,
        }

        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"

        try:
            stream = self._client.chat.completions.create(**kwargs)
            for chunk in stream:
                delta = chunk.choices[0].delta if chunk.choices else None
                if delta and delta.content:
                    yield delta.content
        except Exception as e:
            output.error(f"LLM streaming failed: {e}")
            raise