import json
from typing import Any, Callable, Dict, List, Optional
from engine.agent.context import context_manager
from engine.agent.llm_provider import get_llm_provider
from engine.agent.permissions import permission_manager
from engine.agent.validator import validator
from engine.tools.registry import tool_registry


class AgentPlanner:
    """Multi-step agent planner executing goals through iterative tool calling and verification."""

    def __init__(self, max_steps: int = 5):
        self.max_steps = max_steps
        self.llm = get_llm_provider()

    def execute_goal(
        self,
        user_prompt: str,
        status_callback: Optional[Callable[[str], None]] = None
    ) -> str:
        """
        Executes a user request by reasoning, calling tools, verifying results,
        and producing a final executive answer.
        """
        if status_callback:
            status_callback("Analyzing request...")

        # 1. Resolve pronouns & references based on recent conversation & entity context
        resolved_prompt = context_manager.resolve_reference(user_prompt)

        # 2. Prepare conversation messages
        messages = context_manager.get_history()
        messages.append({"role": "user", "content": resolved_prompt})

        # 3. Only attach tool schemas when action/task intent is present (saves ~5,000 tokens per prompt)
        action_keywords = [
            "open", "launch", "close", "quit", "play", "search", "find", "read", "create",
            "make", "write", "append", "delete", "remove", "send", "message", "call", "phone",
            "whatsapp", "mail", "email", "note", "file", "folder", "battery", "volume", "sound",
            "mute", "lock", "sleep", "screenshot", "weather", "temperature", "remember", "recall",
            "preference", "memories", "web", "browser", "google", "youtube", "clipboard", "copy"
        ]
        needs_tools = any(kw in resolved_prompt.lower() for kw in action_keywords)
        tools = tool_registry.get_schemas() if needs_tools else None

        step_count = 0
        final_answer = ""

        while step_count < self.max_steps:
            step_count += 1

            # Request LLM plan / decision
            response = self.llm.generate(messages=messages, tools=tools)

            # If LLM returned text and no tool calls, this is the final answer
            if not response.has_tool_calls():
                final_answer = response.content.strip()
                break

            # Execute tool calls
            for tc in response.tool_calls:
                tool_name = tc["name"]
                args = tc["arguments"]

                if status_callback:
                    status_callback(f"Executing {tool_name.replace('_', ' ')}...")

                # Permission Check
                tool_obj = tool_registry.get(tool_name)
                if tool_obj:
                    needs_confirm, prompt = permission_manager.requires_confirmation(tool_obj, args)
                    if needs_confirm:
                        # Log and notify
                        context_manager.log_activity(tool_name, "Confirmation Required", False, args)
                        final_answer = f"{prompt} Please confirm to proceed with this action."
                        context_manager.add_message("assistant", final_answer)
                        return final_answer

                # Execute
                result = tool_registry.execute(tool_name, **args)

                # Validate
                verified_result = validator.validate_result(tool_name, result, args)

                # Record in Context & History
                context_manager.log_activity(
                    tool_name,
                    f"Called with {args}",
                    verified_result.success,
                    verified_result.data or verified_result.error
                )

                # Entity tracking for pronoun resolution
                if verified_result.success and verified_result.data:
                    if "phone" in verified_result.data or "matches" in verified_result.data:
                        matches = verified_result.data.get("matches", [])
                        if matches:
                            context_manager.set_entity("last_contact", matches[0])
                    if "note_title" in verified_result.data or "title" in verified_result.data:
                        context_manager.set_entity("last_note", verified_result.data)
                    if "path" in verified_result.data or "file_path" in verified_result.data:
                        context_manager.set_entity("last_file", verified_result.data.get("path") or verified_result.data.get("file_path"))
                    if "url" in verified_result.data:
                        context_manager.set_entity("last_url", verified_result.data.get("url"))

                # Add observation to messages for LLM reflection
                observation_msg = {
                    "role": "tool",
                    "tool_call_id": tc["id"],
                    "name": tool_name,
                    "content": json.dumps(verified_result.to_dict())
                }
                messages.append(observation_msg)

        if not final_answer:
            final_answer = "Task executed."

        # Save to context
        context_manager.add_message("user", user_prompt)
        context_manager.add_message("assistant", final_answer)

        if status_callback:
            status_callback("Completed.")

        return final_answer


agent_planner = AgentPlanner()
