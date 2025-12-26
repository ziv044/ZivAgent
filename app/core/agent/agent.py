"""
Main Agent orchestrator for ZivAgent.
Handles conversation flow, tool execution, and coordination.
"""

from typing import Dict, Any, List, Optional, AsyncGenerator
from datetime import datetime
import json

from app.config import get_settings
from app.core.agent.claude_client import claude_client
from app.core.agent.prompts import build_system_prompt
from app.core.agent.tools import AGENT_TOOLS
from app.core.agent.tool_handlers import execute_tool
from app.storage.repositories import (
    user_repository,
    reminder_repository,
    goal_repository,
    conversation_repository,
    rag_document_repository
)
from app.models.conversation import Message, MessageRole, ToolCall, ToolResult

settings = get_settings()


class Agent:
    """Main agent orchestrator."""

    def __init__(self, user_id: str = None):
        self.user_id = user_id or settings.default_user_id
        self.conversation_id: Optional[str] = None

    def _get_or_create_conversation(self) -> str:
        """Get active conversation or create new one."""
        conversation = conversation_repository.get_active(self.user_id)
        if not conversation:
            conversation = conversation_repository.create(self.user_id)
        return conversation.id

    def _build_context(self) -> Dict[str, str]:
        """Build context for the system prompt."""
        # Get active goals
        active_goals = goal_repository.get_active(self.user_id)
        goals_text = ""
        if active_goals:
            goals_text = "\n".join([
                f"- {g.title}: {g.target.current_value}/{g.target.target_value} {g.target.unit} "
                f"(Streak: {g.current_streak} days)"
                for g in active_goals[:5]
            ])

        # Get upcoming reminders
        upcoming = reminder_repository.get_upcoming(self.user_id, hours=48)
        reminders_text = ""
        if upcoming:
            reminders_text = "\n".join([
                f"- {r.title}: {r.scheduled_at.strftime('%Y-%m-%d %H:%M')}"
                for r in upcoming[:5]
            ])

        # Get RAG context (recent important docs)
        rag_docs = rag_document_repository.get_all(self.user_id)
        # Sort by importance and recency
        rag_docs.sort(key=lambda x: (x.importance_score, x.created_at), reverse=True)
        rag_text = ""
        if rag_docs:
            rag_text = "\n".join([
                f"- [{d.document_type}] {d.content}"
                for d in rag_docs[:10]
            ])

        return {
            "current_context": f"Current time: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            "active_goals": goals_text,
            "upcoming_reminders": reminders_text,
            "rag_context": rag_text
        }

    def _prepare_messages(self, conversation_id: str) -> List[Dict[str, Any]]:
        """Prepare messages for Claude API from conversation history."""
        conversation = conversation_repository.get_by_id(conversation_id)
        if not conversation:
            return []

        messages = []
        for msg in conversation.messages:
            if msg.role == MessageRole.USER:
                if msg.content and msg.content.strip():
                    messages.append({"role": "user", "content": msg.content})
            elif msg.role == MessageRole.ASSISTANT:
                content = []
                if msg.content and msg.content.strip():
                    content.append({"type": "text", "text": msg.content})
                if msg.tool_calls:
                    for tc in msg.tool_calls:
                        content.append({
                            "type": "tool_use",
                            "id": tc.id,
                            "name": tc.name,
                            "input": tc.arguments
                        })
                if content:
                    messages.append({"role": "assistant", "content": content})
            elif msg.role == MessageRole.TOOL:
                if msg.tool_results:
                    content = []
                    for tr in msg.tool_results:
                        result_str = str(tr.result) if tr.result else "{}"
                        content.append({
                            "type": "tool_result",
                            "tool_use_id": tr.tool_call_id,
                            "content": result_str
                        })
                    if content:
                        messages.append({"role": "user", "content": content})

        return messages

    async def process_message(
        self,
        user_message: str,
        conversation_id: Optional[str] = None
    ) -> AsyncGenerator[str, None]:
        """
        Process a user message and stream the response.

        Yields text chunks as they arrive, handles tool calls automatically.
        """
        # Get or create conversation
        if conversation_id:
            self.conversation_id = conversation_id
        else:
            self.conversation_id = self._get_or_create_conversation()

        # Ensure user exists
        user_repository.get_or_create_default(self.user_id)

        # Add user message to conversation
        user_msg = Message(role=MessageRole.USER, content=user_message)
        conversation_repository.add_message(self.conversation_id, user_msg)

        # Build context and system prompt
        context = self._build_context()
        system_prompt = build_system_prompt(**context)

        # Prepare messages
        messages = self._prepare_messages(self.conversation_id)

        # Loop to handle tool calls
        max_iterations = 10
        iteration = 0

        while iteration < max_iterations:
            iteration += 1

            # Stream response from Claude
            full_response = ""
            tool_calls = []

            with claude_client.stream_message(messages, system_prompt, AGENT_TOOLS) as stream:
                for event in stream:
                    if hasattr(event, 'type'):
                        if event.type == 'content_block_delta':
                            if hasattr(event.delta, 'text'):
                                full_response += event.delta.text
                                yield event.delta.text

                # Get final message
                final_message = stream.get_final_message()

            # Extract tool calls
            tool_calls = claude_client.extract_tool_calls(final_message)

            # Save assistant message
            assistant_msg = Message(
                role=MessageRole.ASSISTANT,
                content=full_response,
                tool_calls=[ToolCall(**tc) for tc in tool_calls] if tool_calls else None
            )
            conversation_repository.add_message(self.conversation_id, assistant_msg)

            # If no tool calls, we're done
            if not tool_calls:
                break

            # Execute tools and add results
            tool_results = []
            for tc in tool_calls:
                result = await execute_tool(tc["name"], tc["arguments"], self.user_id)
                tool_results.append(ToolResult(
                    tool_call_id=tc["id"],
                    result=result
                ))

            # Save tool results
            tool_msg = Message(
                role=MessageRole.TOOL,
                content="Tool execution results",
                tool_results=tool_results
            )
            conversation_repository.add_message(self.conversation_id, tool_msg)

            # Update messages for next iteration
            messages = self._prepare_messages(self.conversation_id)

    def process_message_sync(
        self,
        user_message: str,
        conversation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Synchronous version - processes message and returns complete response.
        """
        # Get or create conversation
        if conversation_id:
            self.conversation_id = conversation_id
        else:
            self.conversation_id = self._get_or_create_conversation()

        # Ensure user exists
        user_repository.get_or_create_default(self.user_id)

        # Add user message to conversation
        user_msg = Message(role=MessageRole.USER, content=user_message)
        conversation_repository.add_message(self.conversation_id, user_msg)

        # Build context and system prompt
        context = self._build_context()
        system_prompt = build_system_prompt(**context)

        # Prepare messages
        messages = self._prepare_messages(self.conversation_id)

        # Loop to handle tool calls
        max_iterations = 10
        iteration = 0
        final_response = ""
        all_tool_results = []

        while iteration < max_iterations:
            iteration += 1

            # Get response from Claude
            response = claude_client.create_message(messages, system_prompt, AGENT_TOOLS)

            # Extract text and tool calls
            text = claude_client.extract_text_content(response)
            tool_calls = claude_client.extract_tool_calls(response)

            final_response = text

            # Save assistant message
            assistant_msg = Message(
                role=MessageRole.ASSISTANT,
                content=text,
                tool_calls=[ToolCall(**tc) for tc in tool_calls] if tool_calls else None
            )
            conversation_repository.add_message(self.conversation_id, assistant_msg)

            # If no tool calls, we're done
            if not tool_calls:
                break

            # Execute tools
            tool_results = []
            for tc in tool_calls:
                # Execute synchronously
                import asyncio
                result = asyncio.get_event_loop().run_until_complete(
                    execute_tool(tc["name"], tc["arguments"], self.user_id)
                )
                tool_results.append(ToolResult(
                    tool_call_id=tc["id"],
                    result=result
                ))
                all_tool_results.append({
                    "tool": tc["name"],
                    "result": result
                })

            # Save tool results
            tool_msg = Message(
                role=MessageRole.TOOL,
                content="Tool execution results",
                tool_results=tool_results
            )
            conversation_repository.add_message(self.conversation_id, tool_msg)

            # Update messages for next iteration
            messages = self._prepare_messages(self.conversation_id)

        return {
            "response": final_response,
            "conversation_id": self.conversation_id,
            "tool_results": all_tool_results
        }


def get_agent(user_id: str = None) -> Agent:
    """Get an agent instance."""
    return Agent(user_id=user_id)
