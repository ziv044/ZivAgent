"""
Claude SDK wrapper for ZivAgent.
Handles communication with Claude API.
"""

import anthropic
from typing import List, Dict, Any, Optional, AsyncGenerator
import json

from app.config import get_settings

settings = get_settings()


class ClaudeClient:
    """Wrapper for Anthropic Claude SDK."""

    def __init__(self):
        self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        self.model = settings.claude_model
        self.max_tokens = settings.max_tokens

    def create_message(
        self,
        messages: List[Dict[str, Any]],
        system: str,
        tools: Optional[List[Dict[str, Any]]] = None,
    ) -> anthropic.types.Message:
        """
        Send a message to Claude and get a response.

        Args:
            messages: List of message objects with role and content
            system: System prompt
            tools: Optional list of tool definitions

        Returns:
            Claude message response
        """
        kwargs = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "system": system,
            "messages": messages,
        }

        if tools:
            kwargs["tools"] = tools

        return self.client.messages.create(**kwargs)

    def stream_message(
        self,
        messages: List[Dict[str, Any]],
        system: str,
        tools: Optional[List[Dict[str, Any]]] = None,
    ) -> anthropic.MessageStream:
        """
        Stream a message response from Claude.

        Args:
            messages: List of message objects
            system: System prompt
            tools: Optional list of tool definitions

        Returns:
            Message stream for SSE
        """
        kwargs = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "system": system,
            "messages": messages,
        }

        if tools:
            kwargs["tools"] = tools

        return self.client.messages.stream(**kwargs)

    def extract_text_content(self, message: anthropic.types.Message) -> str:
        """Extract text content from a Claude message."""
        text_parts = []
        for block in message.content:
            if block.type == "text":
                text_parts.append(block.text)
        return "\n".join(text_parts)

    def extract_tool_calls(self, message: anthropic.types.Message) -> List[Dict[str, Any]]:
        """Extract tool calls from a Claude message."""
        tool_calls = []
        for block in message.content:
            if block.type == "tool_use":
                tool_calls.append({
                    "id": block.id,
                    "name": block.name,
                    "arguments": block.input
                })
        return tool_calls

    def has_tool_calls(self, message: anthropic.types.Message) -> bool:
        """Check if message contains tool calls."""
        return any(block.type == "tool_use" for block in message.content)

    def format_tool_result(self, tool_call_id: str, result: Any, is_error: bool = False) -> Dict[str, Any]:
        """Format a tool result for sending back to Claude."""
        content = json.dumps(result) if not isinstance(result, str) else result
        return {
            "type": "tool_result",
            "tool_use_id": tool_call_id,
            "content": content,
            "is_error": is_error
        }


# Singleton instance
claude_client = ClaudeClient()
