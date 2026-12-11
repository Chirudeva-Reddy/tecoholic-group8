"""Non-Claude Foundry deployments (e.g. GPT) through the OpenAI Responses API."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from openai import OpenAI

from supplychain_copilot.config import Settings, get_settings
from supplychain_copilot.llm.gateway import (
    COGNITIVE_SCOPE,
    AgentRun,
    AuthMode,
    ModelError,
    ToolCall,
    ToolHandler,
    ToolSpec,
    _Trace,
    choose_auth_mode,
)
from supplychain_copilot.observability.telemetry import TokenUsage, span


@dataclass(frozen=True)
class FoundryModel:
    """Kept for scripts that call the Responses API directly."""

    client: OpenAI
    deployment: str


def _openai_client(settings: Settings, auth_mode: AuthMode) -> OpenAI:
    base_url = f"https://{settings.foundry_resource}.openai.azure.com/openai/v1/"
    if auth_mode == "api_key":
        return OpenAI(base_url=base_url, api_key=settings.foundry_api_key.reveal())
    from azure.identity import DefaultAzureCredential, get_bearer_token_provider

    token = get_bearer_token_provider(DefaultAzureCredential(), COGNITIVE_SCOPE)
    return OpenAI(base_url=base_url, api_key=token)


def create_foundry_model(settings: Settings | None = None) -> FoundryModel:
    settings = settings or get_settings()
    if not settings.foundry_configured:
        raise RuntimeError("Set FOUNDRY_RESOURCE (or FOUNDRY_PROJECT_ENDPOINT) and FOUNDRY_MODEL_DEPLOYMENT in .env")
    auth_mode = choose_auth_mode(settings, COGNITIVE_SCOPE)
    return FoundryModel(client=_openai_client(settings, auth_mode), deployment=settings.model_deployment)


@dataclass
class OpenAIResponsesModel:
    client: Any
    deployment: str
    auth_mode: AuthMode

    @classmethod
    def from_settings(cls, settings: Settings) -> OpenAIResponsesModel:
        auth_mode = choose_auth_mode(settings, COGNITIVE_SCOPE)
        return cls(_openai_client(settings, auth_mode), settings.model_deployment, auth_mode)

    def run(
        self,
        *,
        system: str,
        user: str,
        tools: tuple[ToolSpec, ...] = (),
        handler: ToolHandler | None = None,
        max_turns: int = 6,
        max_tokens: int = 16000,
    ) -> AgentRun:
        trace = _Trace()
        items: list[Any] = [{"role": "user", "content": user}]
        tool_params = [
            {"type": "function", "name": t.name, "description": t.description, "parameters": t.input_schema}
            for t in tools
        ]
        with span("gen_ai.agent.run", **{"gen_ai.system": "openai", "gen_ai.request.model": self.deployment}):
            for turn in range(1, max_turns + 1):
                kwargs: dict[str, Any] = {
                    "model": self.deployment, "instructions": system,
                    "input": items, "max_output_tokens": max_tokens,
                }
                if tool_params:
                    kwargs["tools"] = tool_params
                with span("gen_ai.chat", **{"gen_ai.request.model": self.deployment}):
                    response = self.client.responses.create(**kwargs)
                usage = getattr(response, "usage", None)
                if usage is not None:
                    trace.usage = trace.usage + TokenUsage(usage.input_tokens or 0, usage.output_tokens or 0)
                if getattr(response, "status", "completed") != "completed":
                    reason = getattr(getattr(response, "incomplete_details", None), "reason", "unknown")
                    raise ModelError(f"Foundry response did not complete (reason={reason})")
                calls = [o for o in response.output if o.type == "function_call"]
                if not calls:
                    text = response.output_text or ""
                    if not text.strip():
                        raise ModelError("The model returned an empty answer")
                    return trace.finish(text, turn, self.deployment, self.auth_mode)
                items.extend(response.output)
                for call in calls:
                    content, _ = trace.call_tool(
                        handler, ToolCall(call.call_id, call.name, json.loads(call.arguments or "{}"))
                    )
                    items.append({"type": "function_call_output", "call_id": call.call_id, "output": content})
        raise ModelError(f"The model did not finish within {max_turns} turns")
